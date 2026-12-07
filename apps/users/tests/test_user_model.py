import pytest
from django.db import IntegrityError, transaction

from apps.users.models import User


@pytest.mark.django_db
def test_create_user_normalizes_email_and_str():
    user = User.objects.create_user(
        username='tenant_one',
        email='  Tenant.One@Example.COM  ',
        password='StrongPassword123!',
    )

    assert user.pk is not None
    assert user.email == 'tenant.one@example.com'
    assert str(user) == 'tenant.one@example.com'
    assert User.USERNAME_FIELD == 'email'
    assert user.check_password('StrongPassword123!')


@pytest.mark.django_db
def test_save_normalizes_email_on_update(tenant_user):
    tenant_user.email = '  UPDATED.TENANT@EXAMPLE.ORG '
    tenant_user.save()
    tenant_user.refresh_from_db()

    assert tenant_user.email == 'updated.tenant@example.org'


@pytest.mark.django_db
def test_unique_email_case_insensitive_constraint():
    User.objects.create_user(
        username='first_user',
        email='unique@example.com',
        password='StrongPassword123!',
    )

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            User.objects.create_user(
                username='second_user',
                email='UNIQUE@EXAMPLE.COM',
                password='StrongPassword123!',
            )


@pytest.mark.django_db
def test_ordering_by_email():
    u_z = User.objects.create_user(
        username='z_user',
        email='z_sort_test@example.com',
        password='StrongPassword123!',
    )
    u_a = User.objects.create_user(
        username='a_user',
        email='a_sort_test@example.com',
        password='StrongPassword123!',
    )

    ordered_ids = list(User.objects.values_list('id', flat=True))
    assert ordered_ids.index(u_a.pk) < ordered_ids.index(u_z.pk)
