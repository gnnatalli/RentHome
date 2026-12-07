import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.test import APIRequestFactory

from apps.analytics.models import SearchHistory
from apps.analytics.serializers import (
    SearchHistoryCreateSerializer,
    SearchHistoryListSerializer,
)


def _make_context(user=None):
    factory = APIRequestFactory()
    request = factory.post('/api/analytics/searches/')
    request.user = user if user is not None else AnonymousUser()
    return {'request': request}


@pytest.mark.django_db
def test_create_search_history_for_authenticated_user(tenant_user):
    serializer = SearchHistoryCreateSerializer(
        data={'query': '  Dresden flat  '},
        context=_make_context(tenant_user),
    )

    assert serializer.is_valid(), serializer.errors
    entry = serializer.save()

    assert entry.query == 'Dresden flat'
    assert entry.user == tenant_user
    assert entry.created_at is not None


@pytest.mark.django_db
def test_create_search_history_for_anonymous_user():
    serializer = SearchHistoryCreateSerializer(
        data={'query': 'Berlin studio'},
        context=_make_context(AnonymousUser()),
    )

    assert serializer.is_valid(), serializer.errors
    entry = serializer.save()

    assert entry.query == 'Berlin studio'
    assert entry.user is None


@pytest.mark.django_db
@pytest.mark.parametrize('bad_query', ['', '   ', '\t\n'])
def test_create_search_history_rejects_blank_query(tenant_user, bad_query):
    serializer = SearchHistoryCreateSerializer(
        data={'query': bad_query},
        context=_make_context(tenant_user),
    )

    assert not serializer.is_valid()
    assert 'query' in serializer.errors


@pytest.mark.django_db
def test_list_serializer_output_with_and_without_user(tenant_user):
    with_user = SearchHistory.objects.create(user=tenant_user, query='Leipzig')
    without_user = SearchHistory.objects.create(user=None, query='Munich')

    data_user = SearchHistoryListSerializer(with_user).data
    assert data_user['user'] == tenant_user.pk
    assert data_user['user_email'] == tenant_user.email
    assert data_user['query'] == 'Leipzig'
    assert 'created_at' in data_user

    data_anon = SearchHistoryListSerializer(without_user).data
    assert data_anon['user'] is None
    assert data_anon['user_email'] is None
    assert data_anon['query'] == 'Munich'
