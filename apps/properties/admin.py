from django.contrib import admin

from .models import Property

@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ('title', 'city', 'price', 'rooms', 'property_type', 'owner', 'is_active')
    list_filter = ('city', 'property_type', 'is_active',)
    search_fields = ('title', 'description', 'city', 'address', 'price', 'owner__username', 'owner__email')
    ordering = ('-created_at',)

