from django.urls import path

from . import views

urlpatterns = [
    path("problems/", views.ProblemListView.as_view(), name="problem-list"),
    path("problems/<str:code>/", views.ProblemDetailView.as_view(), name="problem-detail"),
    path("tags/", views.TagListView.as_view(), name="tag-list"),
]
