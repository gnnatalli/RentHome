from django.urls import path

from .views import (
    BookingCreateView,
    BookingDetailView,
    BookingListView,
    BookingStatusUpdateView,
)

app_name = 'bookings'

urlpatterns = [
    path('', BookingListView.as_view(), name='booking_list'),
    path('create/', BookingCreateView.as_view(), name='booking_create'),
    path('<int:pk>/', BookingDetailView.as_view(), name='booking_detail'),
    path('<int:pk>/status/', BookingStatusUpdateView.as_view(), name='booking_status'),
]