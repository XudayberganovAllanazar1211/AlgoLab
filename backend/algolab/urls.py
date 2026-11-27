from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from core.views import HealthView, HomeStatsView

admin.site.site_header = "AlgoLab boshqaruv paneli"
admin.site.site_title = "AlgoLab admin"
admin.site.index_title = "Platformani boshqarish"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", HealthView.as_view(), name="health"),
    path("api/stats/home/", HomeStatsView.as_view(), name="home-stats"),
    path("api/", include("accounts.urls")),
    path("api/", include("problems.urls")),
    path("api/", include("submissions.urls")),
    path("api/", include("contests.urls")),
    path("api/", include("rankings.urls")),
    path("api/", include("notifications.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
