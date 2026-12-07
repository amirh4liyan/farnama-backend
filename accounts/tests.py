import uuid

from django.db import IntegrityError, transaction
from django.test import TestCase

from associations.models import Association, Major

from .models import Role, StudentProfile, User


class UserModelTests(TestCase):
    def test_uuid_primary_key_role_and_password(self):
        user = User.objects.create_user(
            username="alice", password="secret-pass", role=Role.STUDENT
        )

        self.assertIsInstance(user.pk, uuid.UUID)
        self.assertEqual(user.role, Role.STUDENT)
        self.assertTrue(user.check_password("secret-pass"))
        self.assertEqual(str(user), "alice")

    def test_create_superuser_sets_admin_flags(self):
        admin = User.objects.create_superuser(
            username="root", password="secret-pass"
        )

        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_active)

    def test_default_role_is_student(self):
        user = User.objects.create_user(username="bob", password="secret-pass")
        self.assertEqual(user.role, Role.STUDENT)


class StudentProfileTests(TestCase):
    def setUp(self):
        self.association = Association.objects.create(name="Computer")
        self.major = Major.objects.create(
            name="Software Engineering",
            faculty_code="01",
            major_code="0101",
            association=self.association,
        )
        self.user = User.objects.create_user(username="carol", password="secret-pass")

    def test_one_to_one_relationship_with_user(self):
        profile = StudentProfile.objects.create(
            user=self.user,
            student_number="40123456",
            major=self.major,
        )

        self.assertEqual(profile.user, self.user)
        self.assertEqual(self.user.student_profile, profile)
        self.assertEqual(profile.major, self.major)
        self.assertIn(profile, self.major.students.all())

    def test_student_number_is_unique(self):
        StudentProfile.objects.create(
            user=self.user, student_number="40123456", major=self.major
        )
        other = User.objects.create_user(username="dave", password="secret-pass")

        with self.assertRaises(IntegrityError), transaction.atomic():
            StudentProfile.objects.create(
                user=other, student_number="40123456", major=self.major
            )
