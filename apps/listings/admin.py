from decimal import Decimal

from django.contrib import admin

from .models import Listing


class PriceRangeFilter(admin.SimpleListFilter):
    title = 'Price per night'
    parameter_name = 'price_range'

    def lookups(self, request, model_admin):
        return (
            ('under_100', 'Up to 100'),
            ('100_250', '100 to 250'),
            ('over_250', 'Over 250'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'under_100':
            return queryset.filter(price__lte=Decimal('100.00'))
        if self.value() == '100_250':
            return queryset.filter(price__gt=Decimal('100.00'), price__lte=Decimal('250.00'))
        if self.value() == 'over_250':
            return queryset.filter(price__gt=Decimal('250.00'))
        return queryset


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'title',
        'city',
        'price',
        'rooms',
        'listing_type',
        'owner',
        'is_active',
        'is_deleted',
        'created_at',
    )
    list_filter = (PriceRangeFilter, 'city', 'listing_type', 'is_active', 'is_deleted', 'created_at')
    search_fields = (
        'title',
        'description',
        'city',
        'address',
        'price',
        'owner__username',
        'owner__email',
    )
    list_select_related = ('owner',)
    readonly_fields = ('deleted_at', 'created_at', 'updated_at')
    ordering = ('-created_at',)
