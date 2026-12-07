from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.models import User

from .models import Association, AssociationMembership, Major, MembershipRole


class AssociationModelTests(TestCase):
    def setUp(self):
        self.association = Association.objects.create(
            name="Computer", description="Computer association"
        )
        self.major = Major.objects.create(
            name="Software Engineering",
            faculty_code="01",
            major_code="0101",
            association=self.association,
        )
        self.user = User.objects.create_user(username="alice", password="secret-pass")

    def test_major_belongs_to_association(self):
        self.assertEqual(self.major.association, self.association)
        self.assertIn(self.major, self.association.majors.all())

    def test_membership_relations(self):
        membership = AssociationMembership.objects.create(
            user=self.user,
            association=self.association,
            role=MembershipRole.SECRETARY,
        )

        self.assertEqual(membership.user, self.user)
        self.assertEqual(membership.association, self.association)
        self.assertEqual(membership.role, MembershipRole.SECRETARY)
        self.assertTrue(membership.is_active)
        self.assertIn(membership, self.user.memberships.all())
        self.assertIn(membership, self.association.memberships.all())

    def test_membership_is_unique_per_user_and_association(self):
        AssociationMembership.objects.create(
            user=self.user, association=self.association
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            AssociationMembership.objects.create(
                user=self.user, association=self.association
            )
