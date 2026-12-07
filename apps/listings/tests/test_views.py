from decimal import Decimal
from uuid import uuid4

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from apps.listings.choices import ListingType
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
    title: str = 'Test Flat',
    description: str = 'Nice place',
    city: str = 'Dresden',
    address: str | None = None,
    price: Decimal = Decimal('90.00'),
    rooms: int = 2,
    listing_type: str = ListingType.APARTMENT,
    is_active: bool = True,
):
    return Listing.objects.create(
        owner=owner,
        title=title,
        description=description,
        city=city,
        address=address or f'Street {uuid4().hex[:8]}',
        price=price,
        rooms=rooms,
        listing_type=listing_type,
        is_active=is_active,
    )


@pytest.mark.django_db
def test_listing_list_filters_active_and_search():
    client = APIClient()
    owner = _create_user('host_list@example.com')

    _create_listing(owner, title='Altstadt Loft', city='Dresden', price=Decimal('120.00'), is_active=True)
    _create_listing(owner, title='Hidden Flat', city='Dresden', price=Decimal('80.00'), is_active=False)
    _create_listing(owner, title='Berlin Studio', city='Berlin', price=Decimal('150.00'), is_active=True)

    url = reverse('listings:listing_list')
    res = client.get(url, {'city': 'Dresden'})
    assert res.status_code == 200
    assert len(res.data) == 1
    assert res.data[0]['title'] == 'Altstadt Loft'

    search_res = client.get(url, {'search': 'Studio'})
    assert search_res.status_code == 200
    assert len(search_res.data) == 1
    assert search_res.data[0]['city'] == 'Berlin'


@pytest.mark.django_db
def test_listing_create_and_duplicate_address_rejected():
    client = APIClient()
    owner = _create_user('host_create@example.com')
    client.force_authenticate(user=owner)

    url = reverse('listings:listing_create')
    payload = {
        'title': 'Central Apartment',
        'description': 'Bright apartment near center',
        'city': 'Dresden',
        'address': 'Prager Strasse 10',
        'price': '110.00',
        'rooms': 2,
        'listing_type': ListingType.APARTMENT,
        'is_active': True,
    }

    res = client.post(url, payload, format='json')
    assert res.status_code == 201
    assert res.data['owner'] == owner.id
    assert res.data['listing_type_display'] == 'Apartment'

    dup_res = client.post(url, payload, format='json')
    assert dup_res.status_code == 400
    assert Listing.objects.count() == 1


@pytest.mark.django_db
def test_listing_update_permissions_and_detail():
    client = APIClient()
    owner = _create_user('host_upd@example.com')
    other = _create_user('other_upd@example.com')
    listing = _create_listing(owner, title='Old Title', price=Decimal('100.00'))

    detail_res = client.get(reverse('listings:listing_detail', kwargs={'pk': listing.pk}))
    assert detail_res.status_code == 200
    assert detail_res.data['title'] == 'Old Title'

    update_url = reverse('listings:listing_update', kwargs={'pk': listing.pk})

    client.force_authenticate(user=other)
    forbidden_res = client.patch(update_url, {'title': 'Hacked'}, format='json')
    assert forbidden_res.status_code == 403

    client.force_authenticate(user=owner)
    ok_res = client.patch(update_url, {'title': 'New Title', 'price': '130.00'}, format='json')
    assert ok_res.status_code == 200
    assert ok_res.data['title'] == 'New Title'
    assert Decimal(str(ok_res.data['price'])) == Decimal('130.00')


@pytest.mark.django_db
def test_listing_soft_delete_and_prevents_recreate_by_default():
    client = APIClient()
    owner = _create_user('host_del@example.com')
    listing = _create_listing(owner, city='Dresden', address='Hauptstrasse 5')

    client.force_authenticate(user=owner)
    del_url = reverse('listings:listing_delete', kwargs={'pk': listing.pk})
    del_res = client.delete(del_url)
    assert del_res.status_code == 204

    listing.refresh_from_db()
    assert listing.is_deleted is True
    assert listing.is_active is False
    assert listing.deleted_at is not None
    assert Listing.objects.filter(pk=listing.pk).count() == 0
    assert Listing.all_objects.filter(pk=listing.pk).count() == 1

    recreate_res = client.post(
        reverse('listings:listing_create'),
        {
            'title': 'Reused Address',
            'description': 'Trying to recreate soft-deleted listing',
            'city': 'Dresden',
            'address': 'Hauptstrasse 5',
            'price': '95.00',
            'rooms': 1,
            'listing_type': ListingType.ROOM,
            'is_active': True,
        },
        format='json',
    )
    assert recreate_res.status_code == 400
