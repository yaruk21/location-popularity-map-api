from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Avg, Count, Q

from locations.models import LocationSubscription

from .models import Review, ReviewReaction


def recalculate_location_stats(location):
    """Recalculate and persist average rating and popularity for a location."""
    review_stats = Review.objects.filter(location=location).aggregate(
        average_rating=Avg("rating"),
        reviews_count=Count("id"),
    )
    reaction_stats = ReviewReaction.objects.filter(review__location=location).aggregate(
        likes=Count("id", filter=Q(reaction=ReviewReaction.Reaction.LIKE)),
        dislikes=Count("id", filter=Q(reaction=ReviewReaction.Reaction.DISLIKE)),
    )

    average_rating = Decimal(str(review_stats["average_rating"] or 0))
    reviews_count = review_stats["reviews_count"] or 0
    likes = reaction_stats["likes"] or 0
    dislikes = reaction_stats["dislikes"] or 0

    reactions_total = likes + dislikes
    if reactions_total:
        reaction_score = (Decimal(likes) / Decimal(reactions_total)) * Decimal("30")
    else:
        reaction_score = Decimal("0")

    popularity_score = (
        average_rating * Decimal("10")
        + Decimal(min(reviews_count, 20))
        + reaction_score
    )

    location.average_rating = average_rating.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    location.popularity_score = popularity_score.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )
    location.save(update_fields=["average_rating", "popularity_score"])


def send_new_review_notifications(review):
    """Send email notification to location subscribers about a new review."""
    subscriptions = LocationSubscription.objects.filter(location=review.location).select_related("user")
    recipient_emails = sorted({item.user.email for item in subscriptions if item.user.email})

    if not recipient_emails:
        return

    subject = f"New review for {review.location.title}"
    message = (
        f"A new review was added for location: {review.location.title}\n\n"
        f"Author: {review.author}\n"
        f"Rating: {review.rating}\n"
        f"Text: {review.text}\n"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=recipient_emails,
        fail_silently=True,
    )
