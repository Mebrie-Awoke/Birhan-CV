import os
from pathlib import Path
from datetime import timedelta
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv
BASE_DIR=Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR.parent/".env");load_dotenv(BASE_DIR/"analyzer"/".env")
DEBUG=os.getenv("DJANGO_DEBUG","False").lower() in {"1","true","yes","on"}
SECRET_KEY=os.getenv("DJANGO_SECRET_KEY","")
if not SECRET_KEY:
    if not DEBUG:raise ImproperlyConfigured("DJANGO_SECRET_KEY is required in production.")
    SECRET_KEY="local-development-only-not-for-production"
if not os.getenv("MONGODB_URI","").strip() and not DEBUG:raise ImproperlyConfigured("MONGODB_URI is required.")
ALLOWED_HOSTS=[x.strip() for x in os.getenv("DJANGO_ALLOWED_HOSTS","localhost,127.0.0.1,.onrender.com").split(",") if x.strip()]
if DEBUG:ALLOWED_HOSTS += ["localhost","127.0.0.1","[::1]"]
ROOT_URLCONF="config.urls";WSGI_APPLICATION="config.wsgi.application"
# auth/contenttypes are installed because SimpleJWT imports Django's auth base classes.
# Product identity/password records are still exclusively stored in MongoDB.
INSTALLED_APPS=["django.contrib.auth","django.contrib.contenttypes","django.contrib.staticfiles","rest_framework","corsheaders","core"]
MIDDLEWARE=["corsheaders.middleware.CorsMiddleware","django.middleware.security.SecurityMiddleware","whitenoise.middleware.WhiteNoiseMiddleware","django.middleware.common.CommonMiddleware","django.middleware.clickjacking.XFrameOptionsMiddleware"]
# Ephemeral SQLite alias only for Django internals/tests; no product data is stored here.
DATABASES={"default":{"ENGINE":"django.db.backends.sqlite3","NAME":":memory:"}}
DEFAULT_AUTO_FIELD="django.db.models.BigAutoField"
configured_cors_origins = [x.strip().rstrip("/") for x in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",") if x.strip()]
# Keep the current and previous Birhan production domains allowed during the domain transition.
trusted_frontend_origins = [
    "https://birhancv.vercel.app",
    "https://birhanhq.vercel.app",
    "https://prospira-src.vercel.app",
]
CORS_ALLOWED_ORIGINS = list(dict.fromkeys(configured_cors_origins + trusted_frontend_origins))
SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO","https")
SECURE_SSL_REDIRECT=not DEBUG;SESSION_COOKIE_SECURE=not DEBUG;CSRF_COOKIE_SECURE=not DEBUG
if not DEBUG:SECURE_HSTS_SECONDS=31536000;SECURE_HSTS_INCLUDE_SUBDOMAINS=True;SECURE_HSTS_PRELOAD=True
LANGUAGE_CODE="en-us";TIME_ZONE="UTC";USE_I18N=True;USE_TZ=True
STATIC_URL="/static/";STATIC_ROOT=BASE_DIR/"staticfiles";MEDIA_URL="/media/";MEDIA_ROOT=BASE_DIR/"media"
DATA_UPLOAD_MAX_MEMORY_SIZE=6*1024*1024
GOOGLE_CLIENT_ID=os.getenv("GOOGLE_CLIENT_ID","").strip()
GROQ_API_KEY=os.getenv("GROQ_API_KEY","");GROQ_MODEL=os.getenv("GROQ_MODEL","openai/gpt-oss-120b")
REST_FRAMEWORK={
 "DEFAULT_PERMISSION_CLASSES":["rest_framework.permissions.IsAuthenticated"],
 "DEFAULT_AUTHENTICATION_CLASSES":["core.authentication.MongoJWTAuthentication"],
 "DEFAULT_THROTTLE_CLASSES":["rest_framework.throttling.AnonRateThrottle","rest_framework.throttling.UserRateThrottle"],
 "DEFAULT_THROTTLE_RATES":{"anon":"30/hour","user":"300/hour","analyzer":"10/hour"},
 "DEFAULT_RENDERER_CLASSES":["rest_framework.renderers.JSONRenderer"],
}
SIMPLE_JWT={"ACCESS_TOKEN_LIFETIME":timedelta(minutes=20),"REFRESH_TOKEN_LIFETIME":timedelta(days=7),"AUTH_HEADER_TYPES":("Bearer",)}
PASSWORD_HASHERS=["django.contrib.auth.hashers.PBKDF2PasswordHasher"]
