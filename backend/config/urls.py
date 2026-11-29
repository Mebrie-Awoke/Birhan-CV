from django.http import JsonResponse
from django.urls import include,path
from django.views.decorators.http import require_safe
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from bson import ObjectId
from django.contrib.auth.hashers import check_password,make_password
from rest_framework_simplejwt.tokens import RefreshToken
from core.mongo import ping,collections,ensure_indexes,feature_enabled
from core.principals import MongoUser
from core.tokens import issue_tokens
from resumes.views import ResumePhotoFileAPIView
from core.admin_api import AdminOverviewAPIView,AdminCollectionAPIView,AdminUserBanAPIView,AdminUserWorkAPIView
from billing.views import PaymentProofView
import re
import os
import secrets
import httpx

@require_safe
def health_check(request):
    try:ping()
    except Exception:return JsonResponse({"status":"unavailable","database":"unreachable"},status=503)
    return JsonResponse({"status":"ok","service":"Birhan API","database":"mongodb"})

class RegisterView(APIView):
    permission_classes=[AllowAny];authentication_classes=[]
    def post(self,request):
        if not feature_enabled("registration_enabled", True):
            return Response({"detail": "New account registration is temporarily disabled."}, status=503)
        username=str(request.data.get("username","")).strip()
        email=str(request.data.get("email","")).strip().lower()
        password=request.data.get("password","")
        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,30}",username):return Response({"username":["Use 3–30 letters, numbers, dots, underscores or hyphens."]},status=400)
        if not email or len(email)>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):return Response({"email":["Enter a valid email address."]},status=400)
        if not isinstance(password,str) or len(password)<8 or len(password)>128:return Response({"password":["Password must contain 8–128 characters."]},status=400)
        if password.lower() in {"password","password123","12345678","qwerty123"}:return Response({"password":["Choose a less common password."]},status=400)
        ensure_indexes()
        doc={"username":username,"username_normalized":username.casefold(),"email":email,"email_normalized":email,"first_name":"","last_name":"","password":make_password(password),"token_version":0,"is_active":True,"is_banned":False,"is_staff":False,"is_superuser":False}
        try:r=collections()["users"].insert_one(doc)
        except Exception as exc:
            if getattr(exc,"code",None)==11000:
                existing=collections()["users"].find_one({"$or":[{"username_normalized":username.casefold()},{"email_normalized":email}]})
                field="username" if existing and existing.get("username_normalized")==username.casefold() else "email"
                return Response({field:["This value is already registered."]},status=409)
            raise
        return Response({"id":str(r.inserted_id),"username":username,"email":email},status=201)

class TokenView(APIView):
    permission_classes=[AllowAny];authentication_classes=[]
    def post(self,request):
        identity=str(request.data.get("username","")).strip().casefold();password=request.data.get("password","")
        if not isinstance(password,str):password=""
        users=collections()["users"]
        active_filter={"is_active":{"$ne":False},"is_banned":{"$ne":True}}
        doc=users.find_one({"$and":[{"$or":[
            {"username_normalized":identity},{"email_normalized":identity}
        ]},active_filter]})
        # Older MongoDB accounts may not have the normalized lookup fields.
        # Preserve sign-in for those accounts using case-insensitive exact matches.
        if not doc and identity:
            escaped=re.escape(identity)
            doc=users.find_one({"$and":[{"$or":[
                {"username":{"$regex":f"^{escaped}$","$options":"i"}},
                {"email":{"$regex":f"^{escaped}$","$options":"i"}}
            ]},active_filter]})
        if not doc or not check_password(password,doc.get("password","")):return Response({"detail":"No active account found with the supplied credentials."},status=401)
        return Response({**issue_tokens(MongoUser(doc)),"username":doc.get("username",""),"first_name":doc.get("first_name",""),"last_name":doc.get("last_name",""),"is_staff":bool(doc.get("is_staff",False)),"is_superuser":bool(doc.get("is_superuser",False))})


class GoogleAuthView(APIView):
    """Verify a Google ID token and create or sign in to a MongoDB user."""
    permission_classes=[AllowAny];authentication_classes=[]
    def post(self,request):
        credential=request.data.get("credential","")
        client_id=os.getenv("GOOGLE_CLIENT_ID","").strip()
        if not client_id:
            return Response({"detail":"Google sign-in is not configured."},status=503)
        if not isinstance(credential,str) or not credential:
            return Response({"detail":"Google credential is required."},status=400)
        try:
            response=httpx.get("https://oauth2.googleapis.com/tokeninfo",params={"id_token":credential},timeout=8.0)
            response.raise_for_status()
            claims=response.json()
        except (httpx.HTTPError,ValueError):
            return Response({"detail":"Google sign-in could not be verified. Please try again."},status=401)
        email=str(claims.get("email","")).strip().lower()
        if claims.get("aud")!=client_id or claims.get("email_verified") not in (True,"true") or not email:
            return Response({"detail":"Google account verification failed."},status=401)
        ensure_indexes()
        users=collections()["users"]
        doc=users.find_one({"email_normalized":email})
        if doc:
            if not doc.get("is_active",True) or doc.get("is_banned",False):
                return Response({"detail":"This account is currently unavailable."},status=403)
        else:
            if not feature_enabled("registration_enabled", True):
                return Response({"detail":"New account registration is temporarily disabled."},status=503)
            base=re.sub(r"[^a-z0-9_.-]","",email.split("@",1)[0].lower())[:22] or "user"
            username=base
            while users.find_one({"username_normalized":username.casefold()}):
                username=f"{base}-{secrets.token_hex(3)}"
            name=str(claims.get("name","")).strip().split(" ",1)
            doc={"username":username,"username_normalized":username.casefold(),"email":email,
                 "email_normalized":email,"first_name":name[0] if name else "",
                 "last_name":name[1] if len(name)>1 else "","password":make_password(None),
                 "token_version":0,"is_active":True,"is_banned":False,
                 "is_staff":False,"is_superuser":False}
            try:
                result=users.insert_one(doc);doc["_id"]=result.inserted_id
            except Exception:
                doc=users.find_one({"email_normalized":email})
                if not doc: raise
        return Response({**issue_tokens(MongoUser(doc)),"username":doc.get("username",""),"first_name":doc.get("first_name",""),"last_name":doc.get("last_name","")})

class RefreshTokenView(APIView):
    permission_classes=[AllowAny];authentication_classes=[]
    def post(self,request):
        try:
            token=RefreshToken(str(request.data.get("refresh","")));uid=str(token["user_id"])
            if not ObjectId.is_valid(uid):raise ValueError("invalid id")
            doc=collections()["users"].find_one({"_id":ObjectId(uid),"is_active":{"$ne":False},"is_banned":{"$ne":True}})
            if not doc or int(token.get("token_version",0))!=int(doc.get("token_version",0)):raise ValueError("stale token")
            return Response(issue_tokens(MongoUser(doc)))
        except Exception:return Response({"detail":"Refresh token is invalid or expired."},status=401)

urlpatterns=[
 path("",health_check,name="root-health-check"),
 path("api/health/",health_check,name="health-check"),
 path("api/register/",RegisterView.as_view(),name="register"),
 path("api/token/",TokenView.as_view(),name="token_obtain_pair"),
 path("api/auth/google/",GoogleAuthView.as_view(),name="google-auth"),
 path("api/token/refresh/",RefreshTokenView.as_view(),name="token_refresh"),
 path("api/resume-photo/<str:token>/",ResumePhotoFileAPIView.as_view(),name="resume-photo-file"),
 path("api/admin/overview/",AdminOverviewAPIView.as_view(),name="admin-overview"),
 path("api/admin/<str:section>/",AdminCollectionAPIView.as_view(),name="admin-collection"),
 path("api/admin/payments/<str:pk>/proof/",PaymentProofView.as_view(),name="admin-payment-proof"),
 path("api/admin/users/<str:pk>/ban/",AdminUserBanAPIView.as_view(),name="admin-user-ban"),
 path("api/admin/users/<str:pk>/work/",AdminUserWorkAPIView.as_view(),name="admin-user-work"),
 path("api/admin/<str:section>/<str:pk>/",AdminCollectionAPIView.as_view(),name="admin-record"),
 path("api/",include("resumes.urls")),
 path("api/account/",include("accounts.urls")),
 path("api/analyzer/",include("analyzer.urls")),
 path("api/billing/",include("billing.urls")),
]
