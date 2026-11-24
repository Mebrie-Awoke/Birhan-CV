import os
from datetime import datetime,timedelta,timezone
from decimal import Decimal,InvalidOperation
from bson import ObjectId
from django.shortcuts import redirect
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework.response import Response
from core.mongo import collections,get_client
from billing.serializers import CheckoutRequestSerializer
from billing.services import ChapaConfigurationError,ChapaProviderError,initialize_payment,new_transaction_reference,premium_amount,verify_payment
from core.usage import usage_status

class SubscriptionStatusView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request):
        now=datetime.now(timezone.utc);c=collections()["subscriptions"]
        sub=c.find_one({"user_id":request.user.id})
        if not sub:
            sub={"user_id":request.user.id,"plan":"free","current_period_start":None,"current_period_end":None,"updated_at":now}
            try:c.update_one({"user_id":request.user.id},{"$setOnInsert":sub},upsert=True)
            except Exception:
                pass
            sub=c.find_one({"user_id":request.user.id}) or sub
        active=sub.get("plan")=="premium" and sub.get("current_period_end") and sub["current_period_end"]>now
        if sub.get("plan")=="premium" and not active:c.update_one({"user_id":request.user.id},{"$set":{"plan":"free","updated_at":now}})
        try:amount=premium_amount()
        except ChapaConfigurationError:amount=None
        return Response({"plan":"premium" if active else "free","premium_active":bool(active),"current_period_end":sub.get("current_period_end"),"premium_amount_etb":str(amount) if amount else "500.00","checkout_available":bool(amount and os.getenv("CHAPA_SECRET_KEY") and os.getenv("SITE_URL") and os.getenv("FRONTEND_URL")),"usage":usage_status(request.user.id, now)})

class PremiumCheckoutView(APIView):
    permission_classes=[IsAuthenticated]
    def post(self,request):
        s=CheckoutRequestSerializer(data=request.data);s.is_valid(raise_exception=True);v=s.validated_data
        tx=None
        try:
            amount=premium_amount()
            if not amount:raise ChapaConfigurationError("Premium price is not configured.")
            if not all(os.getenv(k) for k in ("CHAPA_SECRET_KEY","SITE_URL","FRONTEND_URL")):raise ChapaConfigurationError("Chapa settings are incomplete.")
            tx=new_transaction_reference();now=datetime.now(timezone.utc)
            doc={"user_id":request.user.id,"tx_ref":tx,"amount":str(amount),"currency":"ETB","status":"pending","provider_reference":"","created_at":now,"verified_at":None}
            collections()["payments"].insert_one(doc)
            url=initialize_payment(user=request.user,first_name=v["first_name"],last_name=v["last_name"],email=v["email"],amount=amount,tx_ref=tx)
            return Response({"checkout_url":url},status=201)
        except ChapaConfigurationError as e:
            if tx:collections()["payments"].update_one({"tx_ref":tx,"status":"pending"},{"$set":{"status":"failed"}})
            return Response({"detail":str(e)},status=503)
        except ChapaProviderError as e:
            if tx:collections()["payments"].update_one({"tx_ref":tx,"status":"pending"},{"$set":{"status":"failed"}})
            return Response({"detail":str(e)},status=502)

class ChapaCallbackView(APIView):
    permission_classes=[AllowAny];authentication_classes=[]
    def get(self,request):
        tx=request.query_params.get("trx_ref") or request.query_params.get("tx_ref")
        front=os.getenv("FRONTEND_URL","http://localhost:5173").rstrip("/")
        if not tx:return redirect(front+"/billing?payment=failed")
        c=collections();payment=c["payments"].find_one({"tx_ref":tx})
        if not payment:return redirect(front+"/billing?payment=failed")
        if payment["status"]=="success":return redirect(front+"/billing?payment=success")
        try:
            data=verify_payment(tx)
            paid=Decimal(str(data.get("amount"))).quantize(Decimal("0.01"));expected=Decimal(str(payment["amount"])).quantize(Decimal("0.01"))
        except (ChapaConfigurationError,ChapaProviderError,InvalidOperation,TypeError,ValueError):return redirect(front+"/billing?payment=pending")
        valid=str(data.get("status","")).lower()=="success" and str(data.get("tx_ref",""))==tx and str(data.get("currency","")).upper()==payment["currency"] and paid==expected
        if not valid:
            c["payments"].update_one({"tx_ref":tx,"status":"pending"},{"$set":{"status":"failed"}})
            return redirect(front+"/billing?payment=failed")
        now=datetime.now(timezone.utc)
        # Atlas supports multi-document transactions; payment state and entitlement
        # are committed together so a retry cannot grant Premium twice.
        try:
            with get_client().start_session() as session:
                with session.start_transaction():
                    changed=c["payments"].update_one({"tx_ref":tx,"status":"pending"},{"$set":{"status":"success","provider_reference":str(data.get("reference",""))[:120],"verified_at":now}},session=session)
                    if changed.modified_count:
                        sub=c["subscriptions"].find_one({"user_id":payment["user_id"]},session=session)
                        start=max(now,sub.get("current_period_end") or now) if sub else now
                        c["subscriptions"].update_one({"user_id":payment["user_id"]},{"$set":{"plan":"premium","current_period_start":start,"current_period_end":start+timedelta(days=30),"updated_at":now}},upsert=True,session=session)
                        c["usage"].update_many({"user_id":payment["user_id"]},{"$set":{"used":0,"window_started_at":start}},session=session)
        except Exception:
            return redirect(front+"/billing?payment=pending")
        return redirect(front+"/billing?payment=success")
