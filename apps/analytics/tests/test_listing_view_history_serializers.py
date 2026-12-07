import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.test import APIRequestFactory

from apps.analytics.models import ListingViewHistory
from apps.analytics.serializers import (
    ListingViewHistoryCreateSerializer,
    ListingViewHistoryListSerializer,
)


def _make_context(user=None):
    factory = APIRequestFactory()
    request = factory.post('/api/analytics/views/')
    request.user = user if user is not None else AnonymousUser()
    return {'request': request}


@pytest.mark.django_db
def test_create_serializer_sets_authenticated_user(tenant_user, listing_obj):
    serializer = ListingViewHistoryCreateSerializer(
        data={'listing': listing_obj.pk},
        context=_make_context(tenant_user),
    )

    assert serializer.is_valid(), serializer.errors
    entry = serializer.save()

    assert entry.listing == listing_obj
    assert entry.user == tenant_user
    assert entry.viewed_at is not None


@pytest.mark.django_db
def test_create_serializer_sets_none_for_anonymous_user(listing_obj):
    serializer = ListingViewHistoryCreateSerializer(
        data={'listing': listing_obj.pk},
        context=_make_context(AnonymousUser()),
    )

    assert serializer.is_valid(), serializer.errors
    entry = serializer.save()

    assert entry.listing == listing_obj
    assert entry.user is None


@pytest.mark.django_db
def test_create_serializer_rejects_soft_deleted_listing(tenant_user, listing_obj):
    listing_obj.is_deleted = True
    listing_obj.save(update_fields=['is_deleted'])

    serializer = ListingViewHistoryCreateSerializer(
        data={'listing': listing_obj.pk},
        context=_make_context(tenant_user),
    )

    assert not serializer.is_valid()
    assert 'listing' in serializer.errors


@pytest.mark.django_db
def test_list_serializer_output_with_and_without_user(tenant_user, listing_obj):
    with_user = ListingViewHistory.objects.create(listing=listing_obj, user=tenant_user)
    without_user = ListingViewHistory.objects.create(listing=listing_obj, user=None)

    data_user = ListingViewHistoryListSerializer(with_user).data
    assert data_user['listing'] == listing_obj.pk
    assert data_user['listing_title'] == listing_obj.title
    assert data_user['listing_city'] == listing_obj.city
    assert data_user['user'] == tenant_user.pk
    assert data_user['user_email'] == tenant_user.email
    assert 'viewed_at' in data_user

    data_anon = ListingViewHistoryListSerializer(without_user).data
    assert data_anon['user'] is None
    assert data_anon['user_email'] is None
