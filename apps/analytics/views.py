from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response

from .models import ListingViewHistory, SearchHistory
from .serializers import (
    ListingViewHistoryCreateSerializer,
    ListingViewHistoryListSerializer,
    SearchHistoryCreateSerializer,
    SearchHistoryListSerializer,
)


class ListingViewHistoryListView(generics.ListAPIView):
    serializer_class = ListingViewHistoryListSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        queryset = ListingViewHistory.objects.select_related('listing', 'user')
        listing_id = self.request.query_params.get('listing_id')
        user_id = self.request.query_params.get('user_id')

        if listing_id:
            queryset = queryset.filter(listing_id=listing_id)
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        return queryset


class ListingViewHistoryCreateView(generics.CreateAPIView):
    serializer_class = ListingViewHistoryCreateSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()

        return Response(
            ListingViewHistoryListSerializer(instance).data,
            status=status.HTTP_201_CREATED,
        )


class SearchHistoryListView(generics.ListAPIView):
    serializer_class = SearchHistoryListSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        queryset = SearchHistory.objects.select_related('user')
        user_id = self.request.query_params.get('user_id')
        query = self.request.query_params.get('query')

        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if query:
            queryset = queryset.filter(query__icontains=query.strip())
        return queryset


class SearchHistoryCreateView(generics.CreateAPIView):
    serializer_class = SearchHistoryCreateSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()

        return Response(
            SearchHistoryListSerializer(instance).data,
            status=status.HTTP_201_CREATED,
        )
