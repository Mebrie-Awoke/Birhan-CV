from datetime import datetime,timezone
from bson import ObjectId
from rest_framework import serializers,status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from core.mongo import collections, feature_enabled
from core.usage import check_free_allowance, consume_free_allowance
from analyzer.throttles import SubscriptionAwareAIThrottle
from analyzer.serializers import ResumeAnalysisRequestSerializer,ResumeAnalysisResponseSerializer
from analyzer.history_serializers import CoverLetterRequestSerializer
from analyzer.services import AnalyzerConfigurationError,AnalyzerProviderError,AnalyzerRateLimitError,AnalyzerResponseError,ResumeExtractionError,analyze_resume,extract_resume_text,generate_cover_letter

class ResumeAnalysisView(APIView):
    permission_classes=[IsAuthenticated];throttle_classes=[SubscriptionAwareAIThrottle]
    def post(self,request):
        if not feature_enabled("ai_enabled", True): return Response({"detail":"AI features are temporarily disabled."}, status=503)
        s=ResumeAnalysisRequestSerializer(data=request.data);s.is_valid(raise_exception=True);v=s.validated_data
        mode = request.data.get("mode", "resume_analysis")
        if mode not in {"resume_analysis", "job_match"}:
            return Response({"detail": "Invalid analysis mode."}, status=400)
        feature = "job_match" if mode == "job_match" else "resume_analysis"
        available, quota = check_free_allowance(request.user.id, feature)
        if not available:
            label = "job matches" if feature == "job_match" else "resume analyses"
            return Response({"code": "free_tier_limit", "feature": feature, "detail": f"You’ve reached your free-plan limit of 2 {label} per 30-day period. Wait until your allowance resets or upgrade to Prospira Premium to continue.", "usage": quota}, status=429)
        try:
            resume_text=extract_resume_text(v["resume_file"]) if v.get("resume_file") else v["resume_text"]
            result=analyze_resume(resume_text=resume_text,job_description=v.get("job_description",""))
        except ResumeExtractionError as e:return Response({"detail":str(e)},status=400)
        except AnalyzerConfigurationError as e:return Response({"detail":str(e)},status=503)
        except AnalyzerRateLimitError as e:return Response({"detail":str(e)},status=429)
        except (AnalyzerProviderError,AnalyzerResponseError) as e:return Response({"detail":str(e)},status=502)
        out=ResumeAnalysisResponseSerializer(data=result)
        try:out.is_valid(raise_exception=True)
        except serializers.ValidationError:return Response({"detail":"The analysis provider returned an invalid result."},status=502)
        allowed, quota = consume_free_allowance(request.user.id, feature)
        if not allowed:
            label = "job matches" if feature == "job_match" else "resume analyses"
            return Response({"code": "free_tier_limit", "feature": feature, "detail": f"You’ve reached your free-plan limit of 2 {label} per 30-day period. Wait until your allowance resets or upgrade to Prospira Premium to continue.", "usage": quota}, status=429)
        now=datetime.now(timezone.utc)
        doc={"user_id":request.user.id,"overall_score":out.validated_data["overall_score"],"summary":out.validated_data["summary"],"result":out.data,"created_at":now}
        saved=collections()["analyses"].insert_one(doc)
        payload=dict(out.data);payload.update({"id":str(saved.inserted_id),"created_at":now,"usage":quota})
        return Response(payload)

class ResumeAnalysisHistoryListView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request):
        docs=collections()["analyses"].find({"user_id":request.user.id}).sort("created_at",-1).limit(100)
        return Response([{"id":str(d["_id"]),"overall_score":d["overall_score"],"summary":d["summary"],"result":d["result"],"created_at":d["created_at"]} for d in docs])

class ResumeAnalysisHistoryDetailView(APIView):
    permission_classes=[IsAuthenticated]
    def _get(self,request,pk):
        oid=ObjectId(pk) if ObjectId.is_valid(pk) else None
        return collections()["analyses"].find_one({"_id":oid,"user_id":request.user.id}) if oid else None
    def get(self,request,pk):
        d=self._get(request,pk)
        return Response({"id":str(d["_id"]),"overall_score":d["overall_score"],"summary":d["summary"],"result":d["result"],"created_at":d["created_at"]}) if d else Response({"detail":"Not found."},status=404)
    def delete(self,request,pk):
        d=self._get(request,pk)
        if not d:return Response({"detail":"Not found."},status=404)
        collections()["analyses"].delete_one({"_id":d["_id"]});return Response(status=204)

class CoverLetterGenerateView(APIView):
    permission_classes=[IsAuthenticated];throttle_classes=[SubscriptionAwareAIThrottle]
    def post(self,request):
        if not feature_enabled("ai_enabled", True): return Response({"detail":"AI features are temporarily disabled."}, status=503)
        s=CoverLetterRequestSerializer(data=request.data);s.is_valid(raise_exception=True);v=s.validated_data
        available, quota = check_free_allowance(request.user.id, "cover_letter")
        if not available:
            return Response({"code": "free_tier_limit", "feature": "cover_letter", "detail": "You’ve reached your free-plan limit of 2 cover-letter generations per 30-day period. Wait until your allowance resets or upgrade to Prospira Premium to continue.", "usage": quota}, status=429)
        try:content=generate_cover_letter(resume_text=v["resume_text"],job_description=v["job_description"],tone=v["tone"])
        except AnalyzerConfigurationError as e:return Response({"detail":str(e)},status=503)
        except AnalyzerRateLimitError as e:return Response({"detail":str(e)},status=429)
        except (AnalyzerProviderError,AnalyzerResponseError) as e:return Response({"detail":str(e)},status=502)
        allowed, quota = consume_free_allowance(request.user.id, "cover_letter")
        if not allowed:
            return Response({"code": "free_tier_limit", "feature": "cover_letter", "detail": "You’ve reached your free-plan limit of 2 cover-letter generations per 30-day period. Wait until your allowance resets or upgrade to Prospira Premium to continue.", "usage": quota}, status=429)
        now=datetime.now(timezone.utc);doc={"user_id":request.user.id,"title":v.get("title","").strip() or "Cover letter","content":content,"created_at":now,"updated_at":now}
        r=collections()["cover_letters"].insert_one(doc)
        return Response({"id":str(r.inserted_id),"title":doc["title"],"content":content,"created_at":now,"updated_at":now},status=201)

class CoverLetterListView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request):
        docs=collections()["cover_letters"].find({"user_id":request.user.id}).sort("updated_at",-1).limit(100)
        return Response([{"id":str(d["_id"]),"title":d["title"],"content":d["content"],"created_at":d["created_at"],"updated_at":d["updated_at"]} for d in docs])

class CoverLetterDetailView(APIView):
    permission_classes=[IsAuthenticated]
    def _get(self,request,pk):
        oid=ObjectId(pk) if ObjectId.is_valid(pk) else None
        return collections()["cover_letters"].find_one({"_id":oid,"user_id":request.user.id}) if oid else None
    def get(self,request,pk):
        d=self._get(request,pk)
        return Response({"id":str(d["_id"]),"title":d["title"],"content":d["content"],"created_at":d["created_at"],"updated_at":d["updated_at"]}) if d else Response({"detail":"Not found."},status=404)
    def patch(self,request,pk):
        d=self._get(request,pk)
        if not d:return Response({"detail":"Not found."},status=404)
        update={}
        if "title" in request.data:
            title=str(request.data["title"]).strip()
            if not title or len(title)>160:return Response({"title":["Use 1–160 characters."]},status=400)
            update["title"]=title
        if "content" in request.data:
            content=str(request.data["content"]).strip()
            if not content or len(content)>12000:return Response({"content":["Use 1–12,000 characters."]},status=400)
            update["content"]=content
        if update:
            update["updated_at"]=datetime.now(timezone.utc);collections()["cover_letters"].update_one({"_id":d["_id"]},{"$set":update})
        return self.get(request,pk)
    def delete(self,request,pk):
        d=self._get(request,pk)
        if not d:return Response({"detail":"Not found."},status=404)
        collections()["cover_letters"].delete_one({"_id":d["_id"]});return Response(status=204)
