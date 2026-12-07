from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsStaffOrReadOnly(BasePermission):
    """Authenticated users may read; only staff may write."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return bool(request.user and request.user.is_staff)


class IsStaffOrSelf(BasePermission):
    """Staff manage every user; a user may read/update their own record."""

    def has_permission(self, request, view):
        action = getattr(view, "action", None)
        if action in {"list", "create", "destroy"}:
            return bool(request.user and request.user.is_staff)
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        return bool(request.user and (request.user.is_staff or obj == request.user))


class IsStaffOrProfileOwner(BasePermission):
    """Staff manage every profile; a student may read/update their own."""

    def has_permission(self, request, view):
        action = getattr(view, "action", None)
        if action in {"list", "create", "destroy"}:
            return bool(request.user and request.user.is_staff)
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        return bool(
            request.user
            and (request.user.is_staff or obj.user_id == request.user.id)
        )
