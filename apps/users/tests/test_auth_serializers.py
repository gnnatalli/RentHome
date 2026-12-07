import pytest
from rest_framework.test import APIRequestFactory

from apps.users.serializers import ChangePasswordSerializer

CURRENT_PASSWORD = '123_Q nj chfpe bcghfdbnm&'


def _request_with_user(user):
    factory = APIRequestFactory()
    request = factory.post('/api/auth/change-password/')
    request.user = user
    return {'request': request}


def _prepare_user(user, password: str = CURRENT_PASSWORD):
    user.set_password(password)
    user.save(update_fields=['password'])
    return user


@pytest.mark.django_db
def test_change_password_serializer_valid_data(tenant_user):
    _prepare_user(tenant_user)

    serializer = ChangePasswordSerializer(
        data={
            'old_password': CURRENT_PASSWORD,
            'new_password': 'NewStrongPassword456!',
            'new_password_confirm': 'NewStrongPassword456!',
        },
        context=_request_with_user(tenant_user),
    )

    assert serializer.is_valid(), serializer.errors


@pytest.mark.django_db
def test_change_password_serializer_rejects_wrong_old_password(tenant_user):
    _prepare_user(tenant_user)

    serializer = ChangePasswordSerializer(
        data={
            'old_password': 'WrongOldPassword!',
            'new_password': 'NewStrongPassword456!',
            'new_password_confirm': 'NewStrongPassword456!',
        },
        context=_request_with_user(tenant_user),
    )

    assert not serializer.is_valid()
    assert 'old_password' in serializer.errors


@pytest.mark.django_db
def test_change_password_serializer_rejects_mismatched_new_passwords(tenant_user):
    _prepare_user(tenant_user)

    serializer = ChangePasswordSerializer(
        data={
            'old_password': CURRENT_PASSWORD,
            'new_password': 'NewStrongPassword456!',
            'new_password_confirm': 'DifferentPassword789!',
        },
        context=_request_with_user(tenant_user),
    )

    assert not serializer.is_valid()
    assert 'new_password_confirm' in serializer.errors


@pytest.mark.django_db
def test_change_password_serializer_rejects_short_password(tenant_user):
    _prepare_user(tenant_user)

    serializer = ChangePasswordSerializer(
        data={
            'old_password': CURRENT_PASSWORD,
            'new_password': 'short',
            'new_password_confirm': 'short',
        },
        context=_request_with_user(tenant_user),
    )

    assert not serializer.is_valid()
    assert 'new_password' in serializer.errors
