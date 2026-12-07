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


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("accounts.urls")),
    path("api/", include("associations.urls")),
    path("api/", include("elections.urls")),
    path("api/health/", health_check, name="health"),
    # Kept for backwards compatibility with the first connectivity test.
    path("api/test/", health_check, name="test_api"),
]
