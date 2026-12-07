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
from apps.listings.models import Listing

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


def _create_listing(
    owner,
    title: str = 'Apartment',
    city: str = 'Dresden',
    price: Decimal = Decimal('100.00'),
    is_active: bool = True,
    is_deleted: bool = False,
):
    field_names = {f.name for f in Listing._meta.get_fields()}
    kwargs = {
        'title': f'{title} {uuid4().hex[:6]}',
        'city': city,
    }
    if 'address' in field_names:
        kwargs['address'] = f'Street {uuid4().hex[:8]}'
    if 'price' in field_names:
        kwargs['price'] = price
    if 'rooms' in field_names:
        kwargs['rooms'] = 2
    if 'is_active' in field_names:
        kwargs['is_active'] = is_active
    if 'is_deleted' in field_names:
        kwargs['is_deleted'] = is_deleted
    if 'listing_type' in field_names:
        field = Listing._meta.get_field('listing_type')
        kwargs['listing_type'] = field.choices[0][0] if getattr(field, 'choices', None) else 'apartment'
    if 'owner' in field_names:
        kwargs['owner'] = owner
    elif 'host' in field_names:
        kwargs['host'] = owner
    return Listing.objects.create(**kwargs)


@pytest.mark.django_db
def test_booking_create_calculates_price_and_blocks_overlap():
    client = APIClient()
    owner = _create_user('owner_create@example.com')
    tenant = _create_user('tenant_create@example.com')
    listing = _create_listing(owner, price=Decimal('150.00'))

    start = timezone.localdate() + timedelta(days=5)
    end = start + timedelta(days=3)

    client.force_authenticate(user=tenant)
    url = reverse('bookings:booking_create')

    res = client.post(
        url,
        {
            'listing': listing.id,
            'start_date': start.isoformat(),
            'end_date': end.isoformat(),
            'guests_count': 2,
        },
        format='json',
    )
    assert res.status_code == 201
    assert res.data['nights_count'] == 3
    assert Decimal(str(res.data['total_price'])) == Decimal('450.00')
    assert res.data['status'] == BookingStatus.PENDING

    overlap = client.post(
        url,
        {
            'listing': listing.id,
            'start_date': (start + timedelta(days=1)).isoformat(),
            'end_date': (end + timedelta(days=1)).isoformat(),
            'guests_count': 1,
        },
        format='json',
    )
    assert overlap.status_code == 400
    assert Booking.objects.count() == 1


@pytest.mark.django_db
def test_booking_cannot_book_own_listing():
    client = APIClient()
    owner = _create_user('self_owner@example.com')
    listing = _create_listing(owner)

    start = timezone.localdate() + timedelta(days=5)
    end = start + timedelta(days=2)

    client.force_authenticate(user=owner)
    res = client.post(
        reverse('bookings:booking_create'),
        {
            'listing': listing.id,
            'start_date': start.isoformat(),
            'end_date': end.isoformat(),
            'guests_count': 1,
        },
        format='json',
    )
    assert res.status_code == 400


@pytest.mark.django_db
def test_booking_list_and_detail_access_control():
    client = APIClient()
    owner = _create_user('host_view@example.com')
    tenant = _create_user('tenant_view@example.com')
    outsider = _create_user('outsider_view@example.com')
    listing = _create_listing(owner)

    start = timezone.localdate() + timedelta(days=7)
    end = start + timedelta(days=2)
    booking = Booking.objects.create(
        listing=listing,
        tenant=tenant,
        start_date=start,
        end_date=end,
        guests_count=1,
        total_price=Decimal('200.00'),
        status=BookingStatus.PENDING,
    )

    client.force_authenticate(user=outsider)
    list_res = client.get(reverse('bookings:booking_list'))
    assert list_res.status_code == 200
    assert len(list_res.data) == 0

    detail_res = client.get(reverse('bookings:booking_detail', kwargs={'pk': booking.pk}))
    assert detail_res.status_code == 403


@pytest.mark.django_db
def test_booking_approval_permissions_and_transition():
    client = APIClient()
    owner = _create_user('owner_approve@example.com')
    tenant = _create_user('tenant_approve@example.com')
    listing = _create_listing(owner)

    start = timezone.localdate() + timedelta(days=5)
    end = start + timedelta(days=2)
    booking = Booking.objects.create(
        listing=listing,
        tenant=tenant,
        start_date=start,
        end_date=end,
        guests_count=1,
        total_price=Decimal('200.00'),
        status=BookingStatus.PENDING,
    )

    url = reverse('bookings:booking_status', kwargs={'pk': booking.pk})

    client.force_authenticate(user=tenant)
    tenant_res = client.patch(url, {'status': BookingStatus.APPROVED}, format='json')
    assert tenant_res.status_code == 403

    client.force_authenticate(user=owner)
    owner_res = client.patch(url, {'status': BookingStatus.APPROVED}, format='json')
    assert owner_res.status_code == 200
    assert owner_res.data['status'] == BookingStatus.APPROVED
    assert owner_res.data['status_display'] == 'APPROVED'


@pytest.mark.django_db
def test_booking_cancel_requires_reason_and_respects_deadline():
    client = APIClient()
    owner = _create_user('host_cancel@example.com')
    tenant = _create_user('tenant_cancel@example.com')
    listing = _create_listing(owner)

    start = timezone.localdate() + timedelta(days=10)
    end = start + timedelta(days=3)
    booking = Booking.objects.create(
        listing=listing,
        tenant=tenant,
        start_date=start,
        end_date=end,
        guests_count=1,
        total_price=Decimal('300.00'),
        status=BookingStatus.PENDING,
    )

    client.force_authenticate(user=tenant)
    url = reverse('bookings:booking_status', kwargs={'pk': booking.pk})

    no_reason = client.patch(url, {'status': BookingStatus.CANCELLED}, format='json')
    assert no_reason.status_code == 400

    ok_cancel = client.patch(
        url,
        {'status': BookingStatus.CANCELLED, 'cancellation_reason': 'Trip postponed'},
        format='json',
    )
    assert ok_cancel.status_code == 200
    assert ok_cancel.data['status'] == BookingStatus.CANCELLED
    assert ok_cancel.data['cancellation_reason'] == 'Trip postponed'
    assert ok_cancel.data['cancelled_at'] is not None
