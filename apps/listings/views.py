from django.db.models import Q

from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import Listing
from .serializers import (
    ListingCreateSerializer,
    ListingDetailSerializer,
    ListingListSerializer,
    ListingUpdateSerializer,
)


def _is_listing_manager(user, listing: Listing) -> bool:
    return bool(user and user.is_authenticated and (user.is_staff or listing.owner_id == user.id))


class ListingListView(generics.ListAPIView):
    serializer_class = ListingListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = Listing.objects.select_related('owner').filter(is_active=True)

        city = self.request.query_params.get('city')
        listing_type = self.request.query_params.get('listing_type')
        min_price = self.request.query_params.get('min_price')
        max_price = self.request.query_params.get('max_price')
        min_rooms = self.request.query_params.get('min_rooms')
        owner_id = self.request.query_params.get('owner_id')
        search = self.request.query_params.get('search')

        if city:
            queryset = queryset.filter(city__iexact=city.strip())
        if listing_type:
            queryset = queryset.filter(listing_type__iexact=listing_type.strip())
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)
        if min_rooms:
            queryset = queryset.filter(rooms__gte=min_rooms)
        if owner_id:
            queryset = queryset.filter(owner_id=owner_id)
        if search:
            term = search.strip()
            queryset = queryset.filter(
                Q(title__icontains=term)
                | Q(description__icontains=term)
                | Q(city__icontains=term)
            )

        return queryset


class ListingCreateView(generics.CreateAPIView):
    serializer_class = ListingCreateSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        listing = serializer.save()

        return Response(
            ListingDetailSerializer(listing, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class ListingDetailView(generics.RetrieveAPIView):
    serializer_class = ListingDetailSerializer
    permission_classes = [AllowAny]
    queryset = Listing.objects.select_related('owner')


class ListingUpdateView(generics.UpdateAPIView):
    serializer_class = ListingUpdateSerializer
    permission_classes = [IsAuthenticated]
    queryset = Listing.objects.select_related('owner')
    http_method_names = ['patch', 'put', 'head', 'options']

    def get_object(self):
        listing = super().get_object()
        if _is_listing_manager(self.request.user, listing):
            return listing
        self.permission_denied(self.request, message='Only the listing owner can edit this listing.')

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', True)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        listing = serializer.save()

        return Response(
            ListingDetailSerializer(listing, context={'request': request}).data,
            status=status.HTTP_200_OK,
        )


class ListingDeleteView(generics.DestroyAPIView):
    permission_classes = [IsAuthenticated]
    queryset = Listing.objects.select_related('owner')

    def get_object(self):
        listing = super().get_object()
        if _is_listing_manager(self.request.user, listing):
            return listing
        self.permission_denied(self.request, message='Only the listing owner can delete this listing.')

    def perform_destroy(self, instance: Listing):
        instance.delete()
