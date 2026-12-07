from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.test import APIRequestFactory

from apps.bookings.choices import BookingStatus
from apps.bookings.constants.booking_constants import ALLOWED_STATUS_TRANSITIONS
from apps.bookings.models import Booking
from apps.bookings.serializers import (
    BookingCreateSerializer,
    BookingDetailSerializer,
    BookingListSerializer,
    BookingStatusSerializer,
)


def _request_with_user(user=None):
    factory = APIRequestFactory()
    request = factory.post('/api/bookings/')
    request.user = user if user is not None else AnonymousUser()
    return {'request': request}


@pytest.mark.django_db
def test_create_serializer_calculates_total_price_and_sets_tenant(
    tenant_user, listing_obj
):
    today = timezone.localdate()
    start = today + timedelta(days=10)
    end = start + timedelta(days=3)

    serializer = BookingCreateSerializer(
        data={
            'listing': listing_obj.pk,
            'start_date': start,
            'end_date': end,
            'guests_count': 2,
        },
        context=_request_with_user(tenant_user),
    )

    assert serializer.is_valid(), serializer.errors
    booking = serializer.save()

    expected_total = (Decimal(3) * listing_obj.price).quantize(Decimal('0.01'))
    assert booking.tenant == tenant_user
    assert booking.status == BookingStatus.PENDING
    assert booking.total_price == expected_total


@pytest.mark.django_db
def test_create_serializer_rejects_own_listing_and_past_or_invalid_dates(
    owner_user, tenant_user, listing_obj
):
    today = timezone.localdate()

    own_listing = BookingCreateSerializer(
        data={
            'listing': listing_obj.pk,
            'start_date': today + timedelta(days=5),
            'end_date': today + timedelta(days=7),
        },
        context=_request_with_user(owner_user),
    )
    assert not own_listing.is_valid()
    assert 'listing' in own_listing.errors

    past_start = BookingCreateSerializer(
        data={
            'listing': listing_obj.pk,
            'start_date': today - timedelta(days=1),
            'end_date': today + timedelta(days=2),
        },
        context=_request_with_user(tenant_user),
    )
    assert not past_start.is_valid()
    assert 'start_date' in past_start.errors

    invalid_range = BookingCreateSerializer(
        data={
            'listing': listing_obj.pk,
            'start_date': today + timedelta(days=6),
            'end_date': today + timedelta(days=6),
        },
        context=_request_with_user(tenant_user),
    )
    assert not invalid_range.is_valid()
    assert 'end_date' in invalid_range.errors


@pytest.mark.django_db
def test_create_serializer_blocks_overlapping_active_and_allows_cancelled_overlap(
    tenant_user, listing_obj
):
    today = timezone.localdate()
    s1 = today + timedelta(days=10)
    e1 = today + timedelta(days=15)

    existing = Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=s1,
        end_date=e1,
        total_price=Decimal('500.00'),
        status=BookingStatus.APPROVED,
    )

    overlap = BookingCreateSerializer(
        data={
            'listing': listing_obj.pk,
            'start_date': today + timedelta(days=12),
            'end_date': today + timedelta(days=17),
        },
        context=_request_with_user(tenant_user),
    )
    assert not overlap.is_valid()
    assert 'non_field_errors' in overlap.errors

    existing.status = BookingStatus.CANCELLED
    existing.cancellation_reason = 'Cancelled test booking'
    existing.save()

    after_cancel = BookingCreateSerializer(
        data={
            'listing': listing_obj.pk,
            'start_date': today + timedelta(days=12),
            'end_date': today + timedelta(days=17),
        },
        context=_request_with_user(tenant_user),
    )
    assert after_cancel.is_valid(), after_cancel.errors


@pytest.mark.django_db
def test_create_serializer_rejects_anonymous_user_on_save(tenant_user, listing_obj):
    today = timezone.localdate()
    serializer = BookingCreateSerializer(
        data={
            'listing': listing_obj.pk,
            'start_date': today + timedelta(days=8),
            'end_date': today + timedelta(days=10),
        },
        context=_request_with_user(AnonymousUser()),
    )

    assert serializer.is_valid(), serializer.errors
    with pytest.raises(DRFValidationError) as exc_info:
        serializer.save()

    assert 'tenant' in exc_info.value.detail


@pytest.mark.django_db
def test_status_serializer_cancellation_rules_and_transitions(tenant_user, listing_obj):
    today = timezone.localdate()

    # Переход PENDING -> APPROVED разрешён
    pending_booking = Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=today + timedelta(days=14),
        end_date=today + timedelta(days=16),
        total_price=Decimal('200.00'),
        status=BookingStatus.PENDING,
    )
    approve_serializer = BookingStatusSerializer(
        instance=pending_booking,
        data={'status': BookingStatus.APPROVED},
        partial=True,
    )
    assert approve_serializer.is_valid(), approve_serializer.errors
    approved_booking = approve_serializer.save()
    assert approved_booking.status == BookingStatus.APPROVED

    # Отмена слишком поздно (заезд через 1 день при лимите в 2 дня до заезда)
    soon_booking = Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=today + timedelta(days=1),
        end_date=today + timedelta(days=3),
        total_price=Decimal('200.00'),
        status=BookingStatus.APPROVED,
    )
    late_cancel = BookingStatusSerializer(
        instance=soon_booking,
        data={
            'status': BookingStatus.CANCELLED,
            'cancellation_reason': 'Too late',
        },
        partial=True,
    )
    assert not late_cancel.is_valid()
    assert 'status' in late_cancel.errors

    # Отмена без причины или с пустой причиной отклоняется
    missing_reason = BookingStatusSerializer(
        instance=approved_booking,
        data={'status': BookingStatus.CANCELLED, 'cancellation_reason': '   '},
        partial=True,
    )
    assert not missing_reason.is_valid()
    assert 'cancellation_reason' in missing_reason.errors

    # Успешная отмена заранее с причиной
    valid_cancel = BookingStatusSerializer(
        instance=approved_booking,
        data={
            'status': BookingStatus.CANCELLED,
            'cancellation_reason': '  Travel rescheduled  ',
        },
        partial=True,
    )
    assert valid_cancel.is_valid(), valid_cancel.errors
    cancelled = valid_cancel.save()
    assert cancelled.status == BookingStatus.CANCELLED
    assert cancelled.cancellation_reason == 'Travel rescheduled'
    assert cancelled.cancelled_at is not None

    # Из терминальных статусов (CANCELLED, REJECTED, COMPLETED) переходы запрещены
    for terminal_status in (
        BookingStatus.CANCELLED,
        BookingStatus.REJECTED,
        BookingStatus.COMPLETED,
    ):
        terminal_booking = Booking.objects.create(
            listing=listing_obj,
            tenant=tenant_user,
            start_date=today + timedelta(days=20),
            end_date=today + timedelta(days=22),
            total_price=Decimal('200.00'),
            status=terminal_status,
        )
        assert ALLOWED_STATUS_TRANSITIONS[terminal_status] == set()
        forbidden_target = next(
            s for s in BookingStatus.values if s != terminal_status
        )
        bad_transition = BookingStatusSerializer(
            instance=terminal_booking,
            data={'status': forbidden_target},
            partial=True,
        )
        assert not bad_transition.is_valid()
        assert 'status' in bad_transition.errors


@pytest.mark.django_db
def test_status_serializer_completed_only_after_end_date(tenant_user, listing_obj):
    today = timezone.localdate()

    # Выезд ещё не наступил
    active_stay = Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=today - timedelta(days=1),
        end_date=today + timedelta(days=2),
        total_price=Decimal('300.00'),
        status=BookingStatus.APPROVED,
    )
    premature_complete = BookingStatusSerializer(
        instance=active_stay,
        data={'status': BookingStatus.COMPLETED},
        partial=True,
    )
    assert not premature_complete.is_valid()
    assert 'status' in premature_complete.errors

    # Выезд уже прошёл
    finished_stay = Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=today - timedelta(days=5),
        end_date=today - timedelta(days=2),
        total_price=Decimal('300.00'),
        status=BookingStatus.APPROVED,
    )
    valid_complete = BookingStatusSerializer(
        instance=finished_stay,
        data={'status': BookingStatus.COMPLETED},
        partial=True,
    )
    assert valid_complete.is_valid(), valid_complete.errors
    completed = valid_complete.save()
    assert completed.status == BookingStatus.COMPLETED


@pytest.mark.django_db
def test_list_and_detail_serializers_nights_and_fields(tenant_user, listing_obj):
    today = timezone.localdate()
    start = today + timedelta(days=3)
    end = today + timedelta(days=7)

    booking = Booking.objects.create(
        listing=listing_obj,
        tenant=tenant_user,
        start_date=start,
        end_date=end,
        total_price=Decimal('400.00'),
    )

    list_data = BookingListSerializer(booking).data
    assert list_data['id'] == booking.pk
    assert list_data['nights_count'] == 4
    assert list_data['listing_title'] == listing_obj.title
    assert list_data['tenant_email'] == tenant_user.email
    assert 'status_display' in list_data

    detail_data = BookingDetailSerializer(booking).data
    assert detail_data['nights_count'] == 4
    assert detail_data['listing_address'] == listing_obj.address
    assert detail_data['tenant_username'] == tenant_user.username
