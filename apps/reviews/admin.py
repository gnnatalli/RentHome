from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'listing',
        'author',
        'rating',
        'booking',
        'created_at',
    )
    list_filter = (
        'rating',
        'created_at')

    search_fields = (
        'listing__title',
        'author__username',
        'author__email',
        'comment',
    )
    list_select_related = ('listing', 'author', 'booking')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)