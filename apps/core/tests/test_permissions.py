from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from rest_framework.test import APIRequestFactory

from apps.core.permissions import (
    IsAuthorOrReadOnly,
    IsBookingParticipant,
    IsBookingTenant,
    IsListingOwner,
    IsOwnerOrReadOnly,
    IsSelfOrStaff,
)


def _make_request(method: str, user=None):
    factory = APIRequestFactory()
    req = getattr(factory, method.lower())('/')
    req.user = user if user is not None else AnonymousUser()
    return req


def test_is_owner_or_read_only():
    perm = IsOwnerOrReadOnly()
    owner = SimpleNamespace(id=1, is_authenticated=True, is_staff=False)
    other = SimpleNamespace(id=2, is_authenticated=True, is_staff=False)
    staff = SimpleNamespace(id=3, is_authenticated=True, is_staff=True)
    obj = SimpleNamespace(owner_id=1)

    assert perm.has_object_permission(_make_request('GET'), None, obj) is True
    assert perm.has_object_permission(_make_request('PATCH', owner), None, obj) is True
    assert perm.has_object_permission(_make_request('DELETE', staff), None, obj) is True
    assert perm.has_object_permission(_make_request('PATCH', other), None, obj) is False
    assert perm.has_object_permission(_make_request('PATCH', AnonymousUser()), None, obj) is False


def test_is_author_or_read_only():
    perm = IsAuthorOrReadOnly()
    author = SimpleNamespace(id=10, is_authenticated=True, is_staff=False)
    stranger = SimpleNamespace(id=20, is_authenticated=True, is_staff=False)
    obj = SimpleNamespace(author_id=10)

    assert perm.has_object_permission(_make_request('GET'), None, obj) is True
    assert perm.has_object_permission(_make_request('PUT', author), None, obj) is True
    assert perm.has_object_permission(_make_request('DELETE', stranger), None, obj) is False


def test_booking_permissions_tenant_owner_stranger_and_staff():
    tenant = SimpleNamespace(id=1, is_authenticated=True, is_staff=False)
    listing_owner = SimpleNamespace(id=2, is_authenticated=True, is_staff=False)
    stranger = SimpleNamespace(id=3, is_authenticated=True, is_staff=False)
    staff = SimpleNamespace(id=4, is_authenticated=True, is_staff=True)

    listing = SimpleNamespace(owner_id=2)
    booking = SimpleNamespace(tenant_id=1, listing=listing)

    participant_perm = IsBookingParticipant()
    assert participant_perm.has_object_permission(_make_request('GET', tenant), None, booking) is True
    assert participant_perm.has_object_permission(_make_request('GET', listing_owner), None, booking) is True
    assert participant_perm.has_object_permission(_make_request('GET', staff), None, booking) is True
    assert participant_perm.has_object_permission(_make_request('GET', stranger), None, booking) is False

    tenant_perm = IsBookingTenant()
    assert tenant_perm.has_object_permission(_make_request('POST', tenant), None, booking) is True
    assert tenant_perm.has_object_permission(_make_request('POST', listing_owner), None, booking) is False

    owner_perm = IsListingOwner()
    assert owner_perm.has_object_permission(_make_request('POST', listing_owner), None, booking) is True
    assert owner_perm.has_object_permission(_make_request('POST', tenant), None, booking) is False


def test_is_self_or_staff():
    perm = IsSelfOrStaff()
    user_a = SimpleNamespace(id=1, pk=1, is_authenticated=True, is_staff=False)
    user_b = SimpleNamespace(id=2, pk=2, is_authenticated=True, is_staff=False)
    staff = SimpleNamespace(id=3, pk=3, is_authenticated=True, is_staff=True)

    assert perm.has_permission(_make_request('GET', AnonymousUser()), None) is False
    assert perm.has_permission(_make_request('GET', user_a), None) is True
    assert perm.has_object_permission(_make_request('GET', user_a), None, user_a) is True
    assert perm.has_object_permission(_make_request('GET', user_b), None, user_a) is False
    assert perm.has_object_permission(_make_request('GET', staff), None, user_a) is True
