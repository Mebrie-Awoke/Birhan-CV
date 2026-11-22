from django.urls import path
from accounts.views import UserProfileAPIView,PasswordChangeAPIView
urlpatterns=[path("profile/",UserProfileAPIView.as_view(),name="account-profile"),path("password/",PasswordChangeAPIView.as_view(),name="account-password")]
