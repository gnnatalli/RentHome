from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.utils import timezone

from apps.bookings.choices import BookingStatus
from apps.bookings.models import Booking
from apps.listings.models import Listing


@pytest.mark.django_db
def test_create_booking_defaults_and_str(tenant_user, listing_obj):
    start = date.today() + timedelta(days=7)
    end = start + timedelta(days=3)

    booking = Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=start,
        end_date=end,
        total_price=Decimal('300.00'),
    )

    assert booking.pk is not None
    assert booking.guests_count == 1
    assert booking.status == BookingStatus.PENDING
    assert booking.cancellation_reason == ''
    assert booking.cancelled_at is None
    assert booking.created_at is not None
    assert booking.updated_at is not None
    assert str(booking) == (
        f'Booking #{booking.pk}: {listing_obj.title} '
        f'({start} to {end}) [{BookingStatus.PENDING}]'
    )


@pytest.mark.django_db
def test_save_sets_cancelled_at_when_cancelled_and_preserves_existing(
    tenant_user, listing_obj
):
    start = date.today() + timedelta(days=10)
    end = start + timedelta(days=2)

    booking = Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=start,
        end_date=end,
        total_price=Decimal('200.00'),
    )

    booking.status = BookingStatus.CANCELLED
    booking.cancellation_reason = 'Change of plans'
    booking.save()
    booking.refresh_from_db()

    assert booking.cancelled_at is not None
    first_cancelled_at = booking.cancelled_at

    booking.cancellation_reason = 'Updated reason'
    booking.save()
    booking.refresh_from_db()

    assert booking.cancelled_at == first_cancelled_at


@pytest.mark.django_db
def test_ordering_newest_created_first(tenant_user, listing_obj):
    d1 = date.today() + timedelta(days=1)
    d2 = date.today() + timedelta(days=2)
    d3 = date.today() + timedelta(days=3)
    d4 = date.today() + timedelta(days=4)

    older = Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=d1,
        end_date=d2,
        total_price=Decimal('100.00'),
    )
    newer = Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=d3,
        end_date=d4,
        total_price=Decimal('100.00'),
    )

    Booking.objects.filter(pk=older.pk).update(
        created_at=timezone.now() - timedelta(hours=2)
    )
    Booking.objects.filter(pk=newer.pk).update(
        created_at=timezone.now() - timedelta(minutes=5)
    )

    ordered_ids = list(Booking.objects.values_list('id', flat=True))
    assert ordered_ids.index(newer.pk) < ordered_ids.index(older.pk)


@pytest.mark.django_db
def test_end_date_must_be_after_start_date_constraint(tenant_user, listing_obj):
    same_day = date.today() + timedelta(days=5)

    with pytest.raises(IntegrityError):
        Booking.objects.create(
            listing=listing_obj,
            tenant=tenant_user,
            start_date=same_day,
            end_date=same_day,
            total_price=Decimal('100.00'),
        )


@pytest.mark.django_db
def test_invalid_status_constraint(tenant_user, listing_obj):
    start = date.today() + timedelta(days=5)
    end = start + timedelta(days=2)

    with pytest.raises(IntegrityError):
        Booking.objects.create(
            listing=listing_obj,
            tenant=tenant_user,
            start_date=start,
            end_date=end,
            total_price=Decimal('150.00'),
            status='not_a_real_status',
        )


@pytest.mark.django_db
def test_deleting_listing_or_tenant_raises_protected_error(tenant_user, listing_obj):
    start = date.today() + timedelta(days=14)
    end = start + timedelta(days=3)

    Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=start,
        end_date=end,
        total_price=Decimal('250.00'),
    )

    with pytest.raises(ProtectedError):
        Listing.all_objects.filter(pk=listing_obj.pk).delete()

    with pytest.raises(ProtectedError):
        tenant_user.delete()
