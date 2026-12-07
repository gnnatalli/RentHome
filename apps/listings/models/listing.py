from django.conf import settings
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.listings.choices import ListingType
from apps.listings.constants import MAX_ROOMS, MIN_PRICE, MIN_ROOMS



class ActiveListingManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)


class Listing(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='listings',
        verbose_name='Owner',
    )

    title = models.CharField(
        max_length=200,
        verbose_name='Title',
    )

    description = models.TextField(
        validators=[MaxLengthValidator(2000)],
        verbose_name='Description',
    )

    city = models.CharField(
        max_length=100,
        verbose_name='City',
    )

    address = models.CharField(
        max_length=255,
        verbose_name='Address',
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(MIN_PRICE)],
        verbose_name='Price per night',
    )

    rooms = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(MIN_ROOMS),
            MaxValueValidator(MAX_ROOMS),
        ],
        verbose_name='Number of rooms',
    )

    listing_type = models.CharField(
        max_length=20,
        choices=ListingType,
        verbose_name='Listing type',
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='Is active',
    )

    is_deleted = models.BooleanField(
        default=False,
        verbose_name='Is deleted',
    )

    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Deleted at',
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Created at',
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Updated at',
    )

    objects = ActiveListingManager()
    all_objects = models.Manager()

    class Meta:
        db_table = 'listings'
        verbose_name = 'Listing'
        verbose_name_plural = 'Listings'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['city', 'is_active', 'is_deleted'],
                name='idx_listing_city_active',
            ),
            models.Index(
                fields=['listing_type', 'price'],
                name='idx_listing_type_price',
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['city', 'address'],
                name='uq_listing_city_address',
            ),
            models.CheckConstraint(
                condition=Q(price__gt=0),
                name='chk_listing_price_positive',
            ),
            models.CheckConstraint(
                condition=Q(rooms__gte=MIN_ROOMS) & Q(rooms__lte=MAX_ROOMS),
                name='chk_listing_room_range',
            ),
            models.CheckConstraint(
                condition=Q(listing_type__in=ListingType.values),
                name='chk_listing_valid_type',
            ),
        ]

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.is_active = False
        if self.deleted_at is None:
            self.deleted_at = timezone.now()
        self.save(
            using=using,
            update_fields=['is_deleted', 'is_active', 'deleted_at', 'updated_at'],
        )

    def __str__(self) -> str:
        return f'{self.title} ({self.city})'
