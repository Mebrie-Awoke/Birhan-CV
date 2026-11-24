from rest_framework.throttling import SimpleRateThrottle
from core.mongo import collections
from core.usage import is_premium
from datetime import datetime,timezone
class SubscriptionAwareAIThrottle(SimpleRateThrottle):
    scope="analyzer"
    def get_cache_key(self,request,view):
        if not request.user or not request.user.is_authenticated:return None
        return self.cache_format % {"scope":self.scope,"ident":request.user.pk}
    def allow_request(self,request,view):
        rate="10/hour"
        if request.user and request.user.is_authenticated:
            if is_premium(request.user.id):
                return True
        self.rate=rate;self.num_requests,self.duration=self.parse_rate(rate)
        return super().allow_request(request,view)
