from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from associations.models import Major

from .models import Role, StudentProfile, User


class StudentProfileSerializer(serializers.ModelSerializer):
    """Read serializer used for nested output and student self-updates."""

    user_username = serializers.CharField(source="user.username", read_only=True)
    major_name = serializers.CharField(source="major.name", read_only=True)
    association_name = serializers.CharField(
        source="major.association.name", read_only=True
    )

    class Meta:
        model = StudentProfile
        fields = (
            "id",
            "user",
            "user_username",
            "student_number",
            "major",
            "major_name",
            "association_name",
            "national_id",
        )
        read_only_fields = ("id", "user", "student_number", "major")


class StudentProfileAdminSerializer(serializers.ModelSerializer):
    """Staff serializer: allows linking a profile to any user and major."""

    user_username = serializers.CharField(source="user.username", read_only=True)
    major_name = serializers.CharField(source="major.name", read_only=True)
    association_name = serializers.CharField(
        source="major.association.name", read_only=True
    )

    class Meta:
        model = StudentProfile
        fields = (
            "id",
            "user",
            "user_username",
            "student_number",
            "major",
            "major_name",
            "association_name",
            "national_id",
        )
        read_only_fields = ("id", "user_username", "major_name", "association_name")


class UserSerializer(serializers.ModelSerializer):
    student_profile = StudentProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "role",
            "is_active",
            "is_staff",
            "student_profile",
        )
        read_only_fields = ("id", "is_staff")


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ("id", "username", "password", "role", "is_active")
        read_only_fields = ("id",)

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


class UserAdminUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "role", "is_active")
        read_only_fields = ("id",)


class UserSelfUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username")
        read_only_fields = ("id",)


class StudentRegistrationSerializer(serializers.Serializer):
    """Public registration: creates a student User and StudentProfile together."""

    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)
    student_number = serializers.CharField(max_length=20)
    major = serializers.PrimaryKeyRelatedField(queryset=Major.objects.all())
    national_id = serializers.CharField(
        max_length=10, required=False, allow_blank=True, default=""
    )

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate_student_number(self, value):
        if StudentProfile.objects.filter(student_number=value).exists():
            raise serializers.ValidationError(
                "This student number is already registered."
            )
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "Passwords do not match."}
            )

        candidate_user = User(
            username=attrs.get("username", ""), role=Role.STUDENT
        )
        validate_password(attrs["password"], candidate_user)
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        student_number = validated_data.pop("student_number")
        major = validated_data.pop("major")
        national_id = validated_data.pop("national_id", "")

        with transaction.atomic():
            user = User.objects.create_user(
                username=validated_data["username"],
                password=password,
                role=Role.STUDENT,
            )
            StudentProfile.objects.create(
                user=user,
                student_number=student_number,
                major=major,
                national_id=national_id,
            )

        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Adds the serialized user to the standard access/refresh response."""

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value):
        validate_password(value, self.context["request"].user)
        return value

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        return user
