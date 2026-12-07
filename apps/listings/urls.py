from django.urls import path

from .views import (
    ListingCreateView,
    ListingDeleteView,
    ListingDetailView,
    ListingListView,
    ListingUpdateView,
)

app_name = 'listings'

urlpatterns = [
    path('', ListingListView.as_view(), name='listing_list'),
    path('create/', ListingCreateView.as_view(), name='listing_create'),
    path('<int:pk>/', ListingDetailView.as_view(), name='listing_detail'),
    path('<int:pk>/update/', ListingUpdateView.as_view(), name='listing_update'),
    path('<int:pk>/delete/', ListingDeleteView.as_view(), name='listing_delete'),
]