from django.db.models import Count
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from config.permissions import IsStaffOrReadOnly

from .models import Association, AssociationMembership, Major
from .serializers import (
    AssociationMembershipSerializer,
    AssociationSerializer,
    MajorSerializer,
)


class PublicMajorListView(APIView):
    """فهرست رشته‌ها بدون نیاز به احراز هویت — برای صفحه‌ی ثبت‌نام دانشجو."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        majors = Major.objects.select_related("association").order_by("name")
        return Response(MajorSerializer(majors, many=True).data)


class AssociationViewSet(viewsets.ModelViewSet):
    serializer_class = AssociationSerializer
    permission_classes = [IsStaffOrReadOnly]
    search_fields = ("name", "description")
    ordering_fields = ("name", "is_active")
    ordering = ("name",)

    def get_queryset(self):
        queryset = Association.objects.annotate(majors_count=Count("majors"))

        is_active = self.request.query_params.get("is_active")
        if is_active in ("true", "false"):
            queryset = queryset.filter(is_active=is_active == "true")

        return queryset


class MajorViewSet(viewsets.ModelViewSet):
    queryset = Major.objects.select_related("association").all()
    serializer_class = MajorSerializer
    permission_classes = [IsStaffOrReadOnly]
    search_fields = ("name", "faculty_code", "major_code", "association__name")
    ordering_fields = ("name", "faculty_code", "major_code")
    ordering = ("name",)

    def get_queryset(self):
        queryset = super().get_queryset()

        association = self.request.query_params.get("association")
        if association:
            queryset = queryset.filter(association_id=association)

        faculty_code = self.request.query_params.get("faculty_code")
        if faculty_code:
            queryset = queryset.filter(faculty_code=faculty_code)

        major_code = self.request.query_params.get("major_code")
        if major_code:
            queryset = queryset.filter(major_code=major_code)

        return queryset


class AssociationMembershipViewSet(viewsets.ModelViewSet):
    queryset = AssociationMembership.objects.select_related(
        "user", "association"
    ).all()
    serializer_class = AssociationMembershipSerializer
    permission_classes = [IsStaffOrReadOnly]
    search_fields = ("user__username", "association__name")
    ordering_fields = ("joined_at", "role", "is_active")
    ordering = ("-joined_at",)

    def get_queryset(self):
        queryset = super().get_queryset()

        association = self.request.query_params.get("association")
        if association:
            queryset = queryset.filter(association_id=association)

        user = self.request.query_params.get("user")
        if user:
            queryset = queryset.filter(user_id=user)

        role = self.request.query_params.get("role")
        if role:
            queryset = queryset.filter(role=role)

        is_active = self.request.query_params.get("is_active")
        if is_active in ("true", "false"):
            queryset = queryset.filter(is_active=is_active == "true")

        return queryset
