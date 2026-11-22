from django.urls import path
from analyzer.views import ResumeAnalysisView,ResumeAnalysisHistoryListView,ResumeAnalysisHistoryDetailView,CoverLetterGenerateView,CoverLetterListView,CoverLetterDetailView
urlpatterns=[
 path("analyze/",ResumeAnalysisView.as_view(),name="analyze-resume"),
 path("history/",ResumeAnalysisHistoryListView.as_view(),name="analysis-history"),
 path("history/<str:pk>/",ResumeAnalysisHistoryDetailView.as_view(),name="analysis-history-detail"),
 path("cover-letters/generate/",CoverLetterGenerateView.as_view(),name="cover-letter-generate"),
 path("cover-letters/",CoverLetterListView.as_view(),name="cover-letter-list"),
 path("cover-letters/<str:pk>/",CoverLetterDetailView.as_view(),name="cover-letter-detail"),
]
