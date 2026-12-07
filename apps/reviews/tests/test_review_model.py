from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from apps.bookings.choices import BookingStatus
from apps.bookings.models import Booking
from apps.listings.models import Listing
from apps.reviews.choices import Rating
from apps.reviews.constants import REVIEW_WINDOW_DAYS
from apps.reviews.models import Review


def _make_completed_booking(
    tenant_user,
    listing_obj,
    *,
    days_ago_start=10,
    days_ago_end=5,
    status=BookingStatus.COMPLETED,
):
    today = timezone.localdate()
    return Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=today - timedelta(days=days_ago_start),
        end_date=today - timedelta(days=days_ago_end),
        total_price=Decimal('300.00'),
        status=status,
    )


@pytest.mark.django_db
def test_create_review_valid_and_str(tenant_user, listing_obj):
    booking = _make_completed_booking(tenant_user, listing_obj)

    review = Review.objects.create(
        listing=listing_obj,
        booking=booking,
        author=tenant_user,
        rating=Rating.FIVE,
        comment='Great stay near the center!',
    )

    assert review.pk is not None
    assert review.created_at is not None
    assert str(review) == f'{listing_obj.title} - {Rating.FIVE}/5'


@pytest.mark.django_db
def test_review_requires_completed_booking_status(tenant_user, listing_obj):
    pending_booking = _make_completed_booking(
        tenant_user,
        listing_obj,
        status=BookingStatus.PENDING,
    )

    with pytest.raises(ValidationError) as exc_info:
        Review.objects.create(
            listing=listing_obj,
            booking=pending_booking,
            author=tenant_user,
            rating=Rating.FOUR,
            comment='Too early to review',
        )

    assert 'booking' in exc_info.value.message_dict


@pytest.mark.django_db
def test_review_window_deadline(tenant_user, listing_obj):
    within_window = _make_completed_booking(
        tenant_user,
        listing_obj,
        days_ago_start=REVIEW_WINDOW_DAYS + 3,
        days_ago_end=REVIEW_WINDOW_DAYS,
    )
    valid_review = Review.objects.create(
        listing=listing_obj,
        booking=within_window,
        author=tenant_user,
        rating=Rating.FOUR,
        comment='Within review window',
    )
    assert valid_review.pk is not None

    expired_booking = _make_completed_booking(
        tenant_user,
        listing_obj,
        days_ago_start=REVIEW_WINDOW_DAYS + 10,
        days_ago_end=REVIEW_WINDOW_DAYS + 1,
    )
    with pytest.raises(ValidationError) as exc_info:
        Review.objects.create(
            listing=listing_obj,
            booking=expired_booking,
            author=tenant_user,
            rating=Rating.FIVE,
            comment='Expired window',
        )

    assert 'booking' in exc_info.value.message_dict


@pytest.mark.django_db
def test_review_author_and_listing_must_match_booking(
    owner_user, tenant_user, listing_obj
):
    booking = _make_completed_booking(tenant_user, listing_obj)

    wrong_author = Review(
        listing=listing_obj,
        booking=booking,
        author=owner_user,
        rating=Rating.FIVE,
        comment='Not the tenant',
    )
    with pytest.raises(ValidationError) as author_exc:
        wrong_author.save()
    assert 'booking' in author_exc.value.message_dict

    other_listing = Listing.objects.create(
        owner=owner_user,
        title='Other Flat',
        description='Different listing',
        city='Dresden',
        address='Wilsdruffer Str. 12',
        price=Decimal('95.00'),
        rooms=2,
        listing_type=listing_obj.listing_type,
    )
    wrong_listing = Review(
        listing=other_listing,
        booking=booking,
        author=tenant_user,
        rating=Rating.FIVE,
        comment='Different listing',
    )
    with pytest.raises(ValidationError) as listing_exc:
        wrong_listing.save()
    assert 'booking' in listing_exc.value.message_dict


@pytest.mark.django_db
def test_ordering_newest_created_first(tenant_user, listing_obj):
    b1 = _make_completed_booking(tenant_user, listing_obj, days_ago_start=10, days_ago_end=7)
    b2 = _make_completed_booking(tenant_user, listing_obj, days_ago_start=6, days_ago_end=3)

    older = Review.objects.create(
        listing=listing_obj,
        booking=b1,
        author=tenant_user,
        rating=Rating.THREE,
        comment='Older review',
    )
    newer = Review.objects.create(
        listing=listing_obj,
        booking=b2,
        author=tenant_user,
        rating=Rating.FIVE,
        comment='Newer review',
    )

    Review.objects.filter(pk=older.pk).update(
        created_at=timezone.now() - timedelta(hours=3)
    )
    Review.objects.filter(pk=newer.pk).update(
        created_at=timezone.now() - timedelta(minutes=5)
    )

    ordered_ids = list(Review.objects.values_list('id', flat=True))
    assert ordered_ids.index(newer.pk) < ordered_ids.index(older.pk)


@pytest.mark.django_db
def test_rating_check_constraint(tenant_user, listing_obj):
    booking = _make_completed_booking(tenant_user, listing_obj)

    out_of_range = Review(
        listing=listing_obj,
        booking=booking,
        author=tenant_user,
        rating=99,
        comment='Out of range rating',
    )
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            super(Review, out_of_range).save()


@pytest.mark.django_db
def test_protected_deletes_with_review(tenant_user, listing_obj):
    booking = _make_completed_booking(tenant_user, listing_obj)
    review = Review.objects.create(
        listing=listing_obj,
        booking=booking,
        author=tenant_user,
        rating=Rating.FIVE,
        comment='Solid place',
    )
    assert review.pk is not None

    with pytest.raises(ProtectedError):
        booking.delete()

    with pytest.raises(ProtectedError):
        tenant_user.delete()

    with pytest.raises(ProtectedError):
        Listing.all_objects.filter(pk=listing_obj.pk).delete()
