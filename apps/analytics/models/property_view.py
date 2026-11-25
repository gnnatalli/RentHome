from django.db import models
from django.conf import settings

from apps.properties.models import Property


class PropertyView(models.Model):

    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='views',
        verbose_name='Property',
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='property_views',
        verbose_name='User',
    )

    viewed_at = models.DateField(
        auto_now_add=True,
        verbose_name='Viewed at',
    )

    class Meta:
        db_table = 'property_view'
        verbose_name = 'Property View'
        verbose_name_plural = 'Property Views'
        ordering = ('-viewed_at',)

    def __str__(self):
        return f'{self.property.title} - {self.viewed_at}'