from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from associations.models import Association, Major
from config.testing import api_client_for

from .models import Role, StudentProfile, User

PASSWORD = "S3cure-pass!2026"


class AuthApiTests(APITestCase):
    def setUp(self):
        self.association = Association.objects.create(name="Computer")
        self.major = Major.objects.create(
            name="Software Engineering",
            faculty_code="01",
            major_code="0101",
            association=self.association,
        )
        self.register_payload = {
            "username": "newstudent",
            "password": PASSWORD,
            "password_confirm": PASSWORD,
            "student_number": "99000001",
            "major": self.major.pk,
            "national_id": "0012345678",
        }

    def test_register_creates_user_profile_and_tokens(self):
        response = self.client.post(
            reverse("auth-register"), self.register_payload, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        user = User.objects.get(username="newstudent")
        self.assertEqual(user.role, Role.STUDENT)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertEqual(user.student_profile.student_number, "99000001")
        self.assertEqual(user.student_profile.major, self.major)

    def test_register_rejects_duplicate_username(self):
        User.objects.create_user(username="newstudent", password=PASSWORD)
        response = self.client.post(
            reverse("auth-register"), self.register_payload, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)

    def test_register_rejects_duplicate_student_number(self):
        user = User.objects.create_user(username="existing", password=PASSWORD)
        StudentProfile.objects.create(
            user=user, student_number="99000001", major=self.major
        )

        response = self.client.post(
            reverse("auth-register"), self.register_payload, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("student_number", response.data)

    def test_login_returns_tokens_and_user(self):
        User.objects.create_user(
            username="student", password=PASSWORD, role=Role.STUDENT
        )

        response = self.client.post(
            reverse("auth-login"),
            {"username": "student", "password": PASSWORD},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["username"], "student")
        self.assertEqual(response.data["user"]["role"], Role.STUDENT)

    def test_login_rejects_wrong_password(self):
        User.objects.create_user(username="student", password=PASSWORD)

        response = self.client.post(
            reverse("auth-login"),
            {"username": "student", "password": "wrong-password"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_requires_token(self):
        response = self.client.get(reverse("auth-me"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_current_user_and_profile(self):
        user = User.objects.create_user(username="student", password=PASSWORD)
        StudentProfile.objects.create(
            user=user, student_number="99000001", major=self.major
        )
        client = api_client_for(user)

        response = client.get(reverse("auth-me"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "student")
        self.assertEqual(
            response.data["student_profile"]["student_number"], "99000001"
        )

    def test_change_password(self):
        user = User.objects.create_user(username="student", password=PASSWORD)
        client = api_client_for(user)

        response = client.post(
            reverse("auth-change-password"),
            {"old_password": PASSWORD, "new_password": "N3w-pass!2026"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.check_password("N3w-pass!2026"))


class UserManagementApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin", password=PASSWORD, role=Role.EXPERT
        )
        self.student = User.objects.create_user(
            username="student", password=PASSWORD, role=Role.STUDENT
        )
        self.other = User.objects.create_user(
            username="other", password=PASSWORD, role=Role.STUDENT
        )

        self.association = Association.objects.create(name="Computer")
        self.major = Major.objects.create(
            name="Software Engineering",
            faculty_code="01",
            major_code="0101",
            association=self.association,
        )
        self.profile = StudentProfile.objects.create(
            user=self.student, student_number="99000001", major=self.major
        )
        self.other_profile = StudentProfile.objects.create(
            user=self.other, student_number="99000002", major=self.major
        )

        self.admin_client = api_client_for(self.admin)
        self.student_client = api_client_for(self.student)

    def test_staff_can_list_users(self):
        response = self.admin_client.get(reverse("user-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["count"], 3)

    def test_student_cannot_list_users(self):
        response = self.student_client.get(reverse("user-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_student_can_read_self(self):
        response = self.student_client.get(
            reverse("user-detail", args=[self.student.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_student_cannot_read_other_user(self):
        response = self.student_client.get(
            reverse("user-detail", args=[self.other.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_can_create_user(self):
        response = self.admin_client.post(
            reverse("user-list"),
            {"username": "created", "password": PASSWORD, "role": Role.STUDENT},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username="created")
        self.assertEqual(user.role, Role.STUDENT)
        self.assertTrue(user.check_password(PASSWORD))

    def test_student_cannot_create_user(self):
        response = self.student_client.post(
            reverse("user-list"),
            {"username": "created", "password": PASSWORD, "role": Role.STUDENT},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_student_can_update_own_username(self):
        response = self.student_client.patch(
            reverse("user-detail", args=[self.student.pk]),
            {"username": "renamed"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.student.refresh_from_db()
        self.assertEqual(self.student.username, "renamed")

    def test_student_cannot_change_own_role(self):
        response = self.student_client.patch(
            reverse("user-detail", args=[self.student.pk]),
            {"role": Role.EXPERT},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.student.refresh_from_db()
        self.assertEqual(self.student.role, Role.STUDENT)

    def test_student_can_update_own_national_id(self):
        response = self.student_client.patch(
            reverse("student-profile-detail", args=[self.profile.pk]),
            {"national_id": "0012345678"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.national_id, "0012345678")

    def test_student_cannot_change_own_major(self):
        other_association = Association.objects.create(name="Electrical")
        other_major = Major.objects.create(
            name="Power Engineering",
            faculty_code="02",
            major_code="0202",
            association=other_association,
        )

        response = self.student_client.patch(
            reverse("student-profile-detail", args=[self.profile.pk]),
            {"major": other_major.pk},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.major, self.major)

    def test_student_cannot_read_other_profile(self):
        response = self.student_client.get(
            reverse("student-profile-detail", args=[self.other_profile.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_can_update_student_number(self):
        response = self.admin_client.patch(
            reverse("student-profile-detail", args=[self.profile.pk]),
            {"student_number": "99000009"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.student_number, "99000009")
