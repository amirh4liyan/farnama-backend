from rest_framework import serializers

from .models import BallotSelection, Candidate, Election, ElectionParticipation


class ElectionSerializer(serializers.ModelSerializer):
    association_name = serializers.CharField(
        source="association.name", read_only=True
    )
    candidates_count = serializers.IntegerField(read_only=True)
    ballots_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Election
        fields = (
            "id",
            "association",
            "association_name",
            "title",
            "description",
            "registration_start",
            "registration_end",
            "voting_start",
            "voting_end",
            "max_votes",
            "status",
            "candidates_count",
            "ballots_count",
        )
        read_only_fields = ("id", "association_name", "candidates_count", "ballots_count")


class CandidateSerializer(serializers.ModelSerializer):
    student_number = serializers.CharField(
        source="student.student_number", read_only=True
    )
    student_username = serializers.CharField(
        source="student.user.username", read_only=True
    )
    election_title = serializers.CharField(source="election.title", read_only=True)

    class Meta:
        model = Candidate
        fields = (
            "id",
            "election",
            "election_title",
            "student",
            "student_number",
            "student_username",
            "statement",
            "status",
        )
        read_only_fields = (
            "id",
            "election_title",
            "student_number",
            "student_username",
        )

    def validate(self, attrs):
        instance = self.instance
        election = attrs.get("election", getattr(instance, "election", None))
        student = attrs.get("student", getattr(instance, "student", None))

        duplicates = Candidate.objects.filter(election=election, student=student)
        if instance is not None:
            duplicates = duplicates.exclude(pk=instance.pk)

        if duplicates.exists():
            raise serializers.ValidationError(
                "This student is already a candidate in this election."
            )

        return attrs


class CandidateNominationSerializer(serializers.Serializer):
    statement = serializers.CharField(required=False, allow_blank=True, default="")


class VoteSerializer(serializers.Serializer):
    candidate_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        allow_empty=False,
    )

    def validate_candidate_ids(self, value):
        if len(value) != len(set(value)):
            raise serializers.ValidationError(
                "Duplicate candidate ids are not allowed."
            )
        return value


class ElectionResultCandidateSerializer(serializers.Serializer):
    candidate_id = serializers.IntegerField()
    student_number = serializers.CharField()
    student_username = serializers.CharField()
    votes = serializers.IntegerField()


class ElectionResultSerializer(serializers.Serializer):
    election_id = serializers.IntegerField()
    title = serializers.CharField()
    total_ballots = serializers.IntegerField()
    total_selections = serializers.IntegerField()
    results = ElectionResultCandidateSerializer(many=True)


class ElectionParticipationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ElectionParticipation
        fields = ("id", "election", "student", "submitted_at")
        read_only_fields = ("id", "submitted_at")


class BallotSelectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BallotSelection
        fields = ("id", "ballot", "candidate")
        read_only_fields = ("id",)
