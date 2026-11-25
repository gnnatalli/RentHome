from django.contrib import admin

from .models import SearchHistory, PropertyView


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'query', 'created_at')
    search_fields = ('user__username', 'query')
    ordering = ('-created_at',)


@admin.register(PropertyView)
class PropertyViewAdmin(admin.ModelAdmin):
    list_display = ('property', 'user', 'viewed_at')
    list_filter = ('viewed_at',)
    search_fields = ('property__title', 'user__username')
    ordering = ('-viewed_at',)
