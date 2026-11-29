from bson import ObjectId
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken
from .mongo import collections
from .principals import MongoUser
class MongoJWTAuthentication(BaseAuthentication):
    def authenticate(self,request):
        header=request.META.get("HTTP_AUTHORIZATION","").strip()
        if not header:return None
        parts=header.split()
        if len(parts)!=2 or parts[0].lower()!="bearer":raise AuthenticationFailed("Use a Bearer access token.")
        try:
            token=AccessToken(parts[1]);uid=str(token["user_id"])
            if not ObjectId.is_valid(uid):raise ValueError("invalid id")
            doc=collections()["users"].find_one({"_id":ObjectId(uid),"is_active":{"$ne":False},"is_banned":{"$ne":True}})
            if not doc:raise AuthenticationFailed("The account for this token no longer exists.")
            user=MongoUser(doc)
            if int(token.get("token_version",0))!=user.token_version:raise AuthenticationFailed("This session has expired. Sign in again.")
        except (TokenError,KeyError,ValueError) as exc:raise AuthenticationFailed("Invalid or expired authentication token.") from exc
        return user,token
    def authenticate_header(self,request):return "Bearer"
