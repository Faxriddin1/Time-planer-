from django.urls import path
from .views import GoogleLoginCallbackView, CustomTokenRefreshView, LogoutView

app_name = 'apps.auth'

urlpatterns = [
    path('google/callback', GoogleLoginCallbackView.as_view(), name='google_callback'),
    path('refresh', CustomTokenRefreshView.as_view(), name='token_refresh'),
    path('logout', LogoutView.as_view(), name='logout'),
]
