from django.db import models
from django.conf import settings


class Property(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='properties',
        verbose_name='Owner'
    )

    title = models.CharField(
        max_length=200,
        verbose_name='Title'
    )

    description = models.TextField(
        verbose_name='Description'
    )

    city = models.CharField(
        max_length=100,
        verbose_name='City'
    )

    address = models.CharField(
        max_length=255,
        verbose_name='Address'
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Price per night'
    )

    rooms = models.PositiveSmallIntegerField(
        verbose_name='Number of rooms'
    )

    property_type = models.CharField(
        max_length=20,
        choices=[
            ('apartment', 'Apartment'),
            ('house', 'House'),
            ('room', 'Room'),
        ],
        verbose_name='Property Type'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='Is Active'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Created at'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Updated at'
    )

    class Meta:
        db_table = 'properties'
        verbose_name = 'Property'
        verbose_name_plural = 'Properties'
        ordering = ['-created_at']

    def __str__(self):
        return self.title
