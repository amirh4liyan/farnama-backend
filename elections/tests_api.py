from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Role, StudentProfile, User
from associations.models import Association, Major
from config.testing import api_client_for

from .models import (
    Ballot,
    BallotSelection,
    Candidate,
    CandidateStatus,
    Election,
    ElectionParticipation,
    ElectionStatus,
)

PASSWORD = "S3cure-pass!2026"


class ElectionApiTestData(APITestCase):
    def setUp(self):
        self.association = Association.objects.create(name="Computer")
        self.other_association = Association.objects.create(name="Electrical")
        self.major = Major.objects.create(
            name="Software Engineering",
            faculty_code="01",
            major_code="0101",
            association=self.association,
        )
        self.other_major = Major.objects.create(
            name="Power Engineering",
            faculty_code="02",
            major_code="0202",
            association=self.other_association,
        )

        self.admin = User.objects.create_superuser(
            username="admin", password=PASSWORD, role=Role.EXPERT
        )

        self.candidate_students = []
        for index in range(1, 4):
            user = User.objects.create_user(
                username=f"candidate{index}",
                password=PASSWORD,
                role=Role.STUDENT,
            )
            profile = StudentProfile.objects.create(
                user=user,
                student_number=f"9900000{index}",
                major=self.major,
            )
            self.candidate_students.append(profile)

        self.voter_user = User.objects.create_user(
            username="voter", password=PASSWORD, role=Role.STUDENT
        )
        self.voter = StudentProfile.objects.create(
            user=self.voter_user, student_number="99000010", major=self.major
        )

        self.outsider_user = User.objects.create_user(
            username="outsider", password=PASSWORD, role=Role.STUDENT
        )
        self.outsider = StudentProfile.objects.create(
            user=self.outsider_user,
            student_number="99000020",
            major=self.other_major,
        )

        self.admin_client = api_client_for(self.admin)
        self.voter_client = api_client_for(self.voter_user)
        self.outsider_client = api_client_for(self.outsider_user)

        now = timezone.now()
        self.election = Election.objects.create(
            association=self.association,
            title="Board Election 2026",
            registration_start=now - timedelta(days=1),
            registration_end=now + timedelta(days=1),
            voting_start=now - timedelta(hours=1),
            voting_end=now + timedelta(hours=1),
            max_votes=2,
            status=ElectionStatus.REGISTRATION,
        )

        self.candidate_a = Candidate.objects.create(
            election=self.election,
            student=self.candidate_students[0],
            status=CandidateStatus.APPROVED,
        )
        self.candidate_b = Candidate.objects.create(
            election=self.election,
            student=self.candidate_students[1],
            status=CandidateStatus.APPROVED,
        )
        self.candidate_c = Candidate.objects.create(
            election=self.election,
            student=self.candidate_students[2],
            status=CandidateStatus.APPROVED,
        )

    def set_status(self, election_status):
        self.election.status = election_status
        self.election.save(update_fields=["status"])
        self.election.refresh_from_db()


class ElectionManagementApiTests(ElectionApiTestData):
    def test_staff_can_create_election(self):
        now = timezone.now()
        response = self.admin_client.post(
            reverse("election-list"),
            {
                "association": self.association.pk,
                "title": "New Board Election",
                "description": "A new election",
                "registration_start": now.isoformat(),
                "registration_end": (now + timedelta(days=1)).isoformat(),
                "voting_start": (now + timedelta(days=2)).isoformat(),
                "voting_end": (now + timedelta(days=3)).isoformat(),
                "max_votes": 1,
                "status": ElectionStatus.DRAFT,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Election.objects.filter(title="New Board Election").exists())

    def test_student_cannot_create_election(self):
        response = self.voter_client.post(
            reverse("election-list"),
            {"association": self.association.pk, "title": "Not allowed"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_authenticated_users_can_list_and_filter_elections(self):
        response = self.voter_client.get(
            reverse("election-list"), {"association": self.association.pk}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

        response = self.voter_client.get(
            reverse("election-list"), {"status": ElectionStatus.REGISTRATION}
        )
        self.assertEqual(response.data["count"], 1)

        response = self.voter_client.get(reverse("election-list"), {"search": "Board"})
        self.assertEqual(response.data["count"], 1)

    def test_staff_can_create_candidate(self):
        response = self.admin_client.post(
            reverse("candidate-list"),
            {
                "election": self.election.pk,
                "student": self.voter.pk,
                "statement": "I will help.",
                "status": CandidateStatus.APPROVED,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Candidate.objects.filter(
                election=self.election, student=self.voter
            ).exists()
        )

    def test_student_cannot_create_candidate_directly(self):
        response = self.voter_client.post(
            reverse("candidate-list"),
            {
                "election": self.election.pk,
                "student": self.voter.pk,
                "status": CandidateStatus.APPROVED,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_duplicate_candidate_is_rejected(self):
        response = self.admin_client.post(
            reverse("candidate-list"),
            {
                "election": self.election.pk,
                "student": self.candidate_students[0].pk,
                "status": CandidateStatus.APPROVED,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class CandidateNominationApiTests(ElectionApiTestData):
    def test_student_can_nominate_during_registration(self):
        response = self.voter_client.post(
            reverse("election-nominate", args=[self.election.pk]),
            {"statement": "I will help the association."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        candidate = Candidate.objects.get(election=self.election, student=self.voter)
        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertEqual(candidate.statement, "I will help the association.")

    def test_student_cannot_nominate_twice(self):
        Candidate.objects.create(election=self.election, student=self.voter)

        response = self.voter_client.post(
            reverse("election-nominate", args=[self.election.pk]),
            {"statement": "Again"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_outsider_cannot_nominate(self):
        response = self.outsider_client.post(
            reverse("election-nominate", args=[self.election.pk]),
            {"statement": "Not my association."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_nomination_is_rejected_when_registration_is_closed(self):
        self.set_status(ElectionStatus.DRAFT)

        response = self.voter_client.post(
            reverse("election-nominate", args=[self.election.pk]),
            {"statement": "Too late"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class VotingApiTests(ElectionApiTestData):
    def vote(self, client, candidate_ids):
        return client.post(
            reverse("election-vote", args=[self.election.pk]),
            {"candidate_ids": candidate_ids},
            format="json",
        )

    def test_student_can_vote_and_a_ballot_is_created(self):
        self.set_status(ElectionStatus.VOTING)

        response = self.vote(
            self.voter_client, [self.candidate_a.pk, self.candidate_b.pk]
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            ElectionParticipation.objects.filter(
                election=self.election, student=self.voter
            ).exists()
        )
        ballot = Ballot.objects.get(election=self.election)
        self.assertEqual(ballot.selections.count(), 2)
        self.assertEqual(
            set(
                BallotSelection.objects.filter(ballot=ballot).values_list(
                    "candidate_id", flat=True
                )
            ),
            {self.candidate_a.pk, self.candidate_b.pk},
        )

    def test_duplicate_vote_is_rejected(self):
        self.set_status(ElectionStatus.VOTING)

        first = self.vote(self.voter_client, [self.candidate_a.pk])
        second = self.vote(self.voter_client, [self.candidate_b.pk])

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            ElectionParticipation.objects.filter(
                election=self.election, student=self.voter
            ).count(),
            1,
        )
        self.assertEqual(Ballot.objects.filter(election=self.election).count(), 1)

    def test_outsider_cannot_vote(self):
        self.set_status(ElectionStatus.VOTING)

        response = self.vote(self.outsider_client, [self.candidate_a.pk])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_vote_is_rejected_when_election_is_not_voting(self):
        response = self.vote(self.voter_client, [self.candidate_a.pk])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_vote_is_rejected_outside_the_voting_window(self):
        now = timezone.now()
        self.election.status = ElectionStatus.VOTING
        self.election.voting_start = now - timedelta(hours=2)
        self.election.voting_end = now - timedelta(hours=1)
        self.election.save()

        response = self.vote(self.voter_client, [self.candidate_a.pk])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_vote_rejects_more_than_max_votes(self):
        self.set_status(ElectionStatus.VOTING)

        response = self.vote(
            self.voter_client,
            [self.candidate_a.pk, self.candidate_b.pk, self.candidate_c.pk],
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(
            ElectionParticipation.objects.filter(
                election=self.election, student=self.voter
            ).exists()
        )

    def test_vote_rejects_unapproved_candidate(self):
        self.set_status(ElectionStatus.VOTING)
        self.candidate_c.status = CandidateStatus.PENDING
        self.candidate_c.save(update_fields=["status"])

        response = self.vote(self.voter_client, [self.candidate_c.pk])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_vote_rejects_candidate_from_another_election(self):
        self.set_status(ElectionStatus.VOTING)
        now = timezone.now()
        other_election = Election.objects.create(
            association=self.association,
            title="Another Election",
            registration_start=now,
            registration_end=now + timedelta(days=1),
            voting_start=now,
            voting_end=now + timedelta(days=1),
            max_votes=1,
            status=ElectionStatus.VOTING,
        )
        other_candidate = Candidate.objects.create(
            election=other_election,
            student=self.candidate_students[0],
            status=CandidateStatus.APPROVED,
        )

        response = self.vote(self.voter_client, [other_candidate.pk])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_vote_rejects_duplicate_candidate_ids(self):
        self.set_status(ElectionStatus.VOTING)

        response = self.vote(
            self.voter_client, [self.candidate_a.pk, self.candidate_a.pk]
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_results_are_forbidden_for_students_before_finish(self):
        self.set_status(ElectionStatus.VOTING)

        response = self.voter_client.get(
            reverse("election-results", args=[self.election.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_can_see_results_before_finish(self):
        self.set_status(ElectionStatus.VOTING)

        response = self.admin_client.get(
            reverse("election-results", args=[self.election.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_results_count_votes_after_finish(self):
        self.set_status(ElectionStatus.VOTING)
        self.vote(self.voter_client, [self.candidate_a.pk, self.candidate_b.pk])
        self.set_status(ElectionStatus.FINISHED)

        response = self.voter_client.get(
            reverse("election-results", args=[self.election.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total_ballots"], 1)
        self.assertEqual(response.data["total_selections"], 2)

        votes = {
            row["candidate_id"]: row["votes"] for row in response.data["results"]
        }
        self.assertEqual(votes[self.candidate_a.pk], 1)
        self.assertEqual(votes[self.candidate_b.pk], 1)
        self.assertEqual(votes[self.candidate_c.pk], 0)
