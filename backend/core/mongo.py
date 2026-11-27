"""MongoDB Atlas connection and collection/index management."""
import os
from functools import lru_cache
from django.core.exceptions import ImproperlyConfigured
from pymongo import MongoClient,ASCENDING,DESCENDING

@lru_cache(maxsize=1)
def get_client():
    uri=os.getenv("MONGODB_URI","").strip()
    if not uri: raise ImproperlyConfigured("MONGODB_URI is required. Configure your MongoDB Atlas connection string.")
    return MongoClient(uri,appname="Prospira",serverSelectionTimeoutMS=8000,connectTimeoutMS=8000,socketTimeoutMS=20000,maxPoolSize=int(os.getenv("MONGODB_MAX_POOL_SIZE","50")),minPoolSize=int(os.getenv("MONGODB_MIN_POOL_SIZE","0")),retryWrites=True,tz_aware=True)

def get_db():
    name=os.getenv("MONGODB_DATABASE","prospira").strip()
    if not name: raise ImproperlyConfigured("MONGODB_DATABASE cannot be empty.")
    return get_client()[name]

def collections():
    db=get_db()
    return {"users":db.users,"resumes":db.resumes,"analyses":db.resume_analyses,"cover_letters":db.cover_letters,"subscriptions":db.subscriptions,"payments":db.payment_transactions,"audit_logs":db.audit_logs,"system_settings":db.system_settings,"usage":db.usage,"password_reset_requests":db.password_reset_requests}

def ensure_indexes():
    c=collections()
    c["users"].create_index([("email_normalized",ASCENDING)],unique=True,name="users_email_unique")
    c["users"].create_index([("username_normalized",ASCENDING)],unique=True,name="users_username_unique")
    c["resumes"].create_index([("user_id",ASCENDING),("updated_at",DESCENDING)],name="resumes_owner_updated")
    c["analyses"].create_index([("user_id",ASCENDING),("created_at",DESCENDING)],name="analyses_owner_created")
    c["cover_letters"].create_index([("user_id",ASCENDING),("updated_at",DESCENDING)],name="letters_owner_updated")
    c["subscriptions"].create_index([("user_id",ASCENDING)],unique=True,name="subscriptions_user_unique")
    c["payments"].create_index([("tx_ref",ASCENDING)],unique=True,name="payments_tx_ref_unique")
    c["payments"].create_index([("user_id",ASCENDING),("created_at",DESCENDING)],name="payments_owner_created")
    c["payments"].create_index([("transaction_reference_normalized",ASCENDING)],unique=True,sparse=True,name="payments_manual_reference_unique")
    c["usage"].create_index([("user_id",ASCENDING),("feature",ASCENDING)],unique=True,name="usage_owner_feature_unique")
    c["password_reset_requests"].create_index([("user_id",ASCENDING),("created_at",DESCENDING)],name="password_reset_owner_created")
    c["password_reset_requests"].create_index([("reset_token_hash",ASCENDING)],sparse=True,name="password_reset_token_hash")

def ping():
    get_client().admin.command("ping")
    ensure_indexes()
    return True

def feature_enabled(name, default=True):
    """Read a platform feature flag; defaults preserve normal operation."""
    doc = collections()["system_settings"].find_one({"_id": "platform"}, {name: 1})
    return bool(doc.get(name, default)) if doc else default
