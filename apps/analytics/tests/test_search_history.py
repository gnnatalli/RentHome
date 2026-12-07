from datetime import timedelta

import pytest
from django.utils import timezone

from apps.analytics.models import SearchHistory


@pytest.mark.django_db
def test_create_search_history_with_user(tenant_user):
    entry = SearchHistory.objects.create(
        user=tenant_user,
        query='Dresden apartment',
    )

    assert entry.pk is not None
    assert entry.user == tenant_user
    assert entry.query == 'Dresden apartment'
    assert entry.created_at is not None
    assert str(entry) == f'{tenant_user.email} - Dresden apartment'


@pytest.mark.django_db
def test_create_search_history_anonymous_user():
    entry = SearchHistory.objects.create(
        user=None,
        query='Munich studio',
    )

    assert entry.pk is not None
    assert entry.user is None
    assert str(entry) == 'Anonymous - Munich studio'


@pytest.mark.django_db
def test_ordering_newest_created_first(tenant_user):
    older = SearchHistory.objects.create(user=tenant_user, query='first query')
    newer = SearchHistory.objects.create(user=tenant_user, query='second query')

    older_time = timezone.now() - timedelta(hours=1)
    newer_time = timezone.now() - timedelta(minutes=2)
    SearchHistory.objects.filter(pk=older.pk).update(created_at=older_time)
    SearchHistory.objects.filter(pk=newer.pk).update(created_at=newer_time)

    ordered_ids = list(
        SearchHistory.objects.filter(user=tenant_user).values_list('id', flat=True)
    )
    assert ordered_ids == [newer.pk, older.pk]


@pytest.mark.django_db
def test_deleting_user_sets_search_history_user_to_null(tenant_user):
    entry = SearchHistory.objects.create(
        user=tenant_user,
        query='Hamburg loft',
    )

    tenant_user.delete()
    entry.refresh_from_db()

    assert entry.user is None
