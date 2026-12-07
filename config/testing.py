from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken


def api_client_for(user):
    """Return an APIClient authenticated with a real JWT access token."""

    client = APIClient()
    access = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    return client
