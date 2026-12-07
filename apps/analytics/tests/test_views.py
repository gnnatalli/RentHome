import pytest

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APIClient

from uuid import uuid4

from apps.analytics.models import ListingViewHistory, SearchHistory
from apps.listings.models import Listing

User = get_user_model()


def _create_user(email: str, password: str = 'secret123', is_staff: bool = False):
    """Create a test user compatible with custom or standard User models."""
    if hasattr(User.objects, 'create_user'):
        try:
            return User.objects.create_user(
                email=email,
                password=password,
                is_staff=is_staff,
            )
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
    title: str = 'Test Apartment',
    city: str = 'Berlin',
    address: str | None = None,
    price: Decimal = Decimal('100.00'),
    is_deleted: bool = False,
):
    """Create a Listing adjusting to model fields and unique constraints."""
    field_names = {f.name for f in Listing._meta.get_fields()}
    kwargs = {'title': title, 'city': city}

    if 'address' in field_names:
        kwargs['address'] = address or f'Test Street {uuid4().hex[:8]}'
    if 'price' in field_names:
        kwargs['price'] = price
    if 'rooms' in field_names:
        kwargs['rooms'] = 1
    if 'listing_type' in field_names:
        field = Listing._meta.get_field('listing_type')
        if getattr(field, 'choices', None):
            kwargs['listing_type'] = field.choices[0][0]
        else:
            kwargs['listing_type'] = 'apartment'
    if 'is_deleted' in field_names:
        kwargs['is_deleted'] = is_deleted

    if 'owner' in field_names:
        kwargs['owner'] = owner
    elif 'host' in field_names:
        kwargs['host'] = owner
    elif 'user' in field_names:
        kwargs['user'] = owner

    return Listing.objects.create(**kwargs)


@pytest.mark.django_db
def test_search_history_create_anonymous_and_authenticated():
    client = APIClient()
    url = reverse('analytics:search_create')

    res_anon = client.post(url, {'query': '  Dresden apartment  '}, format='json')
    assert res_anon.status_code == 201
    assert res_anon.data['query'] == 'Dresden apartment'
    assert res_anon.data['user'] is None
    assert res_anon.data['user_email'] is None
    assert SearchHistory.objects.count() == 1

    user = _create_user('tenant@example.com')
    client.force_authenticate(user=user)
    res_auth = client.post(url, {'query': 'Munich loft'}, format='json')
    assert res_auth.status_code == 201
    assert res_auth.data['user'] == user.id
    assert res_auth.data['user_email'] == 'tenant@example.com'


@pytest.mark.django_db
def test_search_history_create_rejects_blank_query():
    client = APIClient()
    url = reverse('analytics:search_create')

    res = client.post(url, {'query': '   '}, format='json')
    assert res.status_code == 400
    assert SearchHistory.objects.count() == 0


@pytest.mark.django_db
def test_search_history_list_permissions_and_filters():
    client = APIClient()
    url = reverse('analytics:search_list')

    user_a = _create_user('a@example.com')
    user_b = _create_user('b@example.com')
    SearchHistory.objects.create(user=user_a, query='Berlin flat')
    SearchHistory.objects.create(user=user_b, query='Berlin studio')
    SearchHistory.objects.create(user=user_b, query='Leipzig house')

    assert client.get(url).status_code in (401, 403)

    client.force_authenticate(user=user_a)
    assert client.get(url).status_code == 403

    admin = _create_user('admin@example.com', is_staff=True)
    client.force_authenticate(user=admin)

    res_all = client.get(url)
    assert res_all.status_code == 200
    assert len(res_all.data) == 3

    res_filtered = client.get(url, {'user_id': user_b.id, 'query': 'studio'})
    assert res_filtered.status_code == 200
    assert len(res_filtered.data) == 1
    assert res_filtered.data[0]['query'] == 'Berlin studio'


@pytest.mark.django_db
def test_listing_view_history_create_and_deleted_listing():
    client = APIClient()
    url = reverse('analytics:listing_view_create')

    host = _create_user('host@example.com')
    active_listing = _create_listing(host, title='Cozy Flat', city='Dresden', is_deleted=False)
    deleted_listing = _create_listing(host, title='Old Flat', city='Dresden', is_deleted=True)

    viewer = _create_user('viewer@example.com')
    client.force_authenticate(user=viewer)

    res_ok = client.post(url, {'listing': active_listing.id}, format='json')
    assert res_ok.status_code == 201
    assert res_ok.data['listing'] == active_listing.id
    assert res_ok.data['listing_title'] == 'Cozy Flat'
    assert res_ok.data['listing_city'] == 'Dresden'
    assert res_ok.data['user'] == viewer.id
    assert ListingViewHistory.objects.count() == 1

    res_deleted = client.post(url, {'listing': deleted_listing.id}, format='json')
    assert res_deleted.status_code == 400
    assert ListingViewHistory.objects.count() == 1


@pytest.mark.django_db
def test_listing_view_history_list_permissions_and_filters():
    client = APIClient()
    url = reverse('analytics:listing_view_list')

    host = _create_user('host2@example.com')
    viewer = _create_user('viewer2@example.com')
    listing_1 = _create_listing(host, title='Flat 1', city='Berlin')
    listing_2 = _create_listing(host, title='Flat 2', city='Hamburg')

    ListingViewHistory.objects.create(listing=listing_1, user=viewer)
    ListingViewHistory.objects.create(listing=listing_2, user=None)

    assert client.get(url).status_code in (401, 403)

    client.force_authenticate(user=viewer)
    assert client.get(url).status_code == 403

    admin = _create_user('admin2@example.com', is_staff=True)
    client.force_authenticate(user=admin)

    res = client.get(url, {'listing_id': listing_1.id, 'user_id': viewer.id})
    assert res.status_code == 200
    assert len(res.data) == 1
    assert res.data[0]['listing'] == listing_1.id
