from rest_framework.throttling import SimpleRateThrottle
from core.mongo import collections
from datetime import datetime,timezone
class SubscriptionAwareAIThrottle(SimpleRateThrottle):
    scope="analyzer"
    def get_cache_key(self,request,view):
        if not request.user or not request.user.is_authenticated:return None
        return self.cache_format % {"scope":self.scope,"ident":request.user.pk}
    def allow_request(self,request,view):
        rate="10/hour"
        if request.user and request.user.is_authenticated:
            sub=collections()["subscriptions"].find_one({"user_id":request.user.id})
            if sub and sub.get("plan")=="premium" and sub.get("current_period_end") and sub["current_period_end"]>datetime.now(timezone.utc):
                rate="100/hour"
        self.rate=rate;self.num_requests,self.duration=self.parse_rate(rate)
        return super().allow_request(request,view)
