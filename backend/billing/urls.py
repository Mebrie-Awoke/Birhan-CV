from django.urls import path
from billing.views import SubscriptionStatusView, ManualPaymentView, PaymentProofView

urlpatterns = [
    path("subscription/", SubscriptionStatusView.as_view(), name="subscription-status"),
    path("manual-payment/", ManualPaymentView.as_view(), name="manual-payment"),
    path("payment-proof/<str:pk>/", PaymentProofView.as_view(), name="payment-proof"),
]
