from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AssociationMembershipViewSet,
    AssociationViewSet,
    MajorViewSet,
)

router = DefaultRouter()
router.register("associations", AssociationViewSet, basename="association")
router.register("majors", MajorViewSet, basename="major")
router.register("memberships", AssociationMembershipViewSet, basename="membership")

urlpatterns = [
    path("", include(router.urls)),
]
