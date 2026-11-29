from django.urls import path
from accounts.views import UserProfileAPIView,PasswordChangeAPIView
from accounts.password_reset import PasswordResetRequestAPIView, PasswordResetStatusAPIView, PasswordResetConfirmAPIView, AdminPasswordResetRequestsAPIView

urlpatterns = [
    path("profile/", UserProfileAPIView.as_view(), name="account-profile"),
    path("password/", PasswordChangeAPIView.as_view(), name="account-password"),
    path("auth/password-reset/request/", PasswordResetRequestAPIView.as_view(), name="password-reset-request"),
    path("auth/password-reset/status/", PasswordResetStatusAPIView.as_view(), name="password-reset-status"),
    path("auth/password-reset/confirm/", PasswordResetConfirmAPIView.as_view(), name="password-reset-confirm"),
    path("admin/password-resets/", AdminPasswordResetRequestsAPIView.as_view(), name="admin-password-resets"),
    path("admin/password-resets/<str:pk>/", AdminPasswordResetRequestsAPIView.as_view(), name="admin-password-reset-review"),
]
