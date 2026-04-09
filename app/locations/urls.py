from rest_framework.routers import DefaultRouter

from .views import CategoryViewSet, LocationSubscriptionViewSet, LocationViewSet

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("locations", LocationViewSet, basename="location")
router.register("subscriptions", LocationSubscriptionViewSet, basename="subscription")

urlpatterns = router.urls
