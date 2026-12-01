from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from apps.bookings.choices import BookingStatus
from apps.bookings.constants.booking_constants import ALLOWED_STATUS_TRANSITIONS
from apps.listings.models import Listing


class Booking(models.Model):
    listing = models.ForeignKey(
        Listing,
        on_delete=models.PROTECT,
        related_name='bookings',
        verbose_name='Listing',
    )
    tenant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='bookings',
        verbose_name='Tenant',
    )
    start_date = models.DateField(
        verbose_name='Check-in date',
    )
    end_date = models.DateField(
        verbose_name='Check-out date',
    )
    guests_count = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name='Number of guests',
    )
    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Total price',
    )
    status = models.CharField(
        max_length=20,
        choices=BookingStatus,
        default=BookingStatus.PENDING,
        verbose_name='Booking status',
    )
    cancellation_reason = models.TextField(
        blank=True,
        default='',
        verbose_name='Cancellation reason',
    )
    cancelled_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Cancelled at',
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Created at',
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Updated at',
    )

    class Meta:
        db_table = 'bookings'
        verbose_name = 'Booking'
        verbose_name_plural = 'Bookings'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['listing', 'status', 'start_date', 'end_date'],
                name='idx_booking_availability',
            ),
            models.Index(
                fields=['tenant', 'status'],
                name='idx_booking_tenant_status',
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gt=F('start_date')),
                name='chk_booking_end_after_start',
            ),
            models.CheckConstraint(
                condition=Q(status__in=BookingStatus.values),
                name='chk_booking_valid_status',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        errors = {}

        if self.start_date and self.end_date and self.end_date <= self.start_date:
            errors['end_date'] = 'Check-out date must be later than check-in date.'

        if not self.pk and self.start_date and self.start_date < timezone.localdate():
            errors['start_date'] = 'Check-in date cannot be in the past.'

        if self.pk:
            previous = (
                Booking.objects.filter(pk=self.pk)
                .values('status', 'cancelled_at')
                .first()
            )
            if previous and previous['status'] != self.status:
                allowed_targets = ALLOWED_STATUS_TRANSITIONS.get(previous['status'], set())
                if self.status not in allowed_targets:
                    errors['status'] = (
                        f"Cannot transition booking status from "
                        f"'{previous['status']}' to '{self.status}'."
                    )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.status == BookingStatus.CANCELLED and self.cancelled_at is None:
            self.cancelled_at = timezone.now()
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return (
            f'Booking #{self.pk}: {self.listing.title} '
            f'({self.start_date} to {self.end_date}) [{self.status}]'
        )