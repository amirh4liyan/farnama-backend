from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from config.permissions import IsStaffOrProfileOwner, IsStaffOrSelf

from .models import StudentProfile, User
from .serializers import (
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
    StudentProfileAdminSerializer,
    StudentProfileSerializer,
    StudentRegistrationSerializer,
    UserAdminUpdateSerializer,
    UserCreateSerializer,
    UserSelfUpdateSerializer,
    UserSerializer,
)


class RegisterView(APIView):
    """Public student registration; returns a JWT pair immediately."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = StudentRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]
    authentication_classes = []


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSelfUpdateSerializer(
            request.user, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Password changed successfully."})


class UserViewSet(viewsets.ModelViewSet):
    """Staff manage all users; each user can read/update their own record."""

    queryset = User.objects.select_related(
        "student_profile",
        "student_profile__major",
        "student_profile__major__association",
    ).all()
    permission_classes = [IsStaffOrSelf]
    search_fields = ("username",)
    ordering_fields = ("username", "role", "is_active")
    ordering = ("username",)

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        if self.action in ("update", "partial_update"):
            if self.request.user.is_staff:
                return UserAdminUpdateSerializer
            return UserSelfUpdateSerializer
        return UserSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        role = self.request.query_params.get("role")
        if role:
            queryset = queryset.filter(role=role)

        is_active = self.request.query_params.get("is_active")
        if is_active in ("true", "false"):
            queryset = queryset.filter(is_active=is_active == "true")

        return queryset


class StudentProfileViewSet(viewsets.ModelViewSet):
    """Staff manage all profiles; students may update their own national ID."""

    queryset = StudentProfile.objects.select_related(
        "user", "major", "major__association"
    ).all()
    permission_classes = [IsStaffOrProfileOwner]
    search_fields = ("student_number", "user__username", "national_id")
    ordering_fields = ("student_number",)
    ordering = ("student_number",)

    def get_serializer_class(self):
        if self.action == "create":
            return StudentProfileAdminSerializer
        if self.action in ("update", "partial_update") and self.request.user.is_staff:
            return StudentProfileAdminSerializer
        return StudentProfileSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        major = self.request.query_params.get("major")
        if major:
            queryset = queryset.filter(major_id=major)

        association = self.request.query_params.get("association")
        if association:
            queryset = queryset.filter(major__association_id=association)

        return queryset
