from django.db import models
from django.utils.translation import gettext_lazy as _

from accounts.models import StudentProfile
from associations.models import Association


class ElectionStatus(models.TextChoices):
    DRAFT = "draft", _("Draft")
    REGISTRATION = "registration", _("Registration")
    VOTING = "voting", _("Voting")
    FINISHED = "finished", _("Finished")
    CANCELLED = "cancelled", _("Cancelled")


class CandidateStatus(models.TextChoices):
    PENDING = "pending", _("Pending")
    APPROVED = "approved", _("Approved")
    REJECTED = "rejected", _("Rejected")


class Election(models.Model):
    """An election held by a single association."""

    association = models.ForeignKey(
        Association,
        on_delete=models.PROTECT,
        related_name="elections",
        verbose_name=_("association"),
    )
    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    registration_start = models.DateTimeField(_("registration start"))
    registration_end = models.DateTimeField(_("registration end"))
    voting_start = models.DateTimeField(_("voting start"))
    voting_end = models.DateTimeField(_("voting end"))
    max_votes = models.PositiveIntegerField(_("max votes"), default=1)
    status = models.CharField(
        _("status"),
        max_length=16,
        choices=ElectionStatus.choices,
        default=ElectionStatus.DRAFT,
    )

    class Meta:
        verbose_name = _("election")
        verbose_name_plural = _("elections")
        ordering = ("-voting_start",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(registration_end__gte=models.F("registration_start")),
                name="election_registration_window_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(voting_end__gte=models.F("voting_start")),
                name="election_voting_window_valid",
            ),
        ]

    def __str__(self):
        return self.title


class Candidate(models.Model):
    """A student running in an election."""

    election = models.ForeignKey(
        Election,
        on_delete=models.CASCADE,
        related_name="candidates",
        verbose_name=_("election"),
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="candidacies",
        verbose_name=_("student"),
    )
    statement = models.TextField(_("statement"), blank=True)
    status = models.CharField(
        _("status"),
        max_length=16,
        choices=CandidateStatus.choices,
        default=CandidateStatus.PENDING,
    )

    class Meta:
        verbose_name = _("candidate")
        verbose_name_plural = _("candidates")
        ordering = ("election", "student")
        constraints = [
            models.UniqueConstraint(
                fields=("election", "student"),
                name="unique_candidate_per_election",
            ),
        ]

    def __str__(self):
        return f"{self.student} @ {self.election}"


class ElectionParticipation(models.Model):
    """Records that a student voted, preventing duplicate votes."""

    election = models.ForeignKey(
        Election,
        on_delete=models.CASCADE,
        related_name="participations",
        verbose_name=_("election"),
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="participations",
        verbose_name=_("student"),
    )
    submitted_at = models.DateTimeField(_("submitted at"), auto_now_add=True)

    class Meta:
        verbose_name = _("election participation")
        verbose_name_plural = _("election participations")
        ordering = ("-submitted_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("election", "student"),
                name="unique_participation_per_election",
            ),
        ]

    def __str__(self):
        return f"{self.student} → {self.election}"


class Ballot(models.Model):
    """A submitted ballot for an election."""

    election = models.ForeignKey(
        Election,
        on_delete=models.CASCADE,
        related_name="ballots",
        verbose_name=_("election"),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("ballot")
        verbose_name_plural = _("ballots")
        ordering = ("-created_at",)

    def __str__(self):
        return f"Ballot #{self.pk} · {self.election}"


class BallotSelection(models.Model):
    """A single candidate selected on a ballot."""

    ballot = models.ForeignKey(
        Ballot,
        on_delete=models.CASCADE,
        related_name="selections",
        verbose_name=_("ballot"),
    )
    candidate = models.ForeignKey(
        Candidate,
        on_delete=models.CASCADE,
        related_name="selections",
        verbose_name=_("candidate"),
    )

    class Meta:
        verbose_name = _("ballot selection")
        verbose_name_plural = _("ballot selections")
        constraints = [
            models.UniqueConstraint(
                fields=("ballot", "candidate"),
                name="unique_selection_per_ballot",
            ),
        ]

    def __str__(self):
        return f"{self.ballot} → {self.candidate}"
