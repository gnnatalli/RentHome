from django.db.models import Q

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.bookings.choices import BookingStatus
from .models import Booking
from .serializers import (
    BookingCreateSerializer,
    BookingDetailSerializer,
    BookingListSerializer,
    BookingStatusSerializer,
)


def _can_access_booking(user, booking: Booking) -> bool:
    return (
        user.is_staff
        or booking.tenant_id == user.id
        or booking.listing.owner_id == user.id
    )


class BookingListView(generics.ListAPIView):
    serializer_class = BookingListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Booking.objects.select_related('listing', 'tenant')

        if not user.is_staff:
            queryset = queryset.filter(Q(tenant=user) | Q(listing__owner=user))

        status_param = self.request.query_params.get('status')
        listing_id = self.request.query_params.get('listing_id')

        if status_param:
            queryset = queryset.filter(status=status_param)
        if listing_id:
            queryset = queryset.filter(listing_id=listing_id)

        return queryset


class BookingCreateView(generics.CreateAPIView):
    serializer_class = BookingCreateSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = serializer.save()

        return Response(
            BookingDetailSerializer(booking, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )


class BookingDetailView(generics.RetrieveAPIView):
    serializer_class = BookingDetailSerializer
    permission_classes = [IsAuthenticated]
    queryset = Booking.objects.select_related('listing', 'tenant')

    def get_object(self):
        booking = super().get_object()
        if _can_access_booking(self.request.user, booking):
            return booking
        self.permission_denied(self.request, message='Access denied for this booking.')


class BookingStatusUpdateView(generics.UpdateAPIView):
    serializer_class = BookingStatusSerializer
    permission_classes = [IsAuthenticated]
    queryset = Booking.objects.select_related('listing', 'tenant')
    http_method_names = ['patch', 'put', 'head', 'options']

    def get_object(self):
        booking = super().get_object()
        if _can_access_booking(self.request.user, booking):
            return booking
        self.permission_denied(self.request, message='Access denied for this booking.')

    def _check_status_role(self, user, booking: Booking, target_status: str | None):
        if not target_status or user.is_staff:
            return

        is_owner = booking.listing.owner_id == user.id
        is_tenant = booking.tenant_id == user.id

        if target_status in {
            BookingStatus.APPROVED,
            BookingStatus.REJECTED,
            BookingStatus.COMPLETED,
        }:
            if not is_owner:
                self.permission_denied(
                    self.request,
                    message='Only the listing owner can approve, reject, or complete a booking.',
                )
        elif target_status == BookingStatus.CANCELLED:
            if not (is_owner or is_tenant):
                self.permission_denied(
                    self.request,
                    message='Only the tenant or listing owner can cancel a booking.',
                )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', True)
        instance = self.get_object()
        self._check_status_role(request.user, instance, request.data.get('status'))

        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        booking = serializer.save()

        return Response(
            BookingDetailSerializer(booking, context={'request': request}).data,
            status=status.HTTP_200_OK,
        )
