import os
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from io import BytesIO

from bson import Binary
from django.http import HttpResponse
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from PIL import Image, UnidentifiedImageError

from core.mongo import collections
from core.usage import usage_status


PRICE = Decimal("500.00")
MAX_PROOF_BYTES = 4 * 1024 * 1024
PAYMENT_METHODS = {"telebirr": "Telebirr", "cbe": "CBE"}


def _public_payment_accounts():
    settings = collections()["system_settings"].find_one({"_id": "platform"}) or {}
    return {
        "telebirr": {"account_name": settings.get("telebirr_account_name") or "Mebrie Awoke", "account_number": settings.get("telebirr_account_number") or "+251922545447"},
        "cbe": {"account_name": settings.get("cbe_account_name") or "Mebrie Awoke", "account_number": settings.get("cbe_account_number") or "1000591936666", "branch": settings.get("cbe_branch", "")},
    }


def _payment_summary(doc):
    return {
        "id": str(doc["_id"]), "method": doc.get("method"), "method_label": PAYMENT_METHODS.get(doc.get("method"), doc.get("method", "")),
        "amount": doc.get("amount", "500.00"), "currency": "ETB", "transaction_reference": doc.get("transaction_reference", ""),
        "status": doc.get("status", "pending"), "admin_note": doc.get("admin_note", ""),
        "created_at": doc.get("created_at"), "reviewed_at": doc.get("reviewed_at"),
        "proof_available": bool(doc.get("proof_data")),
    }


class SubscriptionStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        now = datetime.now(timezone.utc)
        c = collections()
        sub = c["subscriptions"].find_one({"user_id": request.user.id})
        active = bool(sub and sub.get("plan") == "premium" and sub.get("current_period_end") and sub["current_period_end"] > now)
        if sub and sub.get("plan") == "premium" and not active:
            c["subscriptions"].update_one({"user_id": request.user.id}, {"$set": {"plan": "free", "updated_at": now}})
        payments = [_payment_summary(p) for p in c["payments"].find({"user_id": request.user.id, "method": {"$in": list(PAYMENT_METHODS)}}).sort("created_at", -1).limit(10)]
        return Response({
            "plan": "premium" if active else "free", "premium_active": active,
            "current_period_end": sub.get("current_period_end") if sub else None,
            "premium_amount_etb": str(PRICE), "checkout_available": True,
            "payment_accounts": _public_payment_accounts(), "payment_requests": payments,
            "usage": usage_status(request.user.id, now),
        })


class ManualPaymentView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        method = str(request.data.get("method", "")).lower().strip()
        reference = str(request.data.get("transaction_reference", "")).strip()
        proof = request.FILES.get("proof")
        if method not in PAYMENT_METHODS:
            return Response({"method": ["Choose Telebirr or CBE."]}, status=400)
        if not reference or len(reference) > 120:
            return Response({"transaction_reference": ["Enter a valid transaction reference (maximum 120 characters)."]}, status=400)
        if not proof:
            return Response({"proof": ["Upload your payment screenshot."]}, status=400)
        if proof.size > MAX_PROOF_BYTES:
            return Response({"proof": ["Screenshot must be 4 MB or smaller."]}, status=400)
        try:
            raw = proof.read()
            image = Image.open(BytesIO(raw))
            image.verify()
            content_type = Image.MIME.get(image.format)
            if content_type not in {"image/jpeg", "image/png", "image/webp"}:
                raise ValueError("Unsupported image format.")
        except (UnidentifiedImageError, OSError, ValueError):
            return Response({"proof": ["Upload a valid JPG, PNG, or WebP screenshot."]}, status=400)

        c = collections()
        if not _public_payment_accounts()[method].get("account_number"):
            return Response({"detail": "This payment method is not configured yet. Please contact support."}, status=503)
        now = datetime.now(timezone.utc)
        existing = c["payments"].find_one({"transaction_reference_normalized": reference.casefold()})
        if existing:
            return Response({"transaction_reference": ["This transaction reference has already been submitted."]}, status=409)
        pending = c["payments"].find_one({"user_id": request.user.id, "method": {"$in": list(PAYMENT_METHODS)}, "status": "pending"})
        if pending:
            return Response({"detail": "You already have a payment awaiting review. Please wait for admin review."}, status=409)
        doc = {
            "user_id": request.user.id, "username": request.user.username, "email": request.user.email,
            "tx_ref": "manual-" + uuid.uuid4().hex,
            "method": method, "amount": "500.00", "currency": "ETB",
            "transaction_reference": reference, "transaction_reference_normalized": reference.casefold(),
            "status": "pending", "admin_note": "", "proof_data": Binary(raw), "proof_content_type": content_type,
            "created_at": now, "reviewed_at": None, "reviewed_by": None,
        }
        try:
            result = c["payments"].insert_one(doc)
        except Exception as exc:
            if getattr(exc, "code", None) == 11000:
                return Response({"transaction_reference": ["This transaction reference has already been submitted."]}, status=409)
            raise
        doc["_id"] = result.inserted_id
        return Response({"payment": _payment_summary(doc), "detail": "Payment proof submitted. Premium will be activated after an administrator verifies the transfer."}, status=201)


class PaymentProofView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request, pk):
        from bson import ObjectId
        if not ObjectId.is_valid(pk):
            return Response({"detail": "Invalid payment ID."}, status=400)
        doc = collections()["payments"].find_one({"_id": ObjectId(pk), "method": {"$in": list(PAYMENT_METHODS)}})
        if not doc or not doc.get("proof_data"):
            return Response({"detail": "Payment proof not found."}, status=404)
        response = HttpResponse(bytes(doc["proof_data"]), content_type=doc.get("proof_content_type", "application/octet-stream"))
        response["Content-Disposition"] = 'inline; filename="payment-proof"'
        response["X-Content-Type-Options"] = "nosniff"
        return response
