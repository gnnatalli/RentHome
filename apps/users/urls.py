from django.urls import path

from .views import (
    ChangePasswordView,
    UserDetailView,
    UserListView,
    UserProfileView,
    UserRegistrationView,
)

app_name = 'users'

urlpatterns = [
    path('', UserListView.as_view(), name='user_list'),
    path('register/', UserRegistrationView.as_view(), name='user_register'),
    path('me/', UserProfileView.as_view(), name='user_me'),
    path('me/password/', ChangePasswordView.as_view(), name='user_change_password'),
    path('<int:pk>/', UserDetailView.as_view(), name='user_detail'),
]