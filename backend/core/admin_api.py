"""Privileged administration API for the Prospira control plane."""
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from core.mongo import collections


def _clean(doc):
    if not doc:
        return None
    result = {}
    for key, value in doc.items():
        if key in {"password", "profile_photo_data", "proof_data"}:
            continue
        if key == "_id":
            result["id"] = str(value)
        elif isinstance(value, ObjectId):
            result[key] = str(value)
        elif isinstance(value, datetime):
            result[key] = value.isoformat()
        elif isinstance(value, bytes):
            continue
        else:
            result[key] = value
    if "proof_data" in doc:
        result["proof_available"] = bool(doc.get("proof_data"))
    return result


def _audit(actor, action, target_type, target_id, metadata=None):
    collections()["audit_logs"].insert_one({
        "actor_id": actor.id,
        "actor_username": actor.username,
        "action": action,
        "target_type": target_type,
        "target_id": str(target_id),
        "metadata": metadata or {},
        "created_at": datetime.now(timezone.utc),
    })


class AdminOverviewAPIView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        c = collections()
        return Response({
            "users": c["users"].count_documents({}),
            "active_users": c["users"].count_documents({"is_active": True}),
            "administrators": c["users"].count_documents({"is_staff": True}),
            "resumes": c["resumes"].count_documents({}),
            "analyses": c["analyses"].count_documents({}),
            "cover_letters": c["cover_letters"].count_documents({}),
            "subscriptions": c["subscriptions"].count_documents({}),
            "premium_subscriptions": c["subscriptions"].count_documents({"plan": "premium"}),
            "payments": c["payments"].count_documents({}),
            "successful_payments": c["payments"].count_documents({"status": {"$in": ["success", "approved"]}}),
            "pending_payments": c["payments"].count_documents({"status": "pending"}),
        })


class AdminCollectionAPIView(APIView):
    """List and safely manage records in a named, allow-listed collection."""
    permission_classes = [IsAdminUser]
    COLLECTIONS = {
        "users": "users",
        "resumes": "resumes",
        "analyses": "analyses",
        "cover-letters": "cover_letters",
        "subscriptions": "subscriptions",
        "payments": "payments",
        "audit-logs": "audit_logs",
        "settings": "system_settings",
    }

    def get(self, request, section):
        name = self.COLLECTIONS.get(section)
        if not name:
            return Response({"detail": "Unknown administration section."}, status=404)
        try:
            limit = min(max(int(request.query_params.get("limit", 50)), 1), 100)
            skip = max(int(request.query_params.get("offset", 0)), 0)
        except ValueError:
            return Response({"detail": "Invalid pagination."}, status=400)
        query = {}
        if section == "users":
            query = {}
        if section == "settings":
            doc = collections()[name].find_one({"_id": "platform"})
            return Response({"count": 1 if doc else 0, "results": [_clean(doc)] if doc else [], "limit": limit, "offset": skip})
        docs = list(collections()[name].find(query).sort("_id", -1).skip(skip).limit(limit))
        results = [_clean(doc) for doc in docs]
        if section == "subscriptions":
            user_ids = {
                str(doc.get("user_id"))
                for doc in docs
                if doc.get("user_id") and ObjectId.is_valid(str(doc.get("user_id")))
            }
            user_docs = collections()["users"].find(
                {"_id": {"$in": [ObjectId(user_id) for user_id in user_ids]}}
            ) if user_ids else []
            users_by_id = {str(user["_id"]): user for user in user_docs}
            for record in results:
                user = users_by_id.get(str(record.get("user_id")), {})
                first_name = str(user.get("first_name", "")).strip()
                last_name = str(user.get("last_name", "")).strip()
                record["full_name"] = " ".join(part for part in (first_name, last_name) if part)
                record["username"] = user.get("username", "")
                record["email"] = user.get("email", "")
        return Response({
            "count": collections()[name].count_documents(query),
            "results": results,
            "limit": limit,
            "offset": skip,
        })

    def patch(self, request, section, pk=None):
        if section == "payments" and pk and ObjectId.is_valid(pk):
            payment_id = ObjectId(pk)
            payment = collections()["payments"].find_one({"_id": payment_id, "method": {"$in": ["telebirr", "cbe"]}})
            if not payment: return Response({"detail": "Manual payment request not found."}, status=404)
            if payment.get("status") != "pending": return Response({"detail": "This payment has already been reviewed."}, status=409)
            decision = request.data.get("decision")
            note = str(request.data.get("admin_note", "")).strip()[:500]
            if decision not in {"approve", "reject"}: return Response({"decision": ["Choose approve or reject."]}, status=400)
            if decision == "reject" and not note: return Response({"admin_note": ["Provide a reason when rejecting a payment."]}, status=400)
            now = datetime.now(timezone.utc)
            new_status = "approved" if decision == "approve" else "rejected"
            # Keep the payment record for history/auditing, but permanently remove the
            # uploaded screenshot as soon as an administrator makes a decision.
            changed = collections()["payments"].update_one(
                {"_id": payment_id, "status": "pending"},
                {
                    "$set": {
                        "status": new_status,
                        "admin_note": note,
                        "reviewed_at": now,
                        "reviewed_by": request.user.id,
                        "reviewed_by_username": request.user.username,
                    },
                    "$unset": {"proof_data": "", "proof_content_type": ""},
                },
            )
            if not changed.modified_count: return Response({"detail": "This payment was already reviewed by another administrator."}, status=409)
            if decision == "approve":
                subscriptions = collections()["subscriptions"]
                current = subscriptions.find_one({"user_id": payment["user_id"]})
                end = current.get("current_period_end") if current and current.get("plan") == "premium" else None
                start = max(now, end) if end and end > now else now
                subscriptions.update_one({"user_id": payment["user_id"]}, {"$set": {"plan": "premium", "current_period_start": start, "current_period_end": start + timedelta(days=30), "updated_at": now, "last_payment_id": str(payment_id)}}, upsert=True)
                collections()["usage"].update_many({"user_id": payment["user_id"]}, {"$set": {"used": 0, "window_started_at": start}})
            _audit(request.user, "payment." + new_status, "payments", payment_id, {"user_id": payment["user_id"], "amount": payment.get("amount"), "method": payment.get("method"), "transaction_reference": payment.get("transaction_reference"), "admin_note": note})
            return Response(_clean(collections()["payments"].find_one({"_id": payment_id})))
        if section == "settings":
            allowed = {"maintenance_mode", "registration_enabled", "ai_enabled"}
            text_fields = {"telebirr_account_name": 120, "telebirr_account_number": 80, "cbe_account_name": 120, "cbe_account_number": 80, "cbe_branch": 120}
            changes = {key: bool(value) for key, value in request.data.items() if key in allowed}
            for key, maximum in text_fields.items():
                if key in request.data:
                    value = str(request.data[key]).strip()
                    if len(value) > maximum:
                        return Response({key: ["Account field is too long."]}, status=400)
                    changes[key] = value
            if not changes:
                return Response({"detail": "No supported settings supplied."}, status=400)
            c = collections()["system_settings"]
            c.update_one({"_id": "platform"}, {"$set": {**changes, "updated_at": datetime.now(timezone.utc)}}, upsert=True)
            _audit(request.user, "settings.updated", "system_settings", "platform", changes)
            return Response(_clean(c.find_one({"_id": "platform"})))
        if section == "subscriptions" and pk and ObjectId.is_valid(pk):
            target_id = ObjectId(pk)
            target = collections()["subscriptions"].find_one({"_id": target_id})
            if not target:
                return Response({"detail": "Subscription not found."}, status=404)
            plan = request.data.get("plan")
            if plan not in {"free", "premium"}:
                return Response({"plan": ["Choose free or premium."]}, status=400)
            now = datetime.now(timezone.utc)
            changes = {"plan": plan, "updated_at": now}
            if plan == "free":
                changes["current_period_end"] = now
            collections()["subscriptions"].update_one({"_id": target_id}, {"$set": changes})
            _audit(request.user, "subscription.updated", "subscriptions", target_id, changes)
            return Response(_clean(collections()["subscriptions"].find_one({"_id": target_id})))
        if section != "users" or not pk or not ObjectId.is_valid(pk):
            return Response({"detail": "Unsupported administration action."}, status=400)
        target_id = ObjectId(pk)
        target = collections()["users"].find_one({"_id": target_id})
        if not target:
            return Response({"detail": "User not found."}, status=404)
        changes = {}
        if "is_active" in request.data:
            changes["is_active"] = bool(request.data["is_active"])
        if "is_staff" in request.data:
            if not request.user.is_superuser:
                return Response({"detail": "Only a superuser can grant or revoke administrator access."}, status=403)
            changes["is_staff"] = bool(request.data["is_staff"])
        if "is_superuser" in request.data:
            # Superuser elevation is deliberately not exposed through this endpoint.
            return Response({"detail": "Superuser privileges require the secure CLI command."}, status=403)
        if target.get("is_superuser") and not request.user.is_superuser:
            return Response({"detail": "Only a superuser can modify another superuser."}, status=403)
        if target_id == ObjectId(request.user.id) and changes.get("is_staff") is False:
            return Response({"detail": "You cannot remove your own administrator access."}, status=400)
        if not changes:
            return Response({"detail": "No supported user fields supplied."}, status=400)
        if changes.get("is_active") is False or changes.get("is_staff") is False:
            changes["token_version"] = int(target.get("token_version", 0)) + 1
        changes["updated_at"] = datetime.now(timezone.utc)
        collections()["users"].update_one({"_id": target_id}, {"$set": changes})
        _audit(request.user, "user.updated", "users", target_id, changes)
        return Response(_clean(collections()["users"].find_one({"_id": target_id})))

    def delete(self, request, section, pk=None):
        if not pk or not ObjectId.is_valid(pk):
            return Response({"detail": "A valid record ID is required."}, status=400)
        if section not in {"resumes", "analyses", "cover-letters"}:
            return Response({"detail": "This record type cannot be deleted here."}, status=403)
        name = self.COLLECTIONS[section]
        result = collections()[name].delete_one({"_id": ObjectId(pk)})
        if not result.deleted_count:
            return Response({"detail": "Record not found."}, status=404)
        _audit(request.user, f"{section}.deleted", section, pk)
        return Response(status=204)


class AdminUserBanAPIView(APIView):
    """Ban or unban a registered account and revoke all existing sessions."""
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        if not ObjectId.is_valid(pk):
            return Response({"detail": "Invalid user ID."}, status=400)
        target_id = ObjectId(pk)
        users = collections()["users"]
        target = users.find_one({"_id": target_id})
        if not target:
            return Response({"detail": "User not found."}, status=404)
        banned = request.data.get("banned")
        if not isinstance(banned, bool):
            return Response({"banned": ["Provide true or false."]}, status=400)
        if target_id == ObjectId(request.user.id):
            return Response({"detail": "You cannot ban your own administrator account."}, status=400)
        if target.get("is_superuser") and not request.user.is_superuser:
            return Response({"detail": "Only a superuser can ban another superuser."}, status=403)
        reason = str(request.data.get("reason", "")).strip()[:500]
        now = datetime.now(timezone.utc)
        update = {"$set": {"is_banned": banned, "updated_at": now, "token_version": int(target.get("token_version", 0)) + 1}}
        if banned:
            update["$set"].update({"ban_reason": reason, "banned_at": now, "banned_by": request.user.id})
        else:
            update["$unset"] = {"ban_reason": "", "banned_at": "", "banned_by": ""}
        users.update_one({"_id": target_id}, update)
        _audit(request.user, "user.banned" if banned else "user.unbanned", "users", target_id, {"reason": reason})
        return Response(_clean(users.find_one({"_id": target_id})))


class AdminUserWorkAPIView(APIView):
    """Delete generated work while preserving the account and billing history."""
    permission_classes = [IsAdminUser]

    def delete(self, request, pk):
        if not ObjectId.is_valid(pk):
            return Response({"detail": "Invalid user ID."}, status=400)
        user_id = str(ObjectId(pk))
        if not collections()["users"].find_one({"_id": ObjectId(pk)}):
            return Response({"detail": "User not found."}, status=404)
        c = collections()
        deleted = {
            "resumes": c["resumes"].delete_many({"user_id": user_id}).deleted_count,
            "analyses": c["analyses"].delete_many({"user_id": user_id}).deleted_count,
            "cover_letters": c["cover_letters"].delete_many({"user_id": user_id}).deleted_count,
        }
        _audit(request.user, "user.work_deleted", "users", user_id, deleted)
        return Response({"user_id": user_id, "deleted": deleted})
