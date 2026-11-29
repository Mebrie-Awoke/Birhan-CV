"""Administrator-reviewed password recovery without email delivery."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from django.contrib.auth.hashers import make_password
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from core.mongo import collections


def _digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


class PasswordResetRequestAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        if not email or len(email) > 254 or "@" not in email:
            return Response({"email": ["Enter a valid email address."]}, status=400)
        now = datetime.now(timezone.utc)
        tracking_token = secrets.token_urlsafe(40)
        user = collections()["users"].find_one({
            "email_normalized": email, "is_active": True, "is_banned": {"$ne": True}
        })
        if user:
            pending = collections()["password_reset_requests"]
            recent = pending.count_documents({
                "user_id": str(user["_id"]),
                "created_at": {"$gte": now - timedelta(hours=1)},
                "status": {"$in": ["pending", "approved"]},
            })
            if recent >= 3:
                return Response({"detail": "A request was recently submitted. Please wait before trying again."}, status=429)
            pending.insert_one({
                "user_id": str(user["_id"]),
                "username": user.get("username", ""),
                "email": email,
                "status": "pending",
                "status_token_hash": _digest(tracking_token),
                "created_at": now,
            })
        return Response({
            "detail": "Your request has been submitted. This page will show the administrator's decision.",
            "tracking_token": tracking_token,
        })


class PasswordResetStatusAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        token = str(request.data.get("tracking_token", "")).strip()
        if not token or len(token) > 200:
            return Response({"status": "pending"})
        record = collections()["password_reset_requests"].find_one({"status_token_hash": _digest(token)})
        if not record:
            return Response({"status": "pending"})
        status = record.get("status", "pending")
        expires_at = record.get("approved_expires_at")
        if status == "approved" and expires_at:
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at <= datetime.now(timezone.utc):
                return Response({"status": "expired"})
        return Response({"status": status})


class PasswordResetConfirmAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        token = str(request.data.get("tracking_token", "")).strip()
        password = request.data.get("password", "")
        if not token or len(token) > 200:
            return Response({"detail": "This password reset request is invalid or expired."}, status=400)
        if not isinstance(password, str) or len(password) < 8 or len(password) > 128:
            return Response({"password": ["Password must contain 8–128 characters."]}, status=400)
        if password.lower() in {"password", "password123", "12345678", "qwerty123"}:
            return Response({"password": ["Choose a less common password."]}, status=400)
        requests = collections()["password_reset_requests"]
        now = datetime.now(timezone.utc)
        record = requests.find_one({
            "status_token_hash": _digest(token),
            "status": "approved",
            "approved_expires_at": {"$gt": now},
        })
        if not record:
            return Response({"detail": "Your request is not approved or the approval has expired."}, status=400)
        user_id = ObjectId(record["user_id"])
        users = collections()["users"]
        user = users.find_one({"_id": user_id, "is_active": True, "is_banned": {"$ne": True}})
        if not user:
            return Response({"detail": "This account is not available."}, status=400)
        changed = requests.update_one(
            {"_id": record["_id"], "status": "approved", "approved_expires_at": {"$gt": now}},
            {"$set": {"status": "completed", "completed_at": now},
             "$unset": {"status_token_hash": "", "approved_expires_at": ""}},
        )
        if not changed.modified_count:
            return Response({"detail": "This password reset request has already been used or expired."}, status=400)
        users.update_one(
            {"_id": user_id},
            {"$set": {"password": make_password(password), "password_changed_at": now},
             "$inc": {"token_version": 1}},
        )
        return Response({"detail": "Your password has been updated. You can now sign in."})


class AdminPasswordResetRequestsAPIView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        collection = collections()["password_reset_requests"]
        docs = collection.find({"status": "pending"}).sort("created_at", -1).limit(100)
        results = []
        for doc in docs:
            results.append({
                "id": str(doc["_id"]),
                "username": doc.get("username", ""),
                "email": doc.get("email", ""),
                "status": doc.get("status", "pending"),
                "created_at": doc.get("created_at").isoformat() if doc.get("created_at") else None,
            })
        return Response({"count": len(results), "results": results})

    def patch(self, request, pk):
        from bson import ObjectId
        if not ObjectId.is_valid(pk):
            return Response({"detail": "Invalid request ID."}, status=400)
        decision = request.data.get("decision")
        if decision not in {"approve", "reject"}:
            return Response({"decision": ["Choose approve or reject."]}, status=400)
        pending = collections()["password_reset_requests"]
        record = pending.find_one({"_id": ObjectId(pk), "status": "pending"})
        if not record:
            return Response({"detail": "This request was already reviewed or does not exist."}, status=404)
        now = datetime.now(timezone.utc)
        if decision == "reject":
            pending.update_one({"_id": record["_id"], "status": "pending"}, {"$set": {"status": "rejected", "reviewed_at": now, "reviewed_by": request.user.username}})
            return Response({"detail": "Password reset request rejected."})
        expires = now + timedelta(hours=1)
        updated = pending.update_one(
            {"_id": record["_id"], "status": "pending"},
            {"$set": {
                "status": "approved",
                "reviewed_at": now,
                "reviewed_by": request.user.username,
                "approved_expires_at": expires,
            }},
        )
        if not updated.modified_count:
            return Response({"detail": "This request was already reviewed."}, status=409)
        return Response({"detail": "Request approved. The user can now create a new password on the password-reset page."})
