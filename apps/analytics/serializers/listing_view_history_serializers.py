from rest_framework import serializers

from apps.analytics.models import ListingViewHistory
from apps.listings.models import Listing


class ListingViewHistoryListSerializer(serializers.ModelSerializer):
    listing_title = serializers.CharField(source='listing.title', read_only=True)
    listing_city = serializers.CharField(source='listing.city', read_only=True)
    user_email = serializers.EmailField(
        source='user.email',
        read_only=True,
        allow_null=True,
        default=None,
    )

    class Meta:
        model = ListingViewHistory
        fields = [
            'id',
            'listing',
            'listing_title',
            'listing_city',
            'user',
            'user_email',
            'viewed_at',
        ]
        read_only_fields = [
            'id',
            'listing',
            'listing_title',
            'listing_city',
            'user',
            'user_email',
            'viewed_at',
        ]
        
        
class ListingViewHistoryCreateSerializer(serializers.ModelSerializer):
    listing = serializers.PrimaryKeyRelatedField(
        queryset=Listing.objects.filter(is_deleted=False), 
    )
    
    class Meta:
        model = ListingViewHistory
        fields = [
            'id',
            'listing',
            'user',
            'viewed_at',
        ]
        read_only_fields = ['id', 'user', 'viewed_at']

    def create(self, validated_data):
        request = self.context.get('request')
        user = getattr(request, 'user', None)

        if user and user.is_authenticated:
            validated_data['user'] = user
        else:
            validated_data['user'] = None

        return ListingViewHistory.objects.create(**validated_data)