from django.conf import settings
from django.db import models

from apps.listings.models import Listing


class ListingViewHistory(models.Model):
    listing = models.ForeignKey(
        Listing,
        on_delete=models.PROTECT,
        related_name='views',
        verbose_name='Listing',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='listing_view_histories',
        verbose_name='User',
    )
    viewed_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Viewed at',
    )

    class Meta:
        db_table = 'listing_view_histories'
        verbose_name = 'Listing view history'
        verbose_name_plural = 'Listing view histories'
        ordering = ['-viewed_at']
        indexes = [
            models.Index(
                fields=['listing', 'viewed_at'],
                name='idx_listing_view_date',
            ),
            models.Index(
                fields=['user', 'viewed_at'],
                name='idx_listing_view_user_date',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.listing.title} - {self.viewed_at}'