from datetime import timedelta

import pytest
from django.db.models import ProtectedError
from django.utils import timezone

from apps.analytics.models import ListingViewHistory
from apps.listings.models import Listing


@pytest.mark.django_db
def test_create_listing_view_history_with_user(tenant_user, listing_obj):
    entry = ListingViewHistory.objects.create(
        listing=listing_obj,
        user=tenant_user,
    )

    assert entry.pk is not None
    assert entry.listing == listing_obj
    assert entry.user == tenant_user
    assert entry.viewed_at is not None
    assert str(listing_obj.title) in str(entry)


@pytest.mark.django_db
def test_create_listing_view_history_anonymous_user(listing_obj):
    entry = ListingViewHistory.objects.create(
        listing=listing_obj,
        user=None,
    )

    assert entry.pk is not None
    assert entry.user is None
    assert listing_obj.views.filter(pk=entry.pk).exists()


@pytest.mark.django_db
def test_ordering_newest_viewed_first(tenant_user, listing_obj):
    older = ListingViewHistory.objects.create(listing=listing_obj, user=tenant_user)
    newer = ListingViewHistory.objects.create(listing=listing_obj, user=tenant_user)

    older_time = timezone.now() - timedelta(hours=2)
    newer_time = timezone.now() - timedelta(minutes=5)
    ListingViewHistory.objects.filter(pk=older.pk).update(viewed_at=older_time)
    ListingViewHistory.objects.filter(pk=newer.pk).update(viewed_at=newer_time)

    ordered_ids = list(
        ListingViewHistory.objects.filter(user=tenant_user).values_list('id', flat=True)
    )
    assert ordered_ids == [newer.pk, older.pk]


@pytest.mark.django_db
def test_deleting_user_sets_history_user_to_null(tenant_user, listing_obj):
    entry = ListingViewHistory.objects.create(
        listing=listing_obj,
        user=tenant_user,
    )

    tenant_user.delete()
    entry.refresh_from_db()

    assert entry.user is None


@pytest.mark.django_db
def test_deleting_listing_soft_deletes_and_keeps_history(tenant_user, listing_obj):
    entry = ListingViewHistory.objects.create(
        listing=listing_obj,
        user=tenant_user,
    )

    listing_obj.delete()
    listing_obj.refresh_from_db()
    entry.refresh_from_db()

    assert listing_obj.is_deleted is True
    assert listing_obj.is_active is False
    assert listing_obj.deleted_at is not None
    assert entry.listing == listing_obj


@pytest.mark.django_db
def test_hard_deleting_listing_raises_protected_error(tenant_user, listing_obj):
    ListingViewHistory.objects.create(
        listing=listing_obj,
        user=tenant_user,
    )

    with pytest.raises(ProtectedError):
        Listing.all_objects.filter(pk=listing_obj.pk).delete()
