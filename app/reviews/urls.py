from rest_framework.routers import DefaultRouter

from .views import ReviewReactionViewSet, ReviewViewSet

router = DefaultRouter()
router.register("reviews", ReviewViewSet, basename="review")
router.register("review-reactions", ReviewReactionViewSet, basename="review-reaction")

urlpatterns = router.urls
