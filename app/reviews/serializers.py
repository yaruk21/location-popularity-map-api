from rest_framework import serializers

from .models import Review, ReviewReaction


class ReviewSerializer(serializers.ModelSerializer):
    """Serializer for location reviews."""

    class Meta:
        model = Review
        fields = ("id", "location", "author", "text", "rating", "created_at", "updated_at")
        read_only_fields = ("id", "location", "author", "created_at", "updated_at")

    def validate_text(self, value: str) -> str:
        """Reject empty review text and text with only whitespace."""
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Text cannot be empty.")
        return value


class ReviewReactionSerializer(serializers.ModelSerializer):
    """Serializer for reactions to reviews."""

    class Meta:
        model = ReviewReaction
        fields = ("id", "review", "user", "reaction", "created_at")
        read_only_fields = ("id", "user", "created_at")
