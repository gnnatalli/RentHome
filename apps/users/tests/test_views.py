import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

User = get_user_model()


def _create_user(
    email: str,
    username: str | None = None,
    password: str = 'StrongPass123!',
    is_staff: bool = False,
):
    uname = username or email.split('@')[0]
    return User.objects.create_user(
        email=email,
        username=uname,
        password=password,
        is_staff=is_staff,
    )


@pytest.mark.django_db
def test_user_registration_and_duplicate_email():
    client = APIClient()
    url = reverse('users:user_register')

    payload = {
        'email': 'NewUser@Example.COM',
        'username': 'newuser',
        'first_name': 'Anna',
        'last_name': 'Schmidt',
        'password': 'StrongPass123!',
        'password_confirm': 'StrongPass123!',
    }

    res = client.post(url, payload, format='json')
    assert res.status_code == 201
    assert res.data['email'] == 'newuser@example.com'
    assert res.data['full_name'] == 'Anna Schmidt'
    assert User.objects.filter(email='newuser@example.com').exists()

    dup_res = client.post(url, payload, format='json')
    assert dup_res.status_code == 400


@pytest.mark.django_db
def test_user_profile_get_and_patch():
    client = APIClient()
    user = _create_user('profile@example.com', username='profileuser')
    url = reverse('users:user_me')

    unauth_res = client.get(url)
    assert unauth_res.status_code in (401, 403)

    client.force_authenticate(user=user)
    get_res = client.get(url)
    assert get_res.status_code == 200
    assert get_res.data['email'] == 'profile@example.com'

    patch_res = client.patch(
        url,
        {'first_name': 'Max', 'last_name': 'Weber'},
        format='json',
    )
    assert patch_res.status_code == 200
    assert patch_res.data['full_name'] == 'Max Weber'


@pytest.mark.django_db
def test_change_password_validation_and_success():
    client = APIClient()
    user = _create_user('passuser@example.com', password='OldPassword123!')
    client.force_authenticate(user=user)
    url = reverse('users:user_change_password')

    wrong_old = client.patch(
        url,
        {
            'old_password': 'WrongPassword!',
            'new_password': 'NewPassword123!',
            'new_password_confirm': 'NewPassword123!',
        },
        format='json',
    )
    assert wrong_old.status_code == 400

    mismatch = client.patch(
        url,
        {
            'old_password': 'OldPassword123!',
            'new_password': 'NewPassword123!',
            'new_password_confirm': 'DifferentPass123!',
        },
        format='json',
    )
    assert mismatch.status_code == 400

    ok_res = client.patch(
        url,
        {
            'old_password': 'OldPassword123!',
            'new_password': 'NewPassword123!',
            'new_password_confirm': 'NewPassword123!',
        },
        format='json',
    )
    assert ok_res.status_code == 200

    user.refresh_from_db()
    assert user.check_password('NewPassword123!') is True


@pytest.mark.django_db
def test_user_list_and_detail():
    client = APIClient()
    u1 = _create_user('alice@example.com', username='alice')
    u2 = _create_user('bob@example.com', username='bob')
    client.force_authenticate(user=u1)

    list_res = client.get(reverse('users:user_list'), {'search': 'bob'})
    assert list_res.status_code == 200
    assert len(list_res.data) == 1
    assert list_res.data[0]['email'] == 'bob@example.com'

    detail_res = client.get(reverse('users:user_detail', kwargs={'pk': u2.pk}))
    assert detail_res.status_code == 200
    assert detail_res.data['id'] == u2.id
