from decimal import Decimal

import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.test import APIRequestFactory

from apps.listings.choices import ListingType
from apps.listings.models import Listing
from apps.listings.serializers import (
    ListingCreateSerializer,
    ListingDetailSerializer,
    ListingListSerializer,
    ListingUpdateSerializer,
)


def _request_with_user(user=None):
    factory = APIRequestFactory()
    request = factory.post('/api/listings/')
    request.user = user if user is not None else AnonymousUser()
    return {'request': request}


def _valid_payload(address='Königsbrücker Str. 20', city='Dresden'):
    return {
        'title': 'Modern Flat',
        'description': 'Bright and quiet apartment',
        'city': city,
        'address': address,
        'price': '120.00',
        'rooms': 2,
        'listing_type': ListingType.APARTMENT,
        'is_active': True,
    }


@pytest.mark.django_db
def test_create_serializer_sets_owner_from_request(owner_user):
    serializer = ListingCreateSerializer(
        data=_valid_payload(address='Königsbrücker Str. 21'),
        context=_request_with_user(owner_user),
    )

    assert serializer.is_valid(), serializer.errors
    listing = serializer.save()

    assert listing.pk is not None
    assert listing.owner == owner_user
    assert listing.price == Decimal('120.00')


@pytest.mark.django_db
def test_create_serializer_rejects_anonymous_user():
    serializer = ListingCreateSerializer(
        data=_valid_payload(address='Königsbrücker Str. 22'),
        context=_request_with_user(AnonymousUser()),
    )

    assert serializer.is_valid(), serializer.errors
    with pytest.raises(DRFValidationError) as exc_info:
        serializer.save()

    assert 'owner' in exc_info.value.detail


@pytest.mark.django_db
def test_create_serializer_detects_active_and_soft_deleted_duplicates(
    owner_user, listing_obj
):
    dup_active = ListingCreateSerializer(
        data=_valid_payload(city=listing_obj.city, address=listing_obj.address),
        context=_request_with_user(owner_user),
    )
    assert not dup_active.is_valid()
    assert 'non_field_errors' in dup_active.errors

    soft_deleted = Listing.objects.create(
        owner=owner_user,
        title='Old Deleted Flat',
        description='Was deleted',
        city='Dresden',
        address='Bautzner Str. 10',
        price=Decimal('90.00'),
        rooms=2,
        listing_type=ListingType.APARTMENT,
    )
    soft_deleted.delete()

    dup_deleted = ListingCreateSerializer(
        data=_valid_payload(city='Dresden', address='bautzner str. 10'),
        context=_request_with_user(owner_user),
    )
    assert not dup_deleted.is_valid()
    assert 'address' in dup_deleted.errors


@pytest.mark.django_db
def test_update_serializer_allows_keeping_own_address_and_blocks_conflict(
    owner_user, listing_obj
):
    other = Listing.objects.create(
        owner=owner_user,
        title='Second Listing',
        description='Another flat',
        city='Dresden',
        address='Louisengasse 7',
        price=Decimal('95.00'),
        rooms=1,
        listing_type=ListingType.APARTMENT,
    )

    keep_own = ListingUpdateSerializer(
        instance=listing_obj,
        data={'title': 'Updated Title'},
        partial=True,
    )
    assert keep_own.is_valid(), keep_own.errors
    updated = keep_own.save()
    assert updated.title == 'Updated Title'

    conflict = ListingUpdateSerializer(
        instance=other,
        data={'city': listing_obj.city, 'address': listing_obj.address},
        partial=True,
    )
    assert not conflict.is_valid()
    assert 'non_field_errors' in conflict.errors


@pytest.mark.django_db
def test_list_and_detail_serializers_fields(listing_obj):
    list_data = ListingListSerializer(listing_obj).data
    assert list_data['id'] == listing_obj.pk
    assert list_data['owner'] == listing_obj.owner.pk
    assert list_data['owner_email'] == listing_obj.owner.email
    assert 'listing_type_display' in list_data

    detail_data = ListingDetailSerializer(listing_obj).data
    assert detail_data['address'] == listing_obj.address
    assert detail_data['owner_username'] == listing_obj.owner.username
    assert detail_data['average_rating'] is None
    assert detail_data['review_count'] == 0
