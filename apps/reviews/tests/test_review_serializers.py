from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.test import APIRequestFactory

from apps.bookings.choices import BookingStatus
from apps.bookings.models import Booking
from apps.listings.models import Listing
from apps.reviews.choices import Rating
from apps.reviews.constants import REVIEW_WINDOW_DAYS
from apps.reviews.models import Review
from apps.reviews.serializers import ReviewCreateSerializer, ReviewListSerializer


def _request_with_user(user=None):
    factory = APIRequestFactory()
    request = factory.post('/api/reviews/')
    request.user = user if user is not None else AnonymousUser()
    return {'request': request}


def _make_booking(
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
def test_create_serializer_sets_author_and_defaults_listing(tenant_user, listing_obj):
    booking = _make_booking(tenant_user, listing_obj)

    serializer = ReviewCreateSerializer(
        data={
            'booking': booking.pk,
            'rating': Rating.FIVE,
            'comment': '  Clean and quiet apartment  ',
        },
        context=_request_with_user(tenant_user),
    )

    assert serializer.is_valid(), serializer.errors
    review = serializer.save()

    assert review.pk is not None
    assert review.author == tenant_user
    assert review.listing == listing_obj
    assert review.comment == 'Clean and quiet apartment'


@pytest.mark.django_db
def test_create_serializer_rejects_short_comment_and_mismatched_listing(
    owner_user, tenant_user, listing_obj
):
    booking = _make_booking(tenant_user, listing_obj)

    short_comment = ReviewCreateSerializer(
        data={
            'booking': booking.pk,
            'rating': Rating.FOUR,
            'comment': 'ab',
        },
        context=_request_with_user(tenant_user),
    )
    assert not short_comment.is_valid()
    assert 'comment' in short_comment.errors

    other_listing = Listing.objects.create(
        owner=owner_user,
        title='Other Apartment',
        description='Another place',
        city='Dresden',
        address='Scheffelstrasse 8',
        price=Decimal('110.00'),
        rooms=2,
        listing_type=listing_obj.listing_type,
    )
    wrong_listing = ReviewCreateSerializer(
        data={
            'booking': booking.pk,
            'listing': other_listing.pk,
            'rating': Rating.FOUR,
            'comment': 'Mismatch test',
        },
        context=_request_with_user(tenant_user),
    )
    assert not wrong_listing.is_valid()
    assert 'listing' in wrong_listing.errors


@pytest.mark.django_db
def test_create_serializer_rejects_wrong_tenant_uncompleted_or_expired_booking(
    owner_user, tenant_user, listing_obj
):
    booking = _make_booking(tenant_user, listing_obj)

    # Чужой пользователь (не tenant бронирования)
    wrong_user = ReviewCreateSerializer(
        data={
            'booking': booking.pk,
            'rating': Rating.FIVE,
            'comment': 'Not my booking',
        },
        context=_request_with_user(owner_user),
    )
    assert not wrong_user.is_valid()
    assert 'booking' in wrong_user.errors

    # Бронирование не в статусе COMPLETED
    pending_booking = _make_booking(
        tenant_user,
        listing_obj,
        days_ago_start=12,
        days_ago_end=9,
        status=BookingStatus.APPROVED,
    )
    not_completed = ReviewCreateSerializer(
        data={
            'booking': pending_booking.pk,
            'rating': Rating.FIVE,
            'comment': 'Still pending completion',
        },
        context=_request_with_user(tenant_user),
    )
    assert not not_completed.is_valid()
    assert 'booking' in not_completed.errors

    # Истекло окно отзыва
    expired_booking = _make_booking(
        tenant_user,
        listing_obj,
        days_ago_start=REVIEW_WINDOW_DAYS + 10,
        days_ago_end=REVIEW_WINDOW_DAYS + 1,
    )
    expired = ReviewCreateSerializer(
        data={
            'booking': expired_booking.pk,
            'rating': Rating.FOUR,
            'comment': 'Too late after checkout',
        },
        context=_request_with_user(tenant_user),
    )
    assert not expired.is_valid()
    assert 'booking' in expired.errors


@pytest.mark.django_db
def test_create_serializer_blocks_duplicate_review_and_anonymous_save(
    tenant_user, listing_obj
):
    booking = _make_booking(tenant_user, listing_obj)
    Review.objects.create(
        listing=listing_obj,
        booking=booking,
        author=tenant_user,
        rating=Rating.FIVE,
        comment='First review',
    )

    duplicate = ReviewCreateSerializer(
        data={
            'booking': booking.pk,
            'rating': Rating.FOUR,
            'comment': 'Second review attempt',
        },
        context=_request_with_user(tenant_user),
    )
    assert not duplicate.is_valid()
    assert 'booking' in duplicate.errors

    second_booking = _make_booking(
        tenant_user, listing_obj, days_ago_start=8, days_ago_end=4
    )
    anon_serializer = ReviewCreateSerializer(
        data={
            'booking': second_booking.pk,
            'rating': Rating.FIVE,
            'comment': 'Anonymous author check',
        },
        context=_request_with_user(AnonymousUser()),
    )
    assert anon_serializer.is_valid(), anon_serializer.errors
    with pytest.raises(DRFValidationError) as exc_info:
        anon_serializer.save()

    assert 'author' in exc_info.value.detail


@pytest.mark.django_db
def test_list_serializer_output_fields(tenant_user, listing_obj):
    booking = _make_booking(tenant_user, listing_obj)
    review = Review.objects.create(
        listing=listing_obj,
        booking=booking,
        author=tenant_user,
        rating=Rating.FIVE,
        comment='Great experience',
    )

    data = ReviewListSerializer(review).data
    assert data['id'] == review.pk
    assert data['listing'] == listing_obj.pk
    assert data['listing_title'] == listing_obj.title
    assert data['booking'] == booking.pk
    assert data['author'] == tenant_user.pk
    assert data['author_email'] == tenant_user.email
    assert data['author_username'] == tenant_user.username
    assert data['rating'] == Rating.FIVE
    assert 'rating_display' in data
    assert data['comment'] == 'Great experience'
