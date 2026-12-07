from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Association(models.Model):
    """Student association; owns majors and elections."""

    name = models.CharField(_("name"), max_length=120)
    description = models.TextField(_("description"), blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("association")
        verbose_name_plural = _("associations")
        ordering = ("name",)

    def __str__(self):
        return self.name


class Major(models.Model):
    """Academic major; each major belongs to exactly one association."""

    name = models.CharField(_("name"), max_length=120)
    faculty_code = models.CharField(_("faculty code"), max_length=20)
    major_code = models.CharField(_("major code"), max_length=20)
    association = models.ForeignKey(
        Association,
        on_delete=models.PROTECT,
        related_name="majors",
        verbose_name=_("association"),
    )

    class Meta:
        verbose_name = _("major")
        verbose_name_plural = _("majors")
        ordering = ("name",)

    def __str__(self):
        return self.name


class MembershipRole(models.TextChoices):
    MEMBER = "member", _("Member")
    SECRETARY = "secretary", _("Secretary")


class AssociationMembership(models.Model):
    """Membership of a User in an Association (separate from voting rights)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="memberships",
        verbose_name=_("user"),
    )
    association = models.ForeignKey(
        Association,
        on_delete=models.CASCADE,
        related_name="memberships",
        verbose_name=_("association"),
    )
    role = models.CharField(
        _("role"),
        max_length=16,
        choices=MembershipRole.choices,
        default=MembershipRole.MEMBER,
    )
    joined_at = models.DateTimeField(_("joined at"), auto_now_add=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("association membership")
        verbose_name_plural = _("association memberships")
        ordering = ("-joined_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("user", "association"),
                name="unique_membership_per_user_association",
            ),
        ]

    def __str__(self):
        return f"{self.user} · {self.association}"
