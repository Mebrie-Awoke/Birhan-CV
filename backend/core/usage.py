"""Server-enforced rolling 30-day Free plan allowances."""
from datetime import datetime, timedelta, timezone
from pymongo import ReturnDocument
from core.mongo import collections

FREE_LIMITS = {
    "resume_export": 1,
    "resume_analysis": 2,
    "job_match": 2,
    "cover_letter": 2,
}
WINDOW = timedelta(days=30)


def is_premium(user_id, now=None):
    now = now or datetime.now(timezone.utc)
    sub = collections()["subscriptions"].find_one({"user_id": str(user_id)})
    return bool(
        sub
        and sub.get("plan") == "premium"
        and sub.get("current_period_end")
        and sub["current_period_end"] > now
    )


def consume_free_allowance(user_id, feature, now=None):
    """Atomically consume one allowance; failed requests should call this only after success."""
    if feature not in FREE_LIMITS:
        raise ValueError("Unknown usage feature.")
    now = now or datetime.now(timezone.utc)
    user_id = str(user_id)
    if is_premium(user_id, now):
        return True, usage_status(user_id, now)[feature]
    usage = collections()["usage"]
    key = f"{user_id}:{feature}"
    cutoff = now - WINDOW

    usage.update_one(
        {"_id": key},
        {"$setOnInsert": {
            "user_id": user_id,
            "feature": feature,
            "used": 0,
            "window_started_at": now,
        }},
        upsert=True,
    )
    current = usage.find_one({"_id": key}) or {}
    started = current.get("window_started_at")
    if not started or started <= cutoff:
        reset_filter = {"_id": key}
        if started:
            reset_filter["window_started_at"] = started
        else:
            reset_filter["window_started_at"] = {"$exists": False}
        usage.update_one(
            reset_filter,
            {"$set": {"used": 0, "window_started_at": now}},
        )

    updated = usage.find_one_and_update(
        {"_id": key, "used": {"$lt": FREE_LIMITS[feature]}},
        {"$inc": {"used": 1}},
        return_document=ReturnDocument.AFTER,
    )
    if updated:
        return True, usage_status(user_id, now)[feature]
    return False, usage_status(user_id, now)[feature]


def usage_status(user_id, now=None):
    now = now or datetime.now(timezone.utc)
    premium = is_premium(user_id, now)
    docs = {
        doc["feature"]: doc
        for doc in collections()["usage"].find({"user_id": str(user_id)})
    }
    result = {}
    for feature, limit in FREE_LIMITS.items():
        doc = docs.get(feature, {})
        started = doc.get("window_started_at")
        used = int(doc.get("used", 0))
        expired = not started or started <= now - WINDOW
        if premium:
            result[feature] = {
                "limit": None, "used": used, "remaining": None,
                "resets_at": None, "unlimited": True,
            }
        elif expired:
            result[feature] = {
                "limit": limit, "used": 0, "remaining": limit,
                "resets_at": None, "unlimited": False,
            }
        else:
            result[feature] = {
                "limit": limit, "used": used,
                "remaining": max(0, limit - used),
                "resets_at": started + WINDOW,
                "unlimited": False,
            }
    return result


def check_free_allowance(user_id, feature, now=None):
    if feature not in FREE_LIMITS:
        raise ValueError("Unknown usage feature.")
    status = usage_status(user_id, now)[feature]
    return bool(status["unlimited"] or status["remaining"] > 0), status
