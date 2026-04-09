import django_filters

from .models import Location


class LocationFilter(django_filters.FilterSet):
    """Filters for location list endpoint."""

    average_rating = django_filters.NumberFilter(field_name="average_rating")
    category = django_filters.NumberFilter(field_name="category_id")

    class Meta:
        model = Location
        fields = ("average_rating", "category")
