from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsLocationOwnerOrAdmin(BasePermission):
    """Allow edits only for location owner or staff user."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.is_staff or obj.created_by_id == request.user.id
