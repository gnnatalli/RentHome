from datetime import timedelta
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers

from apps.bookings.choices import BookingStatus
from apps.bookings.constants.booking_constants import ALLOWED_STATUS_TRANSITIONS
from apps.bookings.models import Booking
from apps.listings.models import Listing, listing


class BookingListSerializer(serializers.ModelSerializer):
    listing_title = serializers.CharField(source='listing.listing', read_only=True)
    listing_city = serializers.CharField(source='listing.city', read_only=True)
    tenant_email = serializers.EmailField(source='tenant.email', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    night_count = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            'id',
            'listing',
            'listing_title',
            'listing_city',
            'tenant',
            'tenant_email',
            'start_date',
            'end_date',
            'nights_count',
            'guests_count',
            'total_price',
            'status',
            'status_display',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'listing',
            'listing_title',
            'listing_city',
            'tenant',
            'tenant_email',
            'start_date',
            'end_date',
            'nights_count',
            'guests_count',
            'total_price',
            'status',
            'status_display',
            'created_at',
        ]

    def get_night_count(self, obj: Booking) -> int:
        if not obj.start_date or not obj.end_date:
            return 0
        return max((obj.end_date - obj.start_date).days, 0)


class BookingDetailSerializer(serializers.ModelSerializer):
    listing_title = serializers.CharField(source='listing.title', read_only=True)
    listing_city = serializers.CharField(source='listing.city', read_only=True)
    listing_address = serializers.CharField(source='listing.address', read_only=True)
    tenant_email = serializers.EmailField(source='tenant.email', read_only=True)
    tenant_username = serializers.CharField(source='tenant.username', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    night_count = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            'id',
            'listing',
            'listing_title',
            'listing_city',
            'listing_address',
            'tenant',
            'tenant_email',
            'tenant_username',
            'start_date',
            'end_date',
            'nights_count',
            'guests_count',
            'total_price',
            'status',
            'status_display',
            'cancellation_reason',
            'cancelled_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'listing',
            'listing_title',
            'listing_city',
            'listing_address',
            'tenant',
            'tenant_email',
            'tenant_username',
            'start_date',
            'end_date',
            'nights_count',
            'guests_count',
            'total_price',
            'status',
            'status_display',
            'cancellation_reason',
            'cancelled_at',
            'created_at',
            'updated_at',
        ]

    def get_night_count(self, obj: Booking) -> int:
        if not obj.start_date or not obj.end_date:
            return 0
        return max((obj.end_date - obj.start_date).days, 0)


class BookingCreateSerializer(serializers.ModelSerializer):
    listing = serializers.PrimaryKeyRelatedField(
        queryset=Listing.objects.filter(is_active=True, is_deleted=False),
    )
    guests_count = serializers.IntegerField(min_value=1, default=1)

    class Meta:
        model = Booking
        fields = [
            'id',
            'listing',
            'start_date',
            'end_date',
            'guests_count',
            'total_price',
            'status',
            'created_at',
        ]
        read_only_fields = ['id', 'total_price', 'status', 'created_at']

    def validate(self, attrs):
        request = self.context.get('request')
        user = getattr(request, 'user', None)

        listing: Listing = attrs['listing']
        start_date = attrs['start_date']
        end_date = attrs['end_date']

        if user and user.is_authenticated and listing.owner_id != user.id:
            raise serializers.ValidationError(
                {'listing': 'You cannot book your own listing.'}
            )

        if start_date < timezone.localdate():
            raise serializers.ValidationError(
                {'start_date': 'Check-in date cannot be in the past.'}
            )

        if end_date <= start_date:
            raise serializers.ValidationError(
                {'end_date': 'Check-out date must be later than check-in date.'}
            )

        overlapping_exists = Booking.objects.filter(
            listing=listing,
            start_date__lt=end_date,
            end_date__gt=start_date,
        ).exclude(
            status__in=[BookingStatus.CANCELLED, BookingStatus.REJECTED]
        ).exists()

        if overlapping_exists:
            raise serializers.ValidationError(
                {'non_field_errors': ['Selected dates overlap with an existing booking.']}
            )

        nights = (end_date - start_date).days
        attrs['total_price'] = (Decimal(nights) * listing.price).quantize(Decimal('0.01'))
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        user = getattr(request, 'user', None)

        if user and user.is_authenticated:
            validated_data['tenant'] = user
            if user and user.is_authenticated:
                validated_data['tenant'] = user
            elif 'tenant' not in validated_data:
                raise serializers.ValidationError({'tenant': 'Authenticated tenant is required.'})

            validated_data.setdefaut('status', BookingStatus.PENDING)
            return Booking.objects.create(**validated_data)


class BookingStatusSerializer(serializers.ModelSerializer):
    status = serializers.ChoiceField(choices=BookingStatus)
    cancellation_reason = serializers.CharField(
        trim_whitespace=True,
        required=False,
        allow_blank=True,
    )

    class Meta:
        model = Booking
        fields = [
            'id',
            'status',
            'cancellation_reason',
            'cancelled_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'cancelled_at', 'updated_at']

    def validate(self, attrs):
        instance: Booking | None = self.instance
        new_status = attrs.get('status')
        reason = attrs.get('cancellation_reason', '').strip()

        if instance is not None and new_status and new_status != instance.status:
            allowed_targets = ALLOWED_STATUS_TRANSITIONS.get(instance.status, set())
            if new_status not in allowed_targets:
                raise serializers.ValidationError(
                    {
                        'status': (
                            f"Cannot transition booking status from "
                            f"'{instance.status}' to '{new_status}'."
                        )
                    }
                )

        if new_status == BookingStatus.CANCELLED:
            if not reason and not (instance and instance.cancellation_reason):
                raise serializers.ValidationError(
                    {'cancellation_reason': 'Cancellation reason is required when cancelling a booking.'}
                )
            if instance and instance.start_date:
                cancel_deadline = instance.start_date - timedelta(days=2)
                if timezone.localdate() >= cancel_deadline:
                    raise serializers.ValidationError(
                        {'status': 'Booking can only be cancelled at least 2 days before check-in.'}
                    )

        attrs['cancellation_reason'] = reason
        return attrs


