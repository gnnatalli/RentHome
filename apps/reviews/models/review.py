from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.bookings.choices import BookingStatus
from apps.bookings.models import Booking
from apps.listings.models import Listing
from apps.reviews.choices import Rating
from apps.reviews.constants import REVIEW_WINDOW_DAYS

class Review(models.Model):

    listing = models.ForeignKey(
        Listing,
        on_delete=models.PROTECT,
        related_name='reviews',
        verbose_name='Listing'
    )

    booking = models.OneToOneField(
        Booking,
        on_delete=models.PROTECT,
        related_name='review',
        verbose_name='Booking'
    )

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='reviews',
        verbose_name='Author'
    )

    rating = models.PositiveSmallIntegerField(
        choices=Rating.choices,
        validators=[MinValueValidator(Rating.ONE), MaxValueValidator(Rating.FIVE)],
        verbose_name='Rating'
    )

    comment = models.TextField(
        verbose_name='Comment'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Created at'
    )

    class Meta:
        db_table = 'reviews'
        verbose_name = 'Review'
        verbose_name_plural = 'Reviews'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['listing', '-created_at'],
                name='idx_review_listing_created',
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__gte=Rating.ONE) & Q(rating__lte=Rating.FIVE),
                name='chk_review_rating_range',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        errors = {}

        if self.booking_id:
            if self.booking.status != BookingStatus.COMPLETED:
                errors ['booking'] = (
                    'A review can only be left for a completed booking.'
                )
            else:
                reference_date = self.booking.end_date
                deadline_date = reference_date + timedelta(days=REVIEW_WINDOW_DAYS)
                if timezone.localdate() > deadline_date:
                    errors ['booking'] = (
                        f'Review window ({REVIEW_WINDOW_DAYS} days after check-out) has expired.'
                    )

        if self.author_id and self.booking_id:
            if self.booking.tenant_id != self.author_id:
                errors ['booking'] = (
                    'Only the tenant who made the booking can leave a review.'
                )

        if self.listing_id and self.booking_id:
            if self.booking.listing_id !=self.listing_id:
                errors ['booking'] = (
                    'Review listing must match the booked listing.'
                )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f'{self.listing.title} - {self.rating}/5'