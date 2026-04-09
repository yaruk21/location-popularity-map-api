from django.contrib import admin

from .models import Review, ReviewReaction


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "location", "author", "rating", "created_at", "updated_at")
    search_fields = (
        "location__title",
        "author__username",
        "author__email",
        "text",
    )
    list_filter = ("rating", "created_at", "updated_at")
    ordering = ("-created_at",)


@admin.register(ReviewReaction)
class ReviewReactionAdmin(admin.ModelAdmin):
    list_display = ("id", "review", "user", "reaction", "created_at")
    search_fields = (
        "review__location__title",
        "user__username",
        "user__email",
    )
    list_filter = ("reaction", "created_at")
    ordering = ("-created_at",)
