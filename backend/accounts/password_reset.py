"""Administrator-approved password recovery for MongoDB-backed accounts."""
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
import httpx
from django.contrib.auth.hashers import make_password
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from core.mongo import collections


def send_transactional_email(to, subject, html):
    api_key = os.getenv("RESEND_API_KEY", "").strip()
    sender = os.getenv("RESEND_FROM_EMAIL", "").strip()
    if not api_key or not sender:
        raise RuntimeError("Email delivery is not configured. Set RESEND_API_KEY and RESEND_FROM_EMAIL on the backend.")
    response = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"from": sender, "to": [to], "subject": subject, "html": html},
        timeout=12.0,
    )
    response.raise_for_status()


class PasswordResetRequestAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        if not email or len(email) > 254 or "@" not in email:
            return Response({"email": ["Enter a valid email address."]}, status=400)
        users = collections()["users"]
        user = users.find_one({"email_normalized": email, "is_active": True, "is_banned": {"$ne": True}})
        # Always return the same message so the endpoint does not disclose registered emails.
        if user:
            pending = collections()["password_reset_requests"]
            recent = pending.count_documents({"user_id": str(user["_id"]), "created_at": {"$gte": datetime.now(timezone.utc) - timedelta(hours=1)}})
            if recent >= 3:
                return Response({"detail": "A request was recently submitted. Please wait before trying again."}, status=429)
            now = datetime.now(timezone.utc)
            record = {
                "user_id": str(user["_id"]),
                "username": user.get("username", ""),
                "email": email,
                "status": "pending",
                "created_at": now,
            }
            result = pending.insert_one(record)
            admin_email = os.getenv("PASSWORD_RESET_ADMIN_EMAIL", "mebrieawoke941@gmail.com").strip()
            admin_url = os.getenv("FRONTEND_URL", "https://prospira-src.vercel.app").rstrip("/") + "/admin"
            safe_username = user.get("username", "User")
            html = (
                "<div style='font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#202733'>"
                "<h2>Password reset request</h2>"
                f"<p><b>Account:</b> {safe_username}</p><p><b>Email:</b> {email}</p>"
                f"<p><b>Request ID:</b> {result.inserted_id}</p>"
                f"<p>Review this request in the Prospira administrator dashboard:</p>"
                f"<p><a href='{admin_url}'>Open administrator dashboard</a></p>"
                "<p style='color:#687386;font-size:13px'>Do not approve unless the request is legitimate.</p></div>"
            )
            try:
                send_transactional_email(admin_email, "Prospira password reset approval required", html)
            except (RuntimeError, httpx.HTTPError) as exc:
                # Keep the public response identical for known and unknown emails.
                pending.update_one({"_id": result.inserted_id}, {"$set": {"notification_failed": True}})
        return Response({"detail": "If an active account matches that email, your request has been sent for administrator review."})


class PasswordResetConfirmAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        token = str(request.data.get("token", "")).strip()
        password = request.data.get("password", "")
        if not token or len(token) > 200:
            return Response({"detail": "This reset link is invalid or expired."}, status=400)
        if not isinstance(password, str) or len(password) < 8 or len(password) > 128:
            return Response({"password": ["Password must contain 8–128 characters."]}, status=400)
        if password.lower() in {"password", "password123", "12345678", "qwerty123"}:
            return Response({"password": ["Choose a less common password."]}, status=400)
        digest = hashlib.sha256(token.encode()).hexdigest()
        requests = collections()["password_reset_requests"]
        record = requests.find_one({"reset_token_hash": digest, "status": "approved", "reset_expires_at": {"$gt": datetime.now(timezone.utc)}})
        if not record:
            return Response({"detail": "This reset link is invalid or expired."}, status=400)
        from bson import ObjectId
        user_id = ObjectId(record["user_id"])
        users = collections()["users"]
        user = users.find_one({"_id": user_id, "is_active": True, "is_banned": {"$ne": True}})
        if not user:
            return Response({"detail": "This account is not available."}, status=400)
        now = datetime.now(timezone.utc)
        changed = requests.update_one({"_id": record["_id"], "status": "approved"}, {"$set": {"status": "completed", "completed_at": now}, "$unset": {"reset_token_hash": "", "reset_expires_at": ""}})
        if not changed.modified_count:
            return Response({"detail": "This reset link has already been used."}, status=400)
        users.update_one({"_id": user_id}, {"$set": {"password": make_password(password), "password_changed_at": now}, "$inc": {"token_version": 1}})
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
        raw_token = secrets.token_urlsafe(40)
        expires = now + timedelta(hours=1)
        updated = pending.update_one(
            {"_id": record["_id"], "status": "pending"},
            {"$set": {"status": "approved", "reviewed_at": now, "reviewed_by": request.user.username, "reset_token_hash": hashlib.sha256(raw_token.encode()).hexdigest(), "reset_expires_at": expires}},
        )
        if not updated.modified_count:
            return Response({"detail": "This request was already reviewed."}, status=409)
        frontend = os.getenv("FRONTEND_URL", "https://prospira-src.vercel.app").rstrip("/")
        reset_url = frontend + "/reset-password/" + quote(raw_token, safe="")
        html = (
            "<div style='font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#202733'>"
            "<h2>Your password reset was approved</h2>"
            "<p>The Prospira administrator approved your request. Use the secure link below to set a new password.</p>"
            f"<p><a href='{reset_url}' style='display:inline-block;padding:12px 18px;background:#263f60;color:white;text-decoration:none;border-radius:6px'>Set new password</a></p>"
            "<p style='color:#687386;font-size:13px'>This link expires in one hour and can only be used once. If you did not request this, ignore this email.</p></div>"
        )
        try:
            send_transactional_email(record["email"], "Your Prospira password reset is approved", html)
        except (RuntimeError, httpx.HTTPError):
            pending.update_one({"_id": record["_id"]}, {"$set": {"status": "pending"}, "$unset": {"reset_token_hash": "", "reset_expires_at": "", "reviewed_at": "", "reviewed_by": ""}})
            return Response({"detail": "Approval was not completed because the reset email could not be sent. Check email configuration and try again."}, status=503)
        return Response({"detail": "Request approved. A secure password reset link has been emailed to the user."})
