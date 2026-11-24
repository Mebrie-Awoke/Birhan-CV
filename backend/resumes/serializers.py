from rest_framework import serializers

class ResumeSerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)
    resume_title = serializers.CharField(required=False, allow_blank=True, max_length=180)
    template_identifier = serializers.ChoiceField(choices=("classic","modern-blue","minimalist","executive","technical","academic","creative","compact","modern-serif","midnight","editorial","signature"), required=False)
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    phone = serializers.CharField(required=False, allow_blank=True, max_length=30)
    location = serializers.CharField(required=False, allow_blank=True, max_length=180)
    professional_title = serializers.CharField(required=False, allow_blank=True, max_length=180)
    links = serializers.ListField(child=serializers.DictField(), required=False)
    professional_summary = serializers.CharField(required=False, allow_blank=True)
    education = serializers.CharField(required=False, allow_blank=True)
    experience = serializers.CharField(required=False, allow_blank=True)
    skills = serializers.CharField(required=False, allow_blank=True)
    education_entries = serializers.ListField(child=serializers.DictField(), required=False)
    experience_entries = serializers.ListField(child=serializers.DictField(), required=False)
    skills_list = serializers.ListField(child=serializers.CharField(), required=False)
    projects = serializers.ListField(child=serializers.DictField(), required=False)
    certifications = serializers.ListField(child=serializers.CharField(), required=False)
    languages = serializers.ListField(child=serializers.CharField(), required=False)
    profile_photo_url = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    def validate(self, attrs):
        for field in ("links","education_entries","experience_entries","projects"):
            if field in attrs and len(attrs[field]) > 50:
                raise serializers.ValidationError({field: "No more than 50 entries are allowed."})
        return attrs
