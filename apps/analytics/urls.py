from django.urls import path

from .views import (
    ListingViewHistoryCreateView,
    ListingViewHistoryListView,
    SearchHistoryCreateView,
    SearchHistoryListView,
)

app_name = 'analytics'

urlpatterns = [
    path('listing-views/', ListingViewHistoryListView.as_view(), name='listing_view_list'),
    path('listing-views/create/', ListingViewHistoryCreateView.as_view(), name='listing_view_create'),
    path('searches/', SearchHistoryListView.as_view(), name='search_list'),
    path('searches/create/', SearchHistoryCreateView.as_view(), name='search_create'),
]