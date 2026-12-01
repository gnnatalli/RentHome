from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from apps.bookings.choices import BookingStatus
from apps.bookings.models import Booking
from apps.listings.models import Listing
from apps.reviews.choices import Rating
from apps.reviews.constants import REVIEW_WINDOW_DAYS
from apps.reviews.models import Review


class ReviewListSerializer(serializers.ModelSerializer):
    author_email = serializers.EmailField(source='author.email', read_only=True)
    author_username = serializers.CharField(source='author.username', read_only=True)
    listing_title = serializers.CharField(source='listing.title', read_only=True)
    rating_display = serializers.CharField(source='get_rating_display', read_only=True)

    class Meta:
        model = Review
        fields = [
            'id',
            'listing',
            'listing_title',
            'booking',
            'author',
            'author_email',
            'author_username',
            'rating',
            'rating_display',
            'comment',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'listing',
            'listing_title',
            'booking',
            'author',
            'author_email',
            'author_username',
            'rating',
            'rating_display',
            'comment',
            'created_at',
        ]


class ReviewCreateSerializer(serializers.ModelSerializer):
    booking = serializers.PrimaryKeyRelatedField(queryset=Booking.objects.select_related('listing', 'tenant'))
    listing = serializers.PrimaryKeyRelatedField(
        queryset=Listing.objects.all(),
        required=False,
    )
    rating = serializers.ChoiceField(choices=Rating.choices)
    comment = serializers.CharField(trim_whitespace=True, min_length=3)

    class Meta:
        model = Review
        fields = [
            'id',
            'booking',
            'listing',
            'rating',
            'comment',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def validate_booking(self, booking: Booking) -> Booking:
        request = self.context.get('request')
        user = getattr(request, 'user', None)

        if hasattr(booking, 'review'):
            raise serializers.ValidationError('A review for this booking already exists.')

        if user and user.is_authenticated and booking.tenant_id != user.id:
            raise serializers.ValidationError('Only the tenant who made the booking can leave a review.')

        if booking.status != BookingStatus.COMPLETED:
            raise serializers.ValidationError('A review can only be left for a completed booking.')

        deadline_date = booking.end_date + timedelta(days=REVIEW_WINDOW_DAYS)
        if timezone.localdate() > deadline_date:
            raise serializers.ValidationError(
                f'Review window ({REVIEW_WINDOW_DAYS} days after check-out) has expired.'
            )

        return booking

    def validate(self, attrs):
        booking: Booking = attrs['booking']
        listing = attrs.get('listing')

        if listing is not None and listing.pk != booking.listing_id:
            raise serializers.ValidationError({'listing': 'Review listing must match the booked listing.'})

        attrs['listing'] = booking.listing
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        user = getattr(request, 'user', None)

        if user and user.is_authenticated:
            validated_data['author'] = user
        elif 'author' not in validated_data:
            raise serializers.ValidationError({'author': 'Authenticated author is required.'})

        return Review.objects.create(**validated_data)
