from bson import ObjectId
from datetime import datetime,timezone
from django.contrib.auth.hashers import make_password
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from core.mongo import collections
from .serializers import UserProfileSerializer,PasswordChangeSerializer
class UserProfileAPIView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request):
        u=request.user
        return Response({"username":u.username,"email":u.email,"first_name":u.first_name,"last_name":u.last_name,"is_staff":u.is_staff,"is_superuser":u.is_superuser})
    def patch(self,request):
        s=UserProfileSerializer(data=request.data,partial=True);s.is_valid(raise_exception=True);update=dict(s.validated_data)
        if "email" in update:
            update["email"]=update["email"].strip().lower();update["email_normalized"]=update["email"]
            if collections()["users"].find_one({"email_normalized":update["email"],"_id":{"$ne":ObjectId(request.user.id)}}):return Response({"email":["This email is already in use."]},status=400)
        collections()["users"].update_one({"_id":ObjectId(request.user.id)},{"$set":update})
        doc=collections()["users"].find_one({"_id":ObjectId(request.user.id)})
        return Response({"username":doc["username"],"email":doc["email"],"first_name":doc.get("first_name",""),"last_name":doc.get("last_name","")})
class PasswordChangeAPIView(APIView):
    permission_classes=[IsAuthenticated]
    def post(self,request):
        s=PasswordChangeSerializer(data=request.data);s.is_valid(raise_exception=True)
        if not request.user.check_password(s.validated_data["current_password"]):return Response({"current_password":["Your current password is incorrect."]},status=400)
        new=s.validated_data["new_password"]
        if len(new)<8 or new.lower() in {"password123","12345678","qwerty123"}:return Response({"new_password":["Choose a stronger password."]},status=400)
        collections()["users"].update_one({"_id":ObjectId(request.user.id)},{"$set":{"password":make_password(new),"password_changed_at":datetime.now(timezone.utc)},"$inc":{"token_version":1}})
        return Response({"detail":"Your password has been updated. Please sign in again on your other devices."})
