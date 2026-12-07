from rest_framework import serializers

from .models import Association, AssociationMembership, Major


class AssociationSerializer(serializers.ModelSerializer):
    majors_count = serializers.SerializerMethodField()

    class Meta:
        model = Association
        fields = ("id", "name", "description", "is_active", "majors_count")
        read_only_fields = ("id",)

    def get_majors_count(self, obj):
        annotated = getattr(obj, "majors_count", None)
        if annotated is not None:
            return annotated
        return obj.majors.count()


class MajorSerializer(serializers.ModelSerializer):
    association_name = serializers.CharField(
        source="association.name", read_only=True
    )

    class Meta:
        model = Major
        fields = (
            "id",
            "name",
            "faculty_code",
            "major_code",
            "association",
            "association_name",
        )
        read_only_fields = ("id", "association_name")


class AssociationMembershipSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source="user.username", read_only=True)
    association_name = serializers.CharField(
        source="association.name", read_only=True
    )

    class Meta:
        model = AssociationMembership
        fields = (
            "id",
            "user",
            "user_username",
            "association",
            "association_name",
            "role",
            "joined_at",
            "is_active",
        )
        read_only_fields = ("id", "joined_at", "user_username", "association_name")

    def validate(self, attrs):
        instance = self.instance
        user = attrs.get("user", getattr(instance, "user", None))
        association = attrs.get(
            "association", getattr(instance, "association", None)
        )

        duplicates = AssociationMembership.objects.filter(
            user=user, association=association
        )
        if instance is not None:
            duplicates = duplicates.exclude(pk=instance.pk)

        if duplicates.exists():
            raise serializers.ValidationError(
                "This user is already a member of this association."
            )

        return attrs
