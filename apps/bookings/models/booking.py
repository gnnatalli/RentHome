from django.db import models
from django.conf import settings

from apps.properties.models import Property


class Booking(models.Model):

    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='bookings',
        verbose_name='Property'
    )

    tenant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookings',
        verbose_name='Tenant'
    )

    start_date = models.DateField(
        verbose_name='Check-in date'
    )

    end_date = models.DateField(
        verbose_name='Check-out date'
    )

    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('cancelled', 'Cancelled'),
            ('completed', 'Completed'),
        ],
        default='pending',
        verbose_name='Booking status'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Created at'
    )

    class Meta:
        db_table = 'bookings'
        verbose_name = 'Booking'
        verbose_name_plural = 'Bookings'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.property.title} - {self.tenant.username}'