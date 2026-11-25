from django.db import models
from django.conf import settings


class SearchHistory(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='search_history',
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
        db_table = 'search_history'
        verbose_name = 'Search History'
        verbose_name_plural = 'Search Histories'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.query}'