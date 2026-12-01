from django.contrib import admin

from .models import Listing

@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ('title', 'city', 'price', 'rooms', 'listing_type', 'owner', 'is_active')
    list_filter = ('city', 'listing_type', 'is_active',)
    search_fields = ('title', 'description', 'city', 'address', 'price', 'owner__username', 'owner__email')
    ordering = ('-created_at',)

