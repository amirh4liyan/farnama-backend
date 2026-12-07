from django.db import IntegrityError, transaction
from django.db.models import Count
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from config.permissions import IsStaffOrReadOnly

from .models import (
    Ballot,
    BallotSelection,
    Candidate,
    CandidateStatus,
    Election,
    ElectionParticipation,
    ElectionStatus,
)
from .serializers import (
    CandidateNominationSerializer,
    CandidateSerializer,
    ElectionResultSerializer,
    ElectionSerializer,
    VoteSerializer,
)


class ElectionViewSet(viewsets.ModelViewSet):
    serializer_class = ElectionSerializer
    permission_classes = [IsStaffOrReadOnly]
    search_fields = ("title", "description", "association__name")
    ordering_fields = (
        "voting_start",
        "voting_end",
        "registration_start",
        "title",
        "status",
    )
    ordering = ("-voting_start",)

    def get_queryset(self):
        queryset = Election.objects.select_related("association").annotate(
            candidates_count=Count("candidates", distinct=True),
            ballots_count=Count("ballots", distinct=True),
        )

        association = self.request.query_params.get("association")
        if association:
            queryset = queryset.filter(association_id=association)

        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)

        return queryset

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def nominate(self, request, pk=None):
        """A student registers as a candidate in their own association's election."""

        election = self.get_object()
        profile = getattr(request.user, "student_profile", None)
        if profile is None:
            raise ValidationError("Only students with a student profile can run.")

        if profile.major.association_id != election.association_id:
            raise ValidationError(
                "You can only run in your own association's election."
            )

        if election.status != ElectionStatus.REGISTRATION:
            raise ValidationError("Candidate registration is not open.")

        now = timezone.now()
        if not (election.registration_start <= now <= election.registration_end):
            raise ValidationError("The candidate registration window is closed.")

        if Candidate.objects.filter(election=election, student=profile).exists():
            raise ValidationError(
                "You have already registered as a candidate in this election."
            )

        serializer = CandidateNominationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        candidate = Candidate.objects.create(
            election=election,
            student=profile,
            statement=serializer.validated_data.get("statement", ""),
            status=CandidateStatus.PENDING,
        )
        return Response(
            CandidateSerializer(candidate, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def vote(self, request, pk=None):
        """Record one ballot for the current student, rejecting duplicates."""

        election = self.get_object()

        serializer = VoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        candidate_ids = serializer.validated_data["candidate_ids"]

        profile = getattr(request.user, "student_profile", None)
        if profile is None:
            raise ValidationError("Only students with a student profile can vote.")

        if profile.major.association_id != election.association_id:
            raise ValidationError(
                "You can only vote in your own association's election."
            )

        if election.status != ElectionStatus.VOTING:
            raise ValidationError("This election is not accepting votes.")

        now = timezone.now()
        if not (election.voting_start <= now <= election.voting_end):
            raise ValidationError("The voting window is closed.")

        if len(candidate_ids) > election.max_votes:
            raise ValidationError(
                f"You can select at most {election.max_votes} candidates."
            )

        candidates = list(
            Candidate.objects.filter(election=election, id__in=candidate_ids)
        )
        if len(candidates) != len(candidate_ids):
            raise ValidationError(
                "One or more candidates do not belong to this election."
            )
        if any(candidate.status != CandidateStatus.APPROVED for candidate in candidates):
            raise ValidationError("One or more candidates are not approved.")

        if ElectionParticipation.objects.filter(
            election=election, student=profile
        ).exists():
            return Response(
                {"detail": "You have already voted in this election."},
                status=status.HTTP_409_CONFLICT,
            )

        try:
            with transaction.atomic():
                ElectionParticipation.objects.create(
                    election=election, student=profile
                )
                ballot = Ballot.objects.create(election=election)
                BallotSelection.objects.bulk_create(
                    [
                        BallotSelection(ballot=ballot, candidate=candidate)
                        for candidate in candidates
                    ]
                )
        except IntegrityError:
            # The unique participation constraint caught a concurrent request.
            return Response(
                {"detail": "You have already voted in this election."},
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            {
                "detail": "Your vote has been recorded.",
                "ballot_id": ballot.id,
                "selected_candidates": candidate_ids,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated])
    def results(self, request, pk=None):
        election = self.get_object()

        if not request.user.is_staff and election.status != ElectionStatus.FINISHED:
            raise PermissionDenied(
                "Results are only available after the election is finished."
            )

        counts = {
            row["candidate"]: row["votes"]
            for row in BallotSelection.objects.filter(ballot__election=election)
            .values("candidate")
            .annotate(votes=Count("id"))
        }

        rows = []
        candidates = election.candidates.select_related(
            "student", "student__user"
        ).all()
        for candidate in candidates:
            rows.append(
                {
                    "candidate_id": candidate.id,
                    "student_number": candidate.student.student_number,
                    "student_username": candidate.student.user.username,
                    "votes": counts.get(candidate.id, 0),
                }
            )
        rows.sort(key=lambda row: row["votes"], reverse=True)

        data = {
            "election_id": election.id,
            "title": election.title,
            "total_ballots": election.ballots.count(),
            "total_selections": sum(row["votes"] for row in rows),
            "results": rows,
        }
        return Response(ElectionResultSerializer(data).data)


class CandidateViewSet(viewsets.ModelViewSet):
    queryset = Candidate.objects.select_related(
        "election", "student", "student__user"
    ).all()
    serializer_class = CandidateSerializer
    permission_classes = [IsStaffOrReadOnly]
    search_fields = (
        "student__student_number",
        "student__user__username",
        "election__title",
    )
    ordering_fields = ("id", "status")
    ordering = ("id",)

    def get_queryset(self):
        queryset = super().get_queryset()

        election = self.request.query_params.get("election")
        if election:
            queryset = queryset.filter(election_id=election)

        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)

        student = self.request.query_params.get("student")
        if student:
            queryset = queryset.filter(student_id=student)

        return queryset
