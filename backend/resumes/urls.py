from django.urls import path
from resumes.views import ResumeListCreateAPIView,ResumeDetailAPIView,ResumePhotoAPIView,ResumePDFAPIView
urlpatterns=[
 path("resumes/",ResumeListCreateAPIView.as_view(),name="resume-list-create"),
 path("resumes/<str:pk>/",ResumeDetailAPIView.as_view(),name="resume-detail"),
 path("resumes/<str:pk>/pdf/",ResumePDFAPIView.as_view(),name="resume-pdf"),
 path("resumes/<str:pk>/photo/",ResumePhotoAPIView.as_view(),name="resume-photo"),
]
