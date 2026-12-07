from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.utils import timezone

from apps.listings.choices import ListingType
from apps.listings.constants import MAX_ROOMS, MIN_ROOMS
from apps.listings.models import Listing


@pytest.mark.django_db
def test_create_listing_defaults_and_str(owner_user):
    listing = Listing.objects.create(
        owner=owner_user,
        title='Altstadt Studio',
        description='Cozy place near city center',
        city='Dresden',
        address='Schlossstrasse 5',
        price=Decimal('85.00'),
        rooms=1,
        listing_type=ListingType.APARTMENT,
    )

    assert listing.pk is not None
    assert listing.is_active is True
    assert listing.is_deleted is False
    assert listing.deleted_at is None
    assert listing.created_at is not None
    assert listing.updated_at is not None
    assert str(listing) == 'Altstadt Studio (Dresden)'


@pytest.mark.django_db
def test_soft_delete_and_managers(listing_obj):
    listing_obj.delete()
    listing_obj.refresh_from_db()

    assert listing_obj.is_deleted is True
    assert listing_obj.is_active is False
    assert listing_obj.deleted_at is not None
    assert not Listing.objects.filter(pk=listing_obj.pk).exists()
    assert Listing.all_objects.filter(pk=listing_obj.pk).exists()


@pytest.mark.django_db
def test_ordering_newest_created_first(owner_user):
    first = Listing.objects.create(
        owner=owner_user,
        title='First Flat',
        description='Desc 1',
        city='Dresden',
        address='Street 1',
        price=Decimal('90.00'),
        rooms=2,
        listing_type=ListingType.APARTMENT,
    )
    second = Listing.objects.create(
        owner=owner_user,
        title='Second Flat',
        description='Desc 2',
        city='Dresden',
        address='Street 2',
        price=Decimal('110.00'),
        rooms=3,
        listing_type=ListingType.APARTMENT,
    )

    Listing.objects.filter(pk=first.pk).update(
        created_at=timezone.now() - timedelta(hours=3)
    )
    Listing.objects.filter(pk=second.pk).update(
        created_at=timezone.now() - timedelta(minutes=10)
    )

    ordered_ids = list(Listing.objects.values_list('id', flat=True))
    assert ordered_ids.index(second.pk) < ordered_ids.index(first.pk)


@pytest.mark.django_db
def test_unique_city_and_address_constraint(owner_user, listing_obj):
    with pytest.raises(IntegrityError):
        Listing.objects.create(
            owner=owner_user,
            title='Duplicate Address Listing',
            description='Same city and address',
            city=listing_obj.city,
            address=listing_obj.address,
            price=Decimal('120.00'),
            rooms=2,
            listing_type=ListingType.APARTMENT,
        )


@pytest.mark.django_db
def test_price_positive_constraint(owner_user):
    with pytest.raises(IntegrityError):
        Listing.objects.create(
            owner=owner_user,
            title='Free Listing',
            description='Invalid price',
            city='Leipzig',
            address='Markt 1',
            price=Decimal('0.00'),
            rooms=1,
            listing_type=ListingType.APARTMENT,
        )


@pytest.mark.django_db
def test_rooms_min_max_validators(owner_user):
    too_few = Listing(
        owner=owner_user,
        title='Zero Rooms',
        description='Invalid rooms',
        city='Leipzig',
        address='Markt 2',
        price=Decimal('70.00'),
        rooms=MIN_ROOMS - 1,
        listing_type=ListingType.APARTMENT,
    )
    too_many = Listing(
        owner=owner_user,
        title='Too Many Rooms',
        description='Invalid rooms',
        city='Leipzig',
        address='Markt 3',
        price=Decimal('70.00'),
        rooms=MAX_ROOMS + 1,
        listing_type=ListingType.APARTMENT,
    )

    with pytest.raises(ValidationError):
        too_few.full_clean()

    with pytest.raises(ValidationError):
        too_many.full_clean()


@pytest.mark.django_db
def test_deleting_owner_with_listing_raises_protected_error(owner_user, listing_obj):
    with pytest.raises(ProtectedError):
        owner_user.delete()
