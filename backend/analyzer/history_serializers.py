from rest_framework import serializers
class CoverLetterRequestSerializer(serializers.Serializer):
    resume_text=serializers.CharField(max_length=20000)
    job_description=serializers.CharField(max_length=12000)
    tone=serializers.ChoiceField(choices=("professional","confident","warm"),default="professional")
    title=serializers.CharField(max_length=160,required=False,allow_blank=True)
class CoverLetterSerializer(serializers.Serializer):
    id=serializers.CharField(read_only=True)
    title=serializers.CharField(max_length=160)
    content=serializers.CharField(max_length=12000)
    created_at=serializers.DateTimeField(read_only=True)
    updated_at=serializers.DateTimeField(read_only=True)
