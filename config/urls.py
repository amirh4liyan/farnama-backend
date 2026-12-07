from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def health_check(request):
    return Response(
        {
            "status": "success",
            "message": "Farnama REST API is working",
            "received_data": request.data,
        }
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def api_index(request):
    """Public entry point so the local server is testable from the root URL."""

    return Response(
        {
            "status": "success",
            "message": "Farnama REST API is working",
            "authentication": "JWT Bearer",
            "endpoints": {
                "health": "/api/health/",
                "register": "/api/auth/register/",
                "login": "/api/auth/login/",
                "refresh": "/api/auth/refresh/",
                "current_user": "/api/auth/me/",
                "users": "/api/users/",
                "student_profiles": "/api/student-profiles/",
                "associations": "/api/associations/",
                "majors": "/api/majors/",
                "memberships": "/api/memberships/",
                "elections": "/api/elections/",
                "candidates": "/api/candidates/",
                "admin": "/admin/",
            },
        }
    )


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", api_index, name="api-index"),
    path("api/", api_index, name="api-index-api"),
    path("api/", include("accounts.urls")),
    path("api/", include("associations.urls")),
    path("api/", include("elections.urls")),
    path("api/health/", health_check, name="health"),
    # Kept for backwards compatibility with the first connectivity test.
    path("api/test/", health_check, name="test_api"),
]
