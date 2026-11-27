from django.urls import path

from . import judge_api, views

urlpatterns = [
    path("submissions/", views.SubmissionListCreateView.as_view(), name="submission-list"),
    path("submissions/<int:pk>/", views.SubmissionDetailView.as_view(), name="submission-detail"),
    path("runs/", views.CustomRunCreateView.as_view(), name="run-create"),
    path("runs/<int:pk>/", views.CustomRunDetailView.as_view(), name="run-detail"),
    path("internal/judge/claim/", judge_api.ClaimView.as_view(), name="judge-claim"),
    path("internal/judge/result/", judge_api.ResultView.as_view(), name="judge-result"),
    path("internal/judge/requeue/", judge_api.RequeueView.as_view(), name="judge-requeue"),
]
