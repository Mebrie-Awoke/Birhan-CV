from datetime import datetime,timezone
from io import BytesIO
import hashlib
from types import SimpleNamespace
from bson import ObjectId
from django.core import signing
from django.http import HttpResponse
from rest_framework import serializers
from rest_framework.parsers import FormParser,MultiPartParser
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from core.mongo import collections
from core.usage import consume_free_allowance, is_premium
from .serializers import ResumeSerializer

def _oid(value):
    return ObjectId(value) if ObjectId.is_valid(str(value)) else None

def _output(doc,request=None):
    data={k:v for k,v in doc.items() if k not in ("_id","user_id","profile_photo_data","profile_photo_content_type","profile_photo_name")}
    data["id"]=str(doc["_id"])
    if doc.get("profile_photo_data"):
        token=signing.dumps({"resume_id":data["id"],"photo_hash":hashlib.sha256(doc.get("profile_photo_name","").encode()).hexdigest()},salt="prospira.resume-photo")
        url="/api/resume-photo/"+token+"/";data["profile_photo_url"]=request.build_absolute_uri(url) if request else url
    else:data["profile_photo_url"]=""
    return data

class ResumeListCreateAPIView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request):
        docs=collections()["resumes"].find({"user_id":request.user.id}).sort("updated_at",-1).limit(100)
        return Response([_output(d,request) for d in docs])
    def post(self,request):
        s=ResumeSerializer(data=request.data);s.is_valid(raise_exception=True)
        template=s.validated_data.get("template_identifier", "classic")
        premium_templates={"executive","technical","academic","creative","modern-serif","midnight","editorial","signature"}
        if template in premium_templates and not is_premium(request.user.id):
            return Response({"detail":"This resume design is available with Prospira Premium."},status=403)
        now=datetime.now(timezone.utc)
        defaults={"template_identifier":"classic","phone":"","location":"","professional_title":"","links":[],"professional_summary":"","education":"","experience":"","skills":"","education_entries":[],"experience_entries":[],"skills_list":[],"projects":[],"certifications":[],"languages":[]}
        defaults.update(s.validated_data)
        defaults["resume_title"]=defaults.get("resume_title") or f'{defaults["full_name"]} Resume'
        defaults.update({"user_id":request.user.id,"created_at":now,"updated_at":now})
        r=collections()["resumes"].insert_one(defaults);defaults["_id"]=r.inserted_id
        return Response(_output(defaults,request),status=201)

class ResumeDetailAPIView(APIView):
    permission_classes=[IsAuthenticated]
    def _get(self,request,pk):
        oid=_oid(pk)
        return collections()["resumes"].find_one({"_id":oid,"user_id":request.user.id}) if oid else None
    def get(self,request,pk):
        d=self._get(request,pk);return Response(_output(d,request)) if d else Response({"detail":"Not found."},status=404)
    def patch(self,request,pk):
        d=self._get(request,pk)
        if not d:return Response({"detail":"Not found."},status=404)
        s=ResumeSerializer(data=request.data,partial=True);s.is_valid(raise_exception=True)
        update=dict(s.validated_data)
        premium_templates={"executive","technical","academic","creative","modern-serif","midnight","editorial","signature"}
        requested_template=update.get("template_identifier",d.get("template_identifier","classic"))
        if requested_template in premium_templates and requested_template != d.get("template_identifier") and not is_premium(request.user.id):
            return Response({"detail":"This resume design is available with Prospira Premium."},status=403)
        update["updated_at"]=datetime.now(timezone.utc)
        collections()["resumes"].update_one({"_id":d["_id"],"user_id":request.user.id},{"$set":update})
        return Response(_output(collections()["resumes"].find_one({"_id":d["_id"]}),request))
    def put(self,request,pk):return self.patch(request,pk)
    def delete(self,request,pk):
        d=self._get(request,pk)
        if not d:return Response({"detail":"Not found."},status=404)
        collections()["resumes"].delete_one({"_id":d["_id"]});return Response(status=204)

class ResumePhotoSerializer(serializers.Serializer):
    photo=serializers.ImageField()
    def validate_photo(self,photo):
        if photo.size>5*1024*1024:raise serializers.ValidationError("Profile photos must be 5 MB or smaller.")
        return photo

class ResumePhotoAPIView(APIView):
    permission_classes=[IsAuthenticated];parser_classes=[MultiPartParser,FormParser]
    def post(self,request,pk):
        oid=_oid(pk);d=collections()["resumes"].find_one({"_id":oid,"user_id":request.user.id}) if oid else None
        if not d:return Response({"detail":"Not found."},status=404)
        s=ResumePhotoSerializer(data=request.data);s.is_valid(raise_exception=True);f=s.validated_data["photo"]
        collections()["resumes"].update_one({"_id":oid},{"$set":{"profile_photo_data":f.read(),"profile_photo_content_type":f.content_type,"profile_photo_name":f.name,"updated_at":datetime.now(timezone.utc)}})
        return Response(_output(collections()["resumes"].find_one({"_id":oid}),request))
    def delete(self,request,pk):
        oid=_oid(pk);d=collections()["resumes"].find_one({"_id":oid,"user_id":request.user.id}) if oid else None
        if not d:return Response({"detail":"Not found."},status=404)
        collections()["resumes"].update_one({"_id":oid},{"$unset":{"profile_photo_data":"","profile_photo_content_type":"","profile_photo_name":""},"$set":{"updated_at":datetime.now(timezone.utc)}})
        return Response(_output(collections()["resumes"].find_one({"_id":oid}),request))

class ResumePDFAPIView(APIView):
    permission_classes=[IsAuthenticated]
    # The rolling free-plan allowance below is the authoritative export limit.
    # Do not let DRF's generic per-hour throttle mask its actionable response.
    throttle_classes=[]
    def get(self,request,pk):
        oid=_oid(pk);doc=collections()["resumes"].find_one({"_id":oid,"user_id":request.user.id}) if oid else None
        if not doc:return Response({"detail":"Not found."},status=404)
        class Photo:
            name=doc.get("profile_photo_name","")
            def open(self,mode="rb"):self.stream=BytesIO(doc.get("profile_photo_data",b""))
            def read(self):return self.stream.read()
            def close(self):self.stream.close()
        values={k:v for k,v in doc.items() if k not in ("_id","user_id","profile_photo_data","profile_photo_content_type","profile_photo_name")}
        values["profile_photo"]=Photo() if doc.get("profile_photo_data") else None
        resume=SimpleNamespace(**values)
        from .pdf import build_resume_pdf
        content,filename=build_resume_pdf(resume)
        if not is_premium(request.user.id):
            allowed, quota = consume_free_allowance(request.user.id, "resume_export")
            if not allowed:
                reset = quota.get("resets_at")
                reset_text = f" Your allowance resets on {reset.strftime('%B %d, %Y')}." if reset else " Your allowance will reset after the current 30-day period."
                return Response({
                    "code": "free_tier_limit",
                    "feature": "resume_export",
                    "detail": "You’ve reached your monthly free-plan PDF export limit." + reset_text + " Wait until your allowance resets or upgrade to Prospira Premium to export resumes now.",
                    "usage": quota,
                }, status=429)
        response=HttpResponse(content,content_type="application/pdf")
        response["Content-Disposition"]=f'attachment; filename="{filename}"';response["Cache-Control"]="private, no-store"
        return response

class ResumePhotoFileAPIView(APIView):
    permission_classes=[AllowAny];authentication_classes=[]
    def get(self,request,token):
        try:payload=signing.loads(token,salt="prospira.resume-photo",max_age=300)
        except signing.BadSignature:return Response({"detail":"Photo link expired."},status=404)
        oid=_oid(payload.get("resume_id"));doc=collections()["resumes"].find_one({"_id":oid}) if oid else None
        if not doc or not doc.get("profile_photo_data") or payload.get("photo_hash")!=hashlib.sha256(doc.get("profile_photo_name","").encode()).hexdigest():return Response({"detail":"Photo link expired."},status=404)
        response=HttpResponse(doc["profile_photo_data"],content_type=doc.get("profile_photo_content_type") or "application/octet-stream")
        response["Cache-Control"]="private, max-age=300";response["X-Content-Type-Options"]="nosniff"
        return response
