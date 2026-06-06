from rest_framework.permissions import BasePermission


class IsOwnerOrReadOnly(BasePermission):
    message = "You do not have permission to modify this resource."

    def has_object_permission(self, request, view, obj):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True

        owner = getattr(obj, "owner", None)
        return owner is not None and owner == request.user


class IsStaffOrReadOnly(BasePermission):
    message = "Only staff users can modify this resource."

    def has_permission(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True

        return bool(request.user and request.user.is_staff)
