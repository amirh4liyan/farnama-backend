from django.contrib import admin

from .models import (
    Ballot,
    BallotSelection,
    Candidate,
    Election,
    ElectionParticipation,
)


@admin.register(Election)
class ElectionAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "association",
        "status",
        "voting_start",
        "voting_end",
        "max_votes",
    )
    list_filter = ("status", "association")
    search_fields = ("title", "association__name")
    autocomplete_fields = ("association",)
    date_hierarchy = "voting_start"


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ("student", "election", "status")
    list_filter = ("status", "election")
    search_fields = (
        "student__student_number",
        "student__user__username",
        "election__title",
    )
    autocomplete_fields = ("election", "student")


@admin.register(ElectionParticipation)
class ElectionParticipationAdmin(admin.ModelAdmin):
    list_display = ("student", "election", "submitted_at")
    list_filter = ("election",)
    search_fields = (
        "student__student_number",
        "student__user__username",
        "election__title",
    )
    autocomplete_fields = ("election", "student")
    date_hierarchy = "submitted_at"


@admin.register(Ballot)
class BallotAdmin(admin.ModelAdmin):
    list_display = ("id", "election", "created_at")
    list_filter = ("election",)
    search_fields = ("election__title",)
    autocomplete_fields = ("election",)
    date_hierarchy = "created_at"


@admin.register(BallotSelection)
class BallotSelectionAdmin(admin.ModelAdmin):
    list_display = ("ballot", "candidate")
    list_filter = ("ballot__election",)
    search_fields = (
        "ballot__election__title",
        "candidate__student__student_number",
    )
    autocomplete_fields = ("ballot", "candidate")
