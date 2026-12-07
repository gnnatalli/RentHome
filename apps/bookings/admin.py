from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'listing',
        'tenant',
        'status',
        'start_date',
        'end_date',
        'guests_count',
        'total_price',
        'created_at',
    )
    list_filter = ('status', 'start_date', 'end_date', 'created_at')
    search_fields = (
        'listing__title',
        'listing__city',
        'tenant__email',
        'tenant__username',
        'cancellation_reason',
    )
    list_select_related = ('listing', 'tenant')
    readonly_fields = ('cancelled_at', 'created_at', 'updated_at')
    ordering = ('-created_at',)
