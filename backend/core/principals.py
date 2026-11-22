"""Lightweight user principal; application identity is stored only in MongoDB."""
from django.contrib.auth.hashers import check_password,make_password
class MongoUser:
    def __init__(self,document):
        self.id=str(document["_id"]);self.pk=self.id
        self.username=document.get("username","");self.email=document.get("email","")
        self.first_name=document.get("first_name","");self.last_name=document.get("last_name","")
        self.is_active=bool(document.get("is_active",True));self.is_staff=bool(document.get("is_staff",False));self.is_superuser=bool(document.get("is_superuser",False))
        self.password=document.get("password","");self.token_version=int(document.get("token_version",0))
    @property
    def is_authenticated(self):return self.is_active
    @property
    def is_anonymous(self):return False
    def check_password(self,raw):return check_password(raw,self.password)
    def set_password(self,raw):self.password=make_password(raw)
    def save(self,**kwargs):
        from bson import ObjectId
        from .mongo import collections
        collections()["users"].update_one({"_id":ObjectId(self.id)},{"$set":{"username":self.username,"email":self.email,"first_name":self.first_name,"last_name":self.last_name,"password":self.password}})
    def __str__(self):return self.username or self.email
