from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.choices import BookingStatus
from apps.bookings.models import Booking
from apps.listings.choices import ListingType
from apps.listings.models import Listing
from apps.reviews.choices import Rating
from apps.reviews.constants import REVIEW_WINDOW_DAYS
from apps.reviews.models import Review

User = get_user_model()


def _create_user(email: str, password: str = 'secret123', is_staff: bool = False):
    if hasattr(User.objects, 'create_user'):
        try:
            return User.objects.create_user(email=email, password=password, is_staff=is_staff)
        except TypeError:
            return User.objects.create_user(
                username=email,
                email=email,
                password=password,
                is_staff=is_staff,
            )
    return User.objects.create(email=email, is_staff=is_staff)


def _create_listing(owner, title: str = 'Review Flat', city: str = 'Dresden'):
    return Listing.objects.create(
        owner=owner,
        title=f'{title} {uuid4().hex[:6]}',
        description='Comfortable stay',
        city=city,
        address=f'Street {uuid4().hex[:8]}',
        price=Decimal('100.00'),
        rooms=2,
        listing_type=ListingType.APARTMENT,
        is_active=True,
    )


def _create_booking(
    listing: Listing,
    tenant,
    start_date,
    end_date,
    status: str = BookingStatus.COMPLETED,
):
    nights = max((end_date - start_date).days, 1)
    return Booking.objects.create(
        listing=listing,
        tenant=tenant,
        start_date=start_date,
        end_date=end_date,
        guests_count=1,
        total_price=Decimal(nights) * listing.price,
        status=status,
    )


@pytest.mark.django_db
def test_review_create_and_list_filter_by_listing():
    client = APIClient()
    owner = _create_user('host_rev@example.com')
    tenant = _create_user('tenant_rev@example.com')
    listing = _create_listing(owner)

    end_date = timezone.localdate() - timedelta(days=2)
    start_date = end_date - timedelta(days=3)
    booking = _create_booking(listing, tenant, start_date, end_date, status=BookingStatus.COMPLETED)

    client.force_authenticate(user=tenant)
    res = client.post(
        reverse('reviews:review_create'),
        {
            'booking': booking.id,
            'rating': Rating.FIVE,
            'comment': 'Great apartment and smooth check-in!',
        },
        format='json',
    )
    assert res.status_code == 201
    assert res.data['rating'] == Rating.FIVE
    assert res.data['author'] == tenant.id
    assert res.data['listing'] == listing.id

    list_res = client.get(reverse('reviews:review_list'), {'listing_id': listing.id})
    assert list_res.status_code == 200
    assert len(list_res.data) == 1
    assert Review.objects.count() == 1


@pytest.mark.django_db
def test_review_requires_completed_booking_and_prevents_duplicates():
    client = APIClient()
    owner = _create_user('host_comp@example.com')
    tenant = _create_user('tenant_comp@example.com')
    listing = _create_listing(owner)

    start_date = timezone.localdate() + timedelta(days=2)
    end_date = start_date + timedelta(days=2)
    pending_booking = _create_booking(listing, tenant, start_date, end_date, status=BookingStatus.PENDING)

    client.force_authenticate(user=tenant)
    bad_res = client.post(
        reverse('reviews:review_create'),
        {
            'booking': pending_booking.id,
            'rating': Rating.FOUR,
            'comment': 'Too early to review',
        },
        format='json',
    )
    assert bad_res.status_code == 400

    pending_booking.status = BookingStatus.COMPLETED
    pending_booking.end_date = timezone.localdate() - timedelta(days=1)
    pending_booking.start_date = pending_booking.end_date - timedelta(days=2)
    pending_booking.save()

    first_res = client.post(
        reverse('reviews:review_create'),
        {
            'booking': pending_booking.id,
            'rating': Rating.FOUR,
            'comment': 'Clean and quiet place',
        },
        format='json',
    )
    assert first_res.status_code == 201

    dup_res = client.post(
        reverse('reviews:review_create'),
        {
            'booking': pending_booking.id,
            'rating': Rating.FIVE,
            'comment': 'Second review attempt',
        },
        format='json',
    )
    assert dup_res.status_code == 400


@pytest.mark.django_db
def test_review_forbidden_for_other_user_and_expired_window():
    client = APIClient()
    owner = _create_user('host_win@example.com')
    tenant = _create_user('tenant_win@example.com')
    stranger = _create_user('stranger_win@example.com')
    listing = _create_listing(owner)

    expired_end = timezone.localdate() - timedelta(days=REVIEW_WINDOW_DAYS + 1)
    expired_start = expired_end - timedelta(days=2)
    expired_booking = _create_booking(
        listing, tenant, expired_start, expired_end, status=BookingStatus.COMPLETED
    )

    client.force_authenticate(user=stranger)
    stranger_res = client.post(
        reverse('reviews:review_create'),
        {
            'booking': expired_booking.id,
            'rating': Rating.THREE,
            'comment': 'Not my booking',
        },
        format='json',
    )
    assert stranger_res.status_code == 400

    client.force_authenticate(user=tenant)
    expired_res = client.post(
        reverse('reviews:review_create'),
        {
            'booking': expired_booking.id,
            'rating': Rating.THREE,
            'comment': 'Late review after deadline',
        },
        format='json',
    )
    assert expired_res.status_code == 400
