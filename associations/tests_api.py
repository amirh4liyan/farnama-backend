from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Role, User
from config.testing import api_client_for

from .models import Association, AssociationMembership, Major, MembershipRole

PASSWORD = "S3cure-pass!2026"


class AssociationApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin", password=PASSWORD, role=Role.EXPERT
        )
        self.student = User.objects.create_user(
            username="student", password=PASSWORD, role=Role.STUDENT
        )
        self.association = Association.objects.create(
            name="Computer", description="Computer association"
        )
        self.major = Major.objects.create(
            name="Software Engineering",
            faculty_code="01",
            major_code="0101",
            association=self.association,
        )
        self.admin_client = api_client_for(self.admin)
        self.student_client = api_client_for(self.student)

    def test_authenticated_users_can_list_associations(self):
        response = self.student_client.get(reverse("association-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["majors_count"], 1)

    def test_staff_can_create_association(self):
        response = self.admin_client.post(
            reverse("association-list"),
            {"name": "Electrical", "description": "Electrical association"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Association.objects.filter(name="Electrical").exists())

    def test_student_cannot_create_association(self):
        response = self.student_client.post(
            reverse("association-list"),
            {"name": "Electrical"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_can_create_major(self):
        response = self.admin_client.post(
            reverse("major-list"),
            {
                "name": "Data Science",
                "faculty_code": "01",
                "major_code": "0102",
                "association": self.association.pk,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Major.objects.filter(name="Data Science").exists())

    def test_majors_can_be_filtered_by_association(self):
        other = Association.objects.create(name="Electrical")
        other_major = Major.objects.create(
            name="Power Engineering",
            faculty_code="02",
            major_code="0202",
            association=other,
        )

        response = self.student_client.get(
            reverse("major-list"), {"association": self.association.pk}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.major.pk)

    def test_staff_can_create_membership(self):
        response = self.admin_client.post(
            reverse("membership-list"),
            {
                "user": self.student.pk,
                "association": self.association.pk,
                "role": MembershipRole.MEMBER,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        membership = AssociationMembership.objects.get(user=self.student)
        self.assertEqual(membership.association, self.association)

    def test_duplicate_membership_is_rejected(self):
        AssociationMembership.objects.create(
            user=self.student, association=self.association
        )

        response = self.admin_client.post(
            reverse("membership-list"),
            {
                "user": self.student.pk,
                "association": self.association.pk,
                "role": MembershipRole.MEMBER,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("non_field_errors", response.data)

    def test_student_cannot_create_membership(self):
        response = self.student_client.post(
            reverse("membership-list"),
            {
                "user": self.student.pk,
                "association": self.association.pk,
                "role": MembershipRole.MEMBER,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_memberships_can_be_filtered_by_association(self):
        AssociationMembership.objects.create(
            user=self.student, association=self.association
        )

        response = self.student_client.get(
            reverse("membership-list"), {"association": self.association.pk}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
