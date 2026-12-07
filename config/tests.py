from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class PublicIndexApiTests(APITestCase):
    def test_root_returns_public_api_index(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "success")
        self.assertEqual(response.data["authentication"], "JWT Bearer")
        self.assertEqual(response.data["endpoints"]["health"], "/api/health/")
        self.assertEqual(response.data["endpoints"]["elections"], "/api/elections/")

    def test_api_root_returns_same_public_index(self):
        response = self.client.get(reverse("api-index-api"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "success")
        self.assertEqual(response.data["endpoints"]["login"], "/api/auth/login/")

    def test_health_check_is_public(self):
        response = self.client.get(reverse("health"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "Farnama REST API is working")
