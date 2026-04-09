from django.contrib import admin

from .models import Category, Location, LocationSubscription


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug", "created_at", "updated_at")
    search_fields = ("name", "slug")
    ordering = ("name",)


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "category",
        "created_by",
        "average_rating",
        "popularity_score",
        "created_at",
    )
    search_fields = (
        "title",
        "address",
        "category__name",
        "created_by__username",
        "created_by__email",
    )
    list_filter = ("category", "created_at", "updated_at")
    ordering = ("-popularity_score", "-average_rating", "title")


@admin.register(LocationSubscription)
class LocationSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "location", "created_at")
    search_fields = (
        "user__username",
        "user__email",
        "location__title",
    )
    list_filter = ("created_at",)
    ordering = ("-created_at",)
