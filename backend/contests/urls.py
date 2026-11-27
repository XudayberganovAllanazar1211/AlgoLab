from rest_framework.routers import SimpleRouter

from .views import ContestViewSet

router = SimpleRouter()
router.register("contests", ContestViewSet, basename="contest")
urlpatterns = router.urls
