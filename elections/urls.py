from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CandidateViewSet, ElectionViewSet

router = DefaultRouter()
router.register("elections", ElectionViewSet, basename="election")
router.register("candidates", CandidateViewSet, basename="candidate")

urlpatterns = [
    path("", include(router.urls)),
]
