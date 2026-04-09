from django.shortcuts import get_object_or_404
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from locations.models import Location

from .models import Review, ReviewReaction
from .permissions import IsReviewAuthorOrAdmin
from .serializers import ReviewReactionSerializer, ReviewSerializer
from .services import recalculate_location_stats, send_new_review_notifications


class ReviewViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for reviews."""

    queryset = Review.objects.select_related("location", "author")
    serializer_class = ReviewSerializer
    permission_classes = (
        permissions.IsAuthenticatedOrReadOnly,
        IsReviewAuthorOrAdmin,
    )

    def perform_create(self, serializer):
        raw_location_id = (
            self.request.query_params.get("location")
            or self.request.query_params.get("location_id")
        )
        if raw_location_id is None:
            raise ValidationError({"location": "Query parameter 'location' is required."})

        try:
            location_id = int(raw_location_id)
        except (TypeError, ValueError):
            raise ValidationError({"location": "Query parameter 'location' must be an integer."})

        location = get_object_or_404(Location, pk=location_id)
        review = serializer.save(author=self.request.user, location=location)
        recalculate_location_stats(review.location)
        send_new_review_notifications(review)

    def perform_update(self, serializer):
        review = serializer.save()
        recalculate_location_stats(review.location)

    def perform_destroy(self, instance):
        """Recalculate stats after deletion using preserved location reference."""
        location = instance.location
        instance.delete()
        recalculate_location_stats(location)


class ReviewReactionViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Endpoints for listing reactions and toggling a user's reaction on a review."""

    queryset = ReviewReaction.objects.select_related("review__location", "user")
    serializer_class = ReviewReactionSerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly,)

    def create(self, request, *args, **kwargs):
        """Create, update, or delete a reaction depending on current user state."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        review = serializer.validated_data["review"]
        reaction_value = serializer.validated_data["reaction"]
        existing_reaction = ReviewReaction.objects.filter(
            review=review,
            user=request.user,
        ).first()

        if existing_reaction is None:
            reaction = serializer.save(user=request.user)
            recalculate_location_stats(review.location)
            response_data = self.get_serializer(reaction).data
            headers = self.get_success_headers(response_data)
            return Response(response_data, status=status.HTTP_201_CREATED, headers=headers)

        if existing_reaction.reaction == reaction_value:
            existing_reaction.delete()
            recalculate_location_stats(review.location)
            return Response(status=status.HTTP_204_NO_CONTENT)

        existing_reaction.reaction = reaction_value
        existing_reaction.save(update_fields=["reaction"])
        recalculate_location_stats(review.location)
        response_data = self.get_serializer(existing_reaction).data
        return Response(response_data, status=status.HTTP_200_OK)
