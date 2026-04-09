from rest_framework import serializers

from .models import Category, Location, LocationSubscription


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug")
        read_only_fields = ("id",)

    def validate_name(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name cannot be empty.")
        return value


class LocationSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating locations."""

    class Meta:
        model = Location
        fields = (
            "id",
            "title",
            "description",
            "address",
            "category",
            "created_by",
            "average_rating",
            "popularity_score",
            "latitude",
            "longitude",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "created_by",
            "average_rating",
            "popularity_score",
            "created_at",
            "updated_at",
        )

    def validate_title(self, value: str) -> str:
        """Reject empty titles and titles containing only whitespace."""
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Title cannot be empty.")
        return value

    def validate_address(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Address cannot be empty.")
        return value


class LocationSubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for user subscriptions to locations."""

    class Meta:
        model = LocationSubscription
        fields = ("id", "user", "location", "created_at")
        read_only_fields = ("id", "user", "created_at")
