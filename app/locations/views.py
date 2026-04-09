import csv

from django.http import HttpResponse
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .filters import LocationFilter
from .models import Category, Location, LocationSubscription
from .permissions import IsLocationOwnerOrAdmin
from .serializers import (
    CategorySerializer,
    LocationSerializer,
    LocationSubscriptionSerializer,
)

CACHE_TTL_SECONDS = 60


class CategoryViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for categories."""

    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        """Allow read access to everyone and write access to staff users."""
        if self.action in ("list", "retrieve"):
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]

    @method_decorator(cache_page(CACHE_TTL_SECONDS))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @method_decorator(cache_page(CACHE_TTL_SECONDS))
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


class LocationViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for locations."""

    queryset = Location.objects.select_related("category", "created_by")
    serializer_class = LocationSerializer
    permission_classes = (
        permissions.IsAuthenticatedOrReadOnly,
        IsLocationOwnerOrAdmin,
    )
    filter_backends = (DjangoFilterBackend, filters.SearchFilter)
    filterset_class = LocationFilter
    search_fields = ("title", "description")

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @method_decorator(cache_page(CACHE_TTL_SECONDS))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @method_decorator(cache_page(CACHE_TTL_SECONDS))
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @action(
        detail=False,
        methods=("get",),
        url_path="export",
        permission_classes=(permissions.IsAuthenticated,),
    )
    def export(self, request):
        """Export locations as CSV."""
        queryset = self.filter_queryset(self.get_queryset())
        raw_rows = queryset.values(
            "id",
            "title",
            "description",
            "address",
            "category_id",
            "category__name",
            "average_rating",
            "popularity_score",
            "latitude",
            "longitude",
            "created_at",
            "updated_at",
        )
        rows = [
            {
                "id": row["id"],
                "title": row["title"],
                "description": row["description"],
                "address": row["address"],
                "category": row["category_id"],
                "category_name": row["category__name"],
                "average_rating": row["average_rating"],
                "popularity_score": row["popularity_score"],
                "latitude": row["latitude"],
                "longitude": row["longitude"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
            for row in raw_rows
        ]

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="locations_export.csv"'
        fieldnames = [
            "id",
            "title",
            "description",
            "address",
            "category",
            "category_name",
            "average_rating",
            "popularity_score",
            "latitude",
            "longitude",
            "created_at",
            "updated_at",
        ]
        writer = csv.DictWriter(response, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        return response


class LocationSubscriptionViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Manage current user's location subscriptions."""

    queryset = LocationSubscription.objects.select_related("user", "location")
    serializer_class = LocationSubscriptionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        """Subscribe or unsubscribe current user from a location by one endpoint."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        location = serializer.validated_data["location"]

        existing_subscription = LocationSubscription.objects.filter(
            user=request.user,
            location=location,
        ).first()
        if existing_subscription:
            existing_subscription.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        subscription = serializer.save(user=request.user)
        response_data = self.get_serializer(subscription).data
        headers = self.get_success_headers(response_data)
        return Response(response_data, status=status.HTTP_201_CREATED, headers=headers)
