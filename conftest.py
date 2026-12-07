from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone


@pytest.fixture
def api_client():
    from rest_framework.test import APIClient
    return APIClient()


@pytest.fixture
def rf():
    from rest_framework.test import APIRequestFactory
    return APIRequestFactory()


@pytest.fixture
def owner_user(db):
    user_model = get_user_model()
    return user_model.objects.create_user(
        username='owner_test',
        email='owner@example.com',
        password='StrongPassword123!',
    )


@pytest.fixture
def tenant_user(db):
    user_model = get_user_model()
    return user_model.objects.create_user(
        username='tenant_test',
        email='tenant@example.com',
        password='StrongPassword123!',
    )


@pytest.fixture
def auth_tenant_client(tenant_user):
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=tenant_user)
    return client


@pytest.fixture
def listing_obj(db, owner_user):
    from apps.listings.choices import ListingType
    from apps.listings.models import Listing

    return Listing.objects.create(
        owner=owner_user,
        title='Cozy Apartment',
        description='Bright apartment for tests',
        city='Dresden',
        address='Prager Straße 10',
        price=Decimal('100.00'),
        rooms=2,
        listing_type=ListingType.APARTMENT,
    )


@pytest.fixture
def confirmed_booking(db, listing_obj, tenant_user):
    from apps.bookings.choices import BookingStatus
    from apps.bookings.models import Booking

    start_date = timezone.localdate() + timedelta(days=5)
    end_date = start_date + timedelta(days=3)
    return Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=start_date,
        end_date=end_date,
        guests_count=2,
        total_price=Decimal('300.00'),
        status=BookingStatus.CONFIRMED,
    )
