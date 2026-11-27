from django.urls import path

from .views import RankingListView

urlpatterns = [path("rankings/", RankingListView.as_view(), name="rankings")]
