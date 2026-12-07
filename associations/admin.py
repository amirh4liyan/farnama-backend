from django.contrib import admin

from .models import Association, AssociationMembership, Major


@admin.register(Association)
class AssociationAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(Major)
class MajorAdmin(admin.ModelAdmin):
    list_display = ("name", "faculty_code", "major_code", "association")
    list_filter = ("association",)
    search_fields = ("name", "faculty_code", "major_code", "association__name")
    autocomplete_fields = ("association",)


@admin.register(AssociationMembership)
class AssociationMembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "association", "role", "is_active", "joined_at")
    list_filter = ("role", "is_active", "association")
    search_fields = ("user__username", "association__name")
    autocomplete_fields = ("user", "association")
