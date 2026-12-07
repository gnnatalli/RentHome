import pytest

from apps.users.models import User
from apps.users.serializers import (
    UserDetailSerializer,
    UserRegistrationSerializer,
    UserShortSerializer,
)


@pytest.mark.django_db
def test_registration_serializer_creates_user_with_normalized_fields():
    serializer = UserRegistrationSerializer(
        data={
            'email': '  New.Member@Example.COM  ',
            'username': '  new_member  ',
            'first_name': 'Anna',
            'last_name': 'Schmidt',
            'password': 'StrongPassword123!',
            'password_confirm': 'StrongPassword123!',
        }
    )

    assert serializer.is_valid(), serializer.errors
    user = serializer.save()

    assert isinstance(user, User)
    assert user.pk is not None
    assert user.email == 'new.member@example.com'
    assert user.username == 'new_member'
    assert user.first_name == 'Anna'
    assert user.last_name == 'Schmidt'
    assert user.check_password('StrongPassword123!')


@pytest.mark.django_db
def test_registration_serializer_rejects_duplicate_email_case_insensitive(tenant_user):
    serializer = UserRegistrationSerializer(
        data={
            'email': tenant_user.email.upper(),
            'username': 'another_username',
            'password': 'StrongPassword123!',
            'password_confirm': 'StrongPassword123!',
        }
    )

    assert not serializer.is_valid()
    assert 'email' in serializer.errors


@pytest.mark.django_db
def test_registration_serializer_validates_username_password_match_and_strength():
    short_username = UserRegistrationSerializer(
        data={
            'email': 'u1@example.com',
            'username': '  a  ',
            'password': 'StrongPassword123!',
            'password_confirm': 'StrongPassword123!',
        }
    )
    assert not short_username.is_valid()
    assert 'username' in short_username.errors

    mismatched_passwords = UserRegistrationSerializer(
        data={
            'email': 'u2@example.com',
            'username': 'valid_user',
            'password': 'StrongPassword123!',
            'password_confirm': 'DifferentPassword123!',
        }
    )
    assert not mismatched_passwords.is_valid()
    assert 'password_confirm' in mismatched_passwords.errors

    weak_or_similar_password = UserRegistrationSerializer(
        data={
            'email': 'alex@example.com',
            'username': 'alex_user',
            'password': 'alex_user_123',
            'password_confirm': 'alex_user_123',
        }
    )
    assert not weak_or_similar_password.is_valid()
    assert 'password' in weak_or_similar_password.errors


@pytest.mark.django_db
def test_detail_serializer_full_name_read_only_and_username_validation(tenant_user):
    tenant_user.first_name = 'Elena'
    tenant_user.last_name = 'Weber'
    tenant_user.save()

    data = UserDetailSerializer(tenant_user).data
    assert data['full_name'] == 'Elena Weber'
    assert data['email'] == tenant_user.email

    tenant_user.first_name = ''
    tenant_user.last_name = ''
    tenant_user.save()
    fallback_data = UserDetailSerializer(tenant_user).data
    assert fallback_data['full_name'] == tenant_user.username

    blank_username = UserDetailSerializer(
        instance=tenant_user,
        data={'username': '   '},
        partial=True,
    )
    assert not blank_username.is_valid()
    assert 'username' in blank_username.errors

    update_serializer = UserDetailSerializer(
        instance=tenant_user,
        data={
            'username': '  updated_name  ',
            'email': 'hacked@example.com',
            'is_active': False,
        },
        partial=True,
    )
    assert update_serializer.is_valid(), update_serializer.errors
    updated = update_serializer.save()

    assert updated.username == 'updated_name'
    assert updated.email == tenant_user.email
    assert updated.is_active is True


@pytest.mark.django_db
def test_short_serializer_fields(tenant_user):
    data = UserShortSerializer(tenant_user).data

    assert data == {
        'id': tenant_user.pk,
        'email': tenant_user.email,
        'username': tenant_user.username,
    }
