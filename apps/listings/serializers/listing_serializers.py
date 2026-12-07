from django.db import IntegrityError
from django.db.models import Avg
from rest_framework import serializers

from apps.listings.models import Listing


class ListingListSerializer(serializers.ModelSerializer):
    owner_email = serializers.EmailField(source='owner.email', read_only=True)
    listing_type_display = serializers.CharField(
        source='get_listing_type_display',
        read_only=True,
    )

    class Meta:
        model = Listing
        fields = [
            'id',
            'owner',
            'owner_email',
            'title',
            'city',
            'price',
            'rooms',
            'listing_type',
            'listing_type_display',
            'is_active',
            'created_at',
        ]
        read_only_fields = fields


class ListingDetailSerializer(serializers.ModelSerializer):
    owner_email = serializers.EmailField(source='owner.email', read_only=True)
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    listing_type_display = serializers.CharField(
        source='get_listing_type_display',
        read_only=True,
    )
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()

    class Meta:
        model = Listing
        fields = [
            'id',
            'owner',
            'owner_email',
            'owner_username',
            'title',
            'description',
            'city',
            'address',
            'price',
            'rooms',
            'listing_type',
            'listing_type_display',
            'average_rating',
            'review_count',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'owner',
            'owner_email',
            'owner_username',
            'title',
            'description',
            'city',
            'address',
            'price',
            'rooms',
            'listing_type',
            'listing_type_display',
            'average_rating',
            'review_count',
            'is_active',
            'created_at',
            'updated_at',
        ]

    def get_average_rating(self, obj: Listing):
        if not hasattr(obj, 'reviews'):
            return None
        avg = obj.reviews.aggregate(avg_rating=Avg('rating')).get('avg_rating')
        return round(avg, 2) if avg is not None else None

    def get_review_count(self, obj: Listing) -> int:
        if not hasattr(obj, 'reviews'):
            return 0
        return obj.reviews.count()


class ListingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Listing
        fields = [
            'id',
            'title',
            'description',
            'city',
            'address',
            'price',
            'rooms',
            'listing_type',
            'is_active',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def validate(self, attrs):
        city = attrs.get('city')
        address = attrs.get('address')

        if city and address:
            existing = Listing.all_objects.filter(
                city__iexact=city.strip(),
                address__iexact=address.strip(),
            ).first()

            if existing is not None:
                if existing.is_deleted:
                    raise serializers.ValidationError(
                        {
                            'address': (
                                'A listing with this city and address was previously '
                                'deleted. Please contact support to restore or register it.'
                            )
                        }
                    )
                raise serializers.ValidationError(
                    {'address': 'A listing with this city and address already exists.'}
                )
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        user = getattr(request, 'user', None)

        if user and user.is_authenticated:
            validated_data['owner'] = user
        elif 'owner' not in validated_data:
            raise serializers.ValidationError({'owner': 'Authenticated owner is required.'})

        try:
            return Listing.objects.create(**validated_data)
        except IntegrityError as exc:
            raise serializers.ValidationError(
                {
                    'address': (
                        'A listing with this city and address already exists '
                        'or was previously deleted.'
                    )
                }
            ) from exc


class ListingUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Listing
        fields = [
            'id',
            'title',
            'description',
            'city',
            'address',
            'price',
            'rooms',
            'listing_type',
            'is_active',
            'updated_at',
        ]
        read_only_fields = ['id', 'updated_at']

    def validate(self, attrs):
        instance: Listing | None = self.instance
        city = attrs.get('city', instance.city if instance else None)
        address = attrs.get('address', instance.address if instance else None)

        if city and address:
            qs = Listing.all_objects.filter(
                city__iexact=city.strip(),
                address__iexact=address.strip(),
            )
            if instance is not None:
                qs = qs.exclude(pk=instance.pk)

            existing = qs.first()
            if existing is not None:
                if existing.is_deleted:
                    raise serializers.ValidationError(
                        {
                            'address': (
                                'A listing with this city and address was previously '
                                'deleted. Please contact support to restore or register it.'
                            )
                        }
                    )
                raise serializers.ValidationError(
                    {'address': 'A listing with this city and address already exists.'}
                )
        return attrs

    def update(self, instance: Listing, validated_data):
        try:
            return super().update(instance, validated_data)
        except IntegrityError as exc:
            raise serializers.ValidationError(
                {
                    'address': (
                        'A listing with this city and address already exists '
                        'or was previously deleted.'
                    )
                }
            ) from exc
