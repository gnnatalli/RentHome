from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        'property',
        'author',
        'rating',
        'booking',
        'created_at',
    )
    list_filter = (
        'rating',
        'created_at')

    search_fields = (
        'property__title',
        'author__username',
        'author__email',
        'comment',
    )
    ordering = ('-created_at',)