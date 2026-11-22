from rest_framework_simplejwt.tokens import RefreshToken
def issue_tokens(user):
    refresh=RefreshToken()
    refresh["user_id"]=str(user.id)
    refresh["username"]=user.username
    refresh["token_version"]=int(getattr(user,"token_version",0))
    access=refresh.access_token
    access["user_id"]=str(user.id)
    access["username"]=user.username
    access["token_version"]=int(getattr(user,"token_version",0))
    return {"refresh":str(refresh),"access":str(access)}
