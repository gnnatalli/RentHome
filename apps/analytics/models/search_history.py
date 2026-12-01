from django.conf import settings
from django.db import models


class SearchHistory(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='search_histories',
        verbose_name='User'
    )

    query = models.CharField(
        max_length=255,
        verbose_name='Search query'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Created at'
    )

    class Meta:
        db_table = 'search_histories'
        verbose_name = 'Search History'
        verbose_name_plural = 'Search Histories'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['user', '-created_at'],
                name='idx_search_hist_user_created',
            )
        ]

    def __str__(self) -> str:
        user_label = self.user.email if self.user else 'Anonymous'
        return f'{user_label} - {self.query}'