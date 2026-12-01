from django.db.models import Avg
from rest_framework import serializers

from apps.listings.choices import ListingType
from apps.listings.constants import MAX_ROOMS, MAX_ROOMS, MIN_PRICE, MIN_ROOMS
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
        read_only_fields = [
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
            'reviews_count',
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
    title = serializers.CharField(trim_whitespace=True, max_length=200)
    description = serializers.CharField(trim_whitespace=True)
    city = serializers.CharField(trim_whitespace=True, max_length=100)
    address = serializers.CharField(trim_whitespace=True, max_length=200)
    price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=MIN_PRICE,
    )
    rooms= serializers.IntegerField(min_value=MIN_ROOMS, max_value=MAX_ROOMS)
    listing_type = serializers.ChoiceField(choices=ListingType.choices)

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

    def validate_title(self, value: str) -> str:
        if len(value) < 3:
            raise serializers.ValidationError('Title must be at least 3 characters long.')
        return value

    def validate_city(self, value: str) -> str:
        if len(value) < 2:
            raise serializers.ValidationError('City must be at least 2 characters long.')
        return value

    def validate_address(self, value: str) -> str:
        if len(value) < 3:
            raise serializers.ValidationError('Address must be at least 3 characters long.')
        return value

    def validate(self, attrs):
        city = attrs.get('city')
        address = attrs.get('address')

        if city and address:
            exists = Listing.objects.filter(
                city__iexact=city,
                address__iexact=address,
                is_deleted=False,
            ).exists()
            if exists:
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

        return Listing.objects.create(**validated_data)


class ListingUpdateSerializer(serializers.ModelSerializer):
    title = serializers.CharField(trim_whitespace=True, max_length=200, required=False)
    description = serializers.CharField(trim_whitespace=True, required=False)
    city = serializers.CharField(trim_whitespace=True, max_length=100, required=False)
    address = serializers.CharField(trim_whitespace=True, max_length=200, required=False)
    price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=MIN_PRICE,
        required=False,
    )
    rooms= serializers.IntegerField(
        min_value=MIN_ROOMS,
        max_value=MAX_ROOMS,
        required=False,
    )
    listing_type = serializers.ChoiceField(choices=ListingType, required=False)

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

    def validate_title(self, value: str) -> str:
        if len(value) < 3:
            raise serializers.ValidationError('Title must be at least 3 characters long.')
        return value

    def validate_city(self, value: str) -> str:
        if len(value) < 2:
            raise serializers.ValidationError('City must be at least 2 characters long.')
        return value

    def validate_address(self, value: str) -> str:
        if len(value) < 3:
            raise serializers.ValidationError('Address must be at least 3 characters long.')
        return value

    def validate(self, attrs):
        instance: Listing | None = self.instance
        city = attrs.get('city', instance.city if instance else None)
        address = attrs.get('address', instance.address if instance else None)

        if city and address:
            qs = Listing.objects.filter(
                city__iexact=city,
                address__iexact=address,
                is_deleted=False,
            )
            if instance is not None:
                qs = qs.exclude(pk=instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {'address': 'A listing with this city and address already exists.'}
                )
        return attrs