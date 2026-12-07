from datetime import timedelta

from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import StudentProfile, User
from associations.models import Association, Major

from .models import (
    Ballot,
    BallotSelection,
    Candidate,
    CandidateStatus,
    Election,
    ElectionParticipation,
    ElectionStatus,
)


class ElectionTestData(TestCase):
    def setUp(self):
        self.association = Association.objects.create(name="Computer")
        self.major = Major.objects.create(
            name="Software Engineering",
            faculty_code="01",
            major_code="0101",
            association=self.association,
        )
        self.student_user = User.objects.create_user(
            username="student", password="secret-pass"
        )
        self.voter_user = User.objects.create_user(
            username="voter", password="secret-pass"
        )
        self.student = StudentProfile.objects.create(
            user=self.student_user, student_number="40123456", major=self.major
        )
        self.voter = StudentProfile.objects.create(
            user=self.voter_user, student_number="40123457", major=self.major
        )

        now = timezone.now()
        self.election = Election.objects.create(
            association=self.association,
            title="Board Election 2026",
            description="Association board election",
            registration_start=now,
            registration_end=now + timedelta(days=3),
            voting_start=now + timedelta(days=4),
            voting_end=now + timedelta(days=5),
            max_votes=2,
            status=ElectionStatus.REGISTRATION,
        )


class ElectionRelationTests(ElectionTestData):
    def test_full_election_flow(self):
        candidate = Candidate.objects.create(
            election=self.election,
            student=self.student,
            statement="I will help.",
        )
        participation = ElectionParticipation.objects.create(
            election=self.election, student=self.voter
        )
        ballot = Ballot.objects.create(election=self.election)
        selection = BallotSelection.objects.create(
            ballot=ballot, candidate=candidate
        )

        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertEqual(self.election.candidates.get(), candidate)
        self.assertEqual(self.student.candidacies.get(), candidate)

        self.assertEqual(self.election.participations.get(), participation)
        self.assertEqual(self.voter.participations.get(), participation)

        self.assertEqual(self.election.ballots.get(), ballot)
        self.assertEqual(ballot.selections.get(), selection)
        self.assertEqual(candidate.selections.get(), selection)

    def test_related_names(self):
        self.assertEqual(self.association.elections.get(), self.election)
        self.assertIn(self.election, self.student.major.association.elections.all())


class ElectionConstraintTests(ElectionTestData):
    def test_candidate_unique_per_election(self):
        Candidate.objects.create(election=self.election, student=self.student)

        with self.assertRaises(IntegrityError), transaction.atomic():
            Candidate.objects.create(election=self.election, student=self.student)

    def test_participation_unique_per_election(self):
        ElectionParticipation.objects.create(
            election=self.election, student=self.voter
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            ElectionParticipation.objects.create(
                election=self.election, student=self.voter
            )

    def test_ballot_selection_unique_per_ballot(self):
        candidate = Candidate.objects.create(
            election=self.election, student=self.student
        )
        ballot = Ballot.objects.create(election=self.election)
        BallotSelection.objects.create(ballot=ballot, candidate=candidate)

        with self.assertRaises(IntegrityError), transaction.atomic():
            BallotSelection.objects.create(ballot=ballot, candidate=candidate)

    def test_registration_window_is_validated(self):
        now = timezone.now()

        with self.assertRaises(IntegrityError), transaction.atomic():
            Election.objects.create(
                association=self.association,
                title="Broken election",
                registration_start=now,
                registration_end=now - timedelta(days=1),
                voting_start=now,
                voting_end=now + timedelta(days=1),
            )


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class AdminSmokeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username="admin", password="secret-pass"
        )

    def test_all_model_changelists_render(self):
        self.client.force_login(self.admin)

        routes = [
            "admin:accounts_user_changelist",
            "admin:accounts_studentprofile_changelist",
            "admin:associations_association_changelist",
            "admin:associations_major_changelist",
            "admin:associations_associationmembership_changelist",
            "admin:elections_election_changelist",
            "admin:elections_candidate_changelist",
            "admin:elections_electionparticipation_changelist",
            "admin:elections_ballot_changelist",
            "admin:elections_ballotselection_changelist",
        ]

        for route in routes:
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertEqual(response.status_code, 200)

    def test_user_and_election_add_forms_render(self):
        self.client.force_login(self.admin)

        for route in ("admin:accounts_user_add", "admin:elections_election_add"):
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertEqual(response.status_code, 200)

    def test_superuser_can_authenticate_with_uuid_model(self):
        self.assertTrue(
            self.client.login(username="admin", password="secret-pass")
        )

    def test_user_change_page_renders(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("admin:accounts_user_change", args=[self.admin.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_admin_can_create_user_through_form(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("admin:accounts_user_add"),
            {
                "username": "newstudent",
                "role": "student",
                "password1": "S3cure-pass!",
                "password2": "S3cure-pass!",
            },
        )

        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="newstudent")
        self.assertEqual(user.role, "student")
        self.assertTrue(user.check_password("S3cure-pass!"))
