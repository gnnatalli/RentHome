from django.contrib import admin

from .models import ListingViewHistory, SearchHistory


@admin.register(ListingViewHistory)
class ListingViewHistoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'listing', 'user', 'viewed_at')
    list_filter = ('viewed_at',)
    search_fields = ('listing__title', 'user__email')
    list_select_related = ('listing', 'user')
    readonly_fields = ('viewed_at',)


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'query', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('query', 'user__email')
    list_select_related = ('user',)
    readonly_fields = ('created_at',)
