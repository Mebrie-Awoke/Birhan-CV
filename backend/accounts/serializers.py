from rest_framework import serializers
class UserProfileSerializer(serializers.Serializer):
    username=serializers.CharField(read_only=True)
    email=serializers.EmailField(required=False)
    first_name=serializers.CharField(required=False,allow_blank=True,max_length=150)
    last_name=serializers.CharField(required=False,allow_blank=True,max_length=150)
class PasswordChangeSerializer(serializers.Serializer):
    current_password=serializers.CharField(write_only=True,trim_whitespace=False)
    new_password=serializers.CharField(write_only=True,min_length=8,trim_whitespace=False)
