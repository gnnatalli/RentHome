from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOwnerOrReadOnly(BasePermission):
    """Allow read access to anyone; write/delete only to object owner or staff."""

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_staff:
            return True
        return getattr(obj, 'owner_id', None) == user.id


class IsAuthorOrReadOnly(BasePermission):
    """Allow read access to anyone; write/delete only to object author or staff."""

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_staff:
            return True
        return getattr(obj, 'author_id', None) == user.id


class IsBookingParticipant(BasePermission):
    """Allow access only to booking tenant, listing owner, or staff."""

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_staff:
            return True
        tenant_id = getattr(obj, 'tenant_id', None)
        listing = getattr(obj, 'listing', None)
        owner_id = getattr(listing, 'owner_id', None)
        return user.id in (tenant_id, owner_id)


class IsBookingTenant(BasePermission):
    """Allow object access only to the tenant who created the booking or staff."""

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_staff:
            return True
        return getattr(obj, 'tenant_id', None) == user.id


class IsListingOwner(BasePermission):
    """Allow object access only to the owner of the related listing or staff."""

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_staff:
            return True
        listing = getattr(obj, 'listing', obj)
        return getattr(listing, 'owner_id', None) == user.id


class IsSelfOrStaff(BasePermission):
    """Allow access only to the user themselves or staff."""

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_staff:
            return True
        return obj.pk == user.pk
