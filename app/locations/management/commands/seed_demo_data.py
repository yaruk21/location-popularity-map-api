import random

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from locations.models import Category, Location, LocationSubscription
from reviews.models import Review, ReviewReaction
from reviews.services import recalculate_location_stats


class Command(BaseCommand):
    """Seed demo users, categories, locations, subscriptions, reviews, and reactions."""

    help = "Seed demo data for local development and manual API testing."

    def add_arguments(self, parser):
        parser.add_argument(
            "--seed",
            type=int,
            default=42,
            help="Random seed for reproducible data.",
        )
        parser.add_argument(
            "--password",
            type=str,
            default="DemoPass123!",
            help="Password for all generated demo users.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        rnd = random.Random(options["seed"])
        user_password = options["password"]

        users = self._create_users(user_password)
        categories = self._create_categories()
        locations = self._create_locations(users[0], categories)

        self._seed_subscriptions(users, locations, rnd)
        reviews_count, reactions_count = self._seed_reviews_and_reactions(users, locations, rnd)

        for location in locations:
            recalculate_location_stats(location)

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))
        self.stdout.write(f"Users: {len(users)}")
        self.stdout.write(f"Categories: {len(categories)}")
        self.stdout.write(f"Locations: {len(locations)}")
        self.stdout.write(f"Reviews: {reviews_count}")
        self.stdout.write(f"Reactions: {reactions_count}")

    def _create_users(self, password):
        User = get_user_model()
        users_payload = [
            ("ivan", "ivan@example.com", "Іван", "Коваль"),
            ("olha", "olha@example.com", "Ольга", "Шевченко"),
            ("andrii", "andrii@example.com", "Андрій", "Бондар"),
            ("maria", "maria@example.com", "Марія", "Мельник"),
            ("petro", "petro@example.com", "Петро", "Романюк"),
            ("natalia", "natalia@example.com", "Наталія", "Ткаченко"),
            ("serhii", "serhii@example.com", "Сергій", "Кравець"),
            ("iryna", "iryna@example.com", "Ірина", "Поліщук"),
            ("dmytro", "dmytro@example.com", "Дмитро", "Лисенко"),
            ("kateryna", "kateryna@example.com", "Катерина", "Мороз"),
        ]

        users = []
        for username, email, first_name, last_name in users_payload:
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": email,
                    "first_name": first_name,
                    "last_name": last_name,
                },
            )
            if user.email != email or user.first_name != first_name or user.last_name != last_name:
                user.email = email
                user.first_name = first_name
                user.last_name = last_name
            user.set_password(password)
            user.save(update_fields=["email", "first_name", "last_name", "password"])
            users.append(user)
        return users

    def _create_categories(self):
        categories_payload = [
            ("Cafe", "cafe"),
            ("Park", "park"),
            ("Museum", "museum"),
            ("Restaurant", "restaurant"),
            ("Library", "library"),
            ("Gallery", "gallery"),
        ]

        categories = []
        for name, slug in categories_payload:
            category, _ = Category.objects.get_or_create(
                slug=slug,
                defaults={"name": name},
            )
            if category.name != name:
                category.name = name
                category.save(update_fields=["name"])
            categories.append(category)
        return categories

    def _create_locations(self, created_by, categories):
        category_map = {category.slug: category for category in categories}
        locations_payload = [
            {
                "title": "Lviv Old Town Coffee Corner",
                "description": "A cozy cafe in the historical center with local desserts and specialty coffee.",
                "address": "1 Rynok Square, Lviv",
                "category_slug": "cafe",
                "latitude": 49.841952,
                "longitude": 24.031592,
            },
            {
                "title": "Shevchenko Central Park",
                "description": "Large city park with walking routes, a lake, and family-friendly activities.",
                "address": "12 Parkova St, Kyiv",
                "category_slug": "park",
                "latitude": 50.445347,
                "longitude": 30.518936,
            },
            {
                "title": "Modern Art Hub",
                "description": "Contemporary art gallery with rotating exhibitions and lectures.",
                "address": "25 Hretska St, Odesa",
                "category_slug": "gallery",
                "latitude": 46.484583,
                "longitude": 30.732600,
            },
            {
                "title": "City History Museum",
                "description": "Museum with permanent and temporary collections about local history.",
                "address": "9 Svobody Ave, Kharkiv",
                "category_slug": "museum",
                "latitude": 49.993500,
                "longitude": 36.230400,
            },
            {
                "title": "Dnipro Riverside Restaurant",
                "description": "Restaurant with river view, seasonal menu, and evening live music.",
                "address": "3 Naberezhna St, Dnipro",
                "category_slug": "restaurant",
                "latitude": 48.464717,
                "longitude": 35.046183,
            },
            {
                "title": "Science Public Library",
                "description": "Public library with quiet zones, coworking area, and digital catalog access.",
                "address": "18 Akademichna St, Lviv",
                "category_slug": "library",
                "latitude": 49.835270,
                "longitude": 24.014330,
            },
            {
                "title": "Green Meadow Park",
                "description": "Neighborhood park for jogging, cycling, and open-air workouts.",
                "address": "44 Lisova St, Kyiv",
                "category_slug": "park",
                "latitude": 50.467010,
                "longitude": 30.597430,
            },
            {
                "title": "Harbor View Cafe",
                "description": "Casual cafe with breakfast menu and panoramic harbor terrace.",
                "address": "7 Prymorska St, Odesa",
                "category_slug": "cafe",
                "latitude": 46.489450,
                "longitude": 30.741020,
            },
            {
                "title": "National Heritage Museum",
                "description": "A museum focused on national heritage, culture, and educational programs.",
                "address": "11 Muzeina St, Kyiv",
                "category_slug": "museum",
                "latitude": 50.450230,
                "longitude": 30.523400,
            },
            {
                "title": "Evening Bistro",
                "description": "Small bistro with local cuisine, tasting sets, and weekend brunches.",
                "address": "29 Soborna St, Vinnytsia",
                "category_slug": "restaurant",
                "latitude": 49.232780,
                "longitude": 28.480970,
            },
        ]

        locations = []
        for payload in locations_payload:
            category = category_map[payload["category_slug"]]
            location, _ = Location.objects.get_or_create(
                title=payload["title"],
                defaults={
                    "description": payload["description"],
                    "address": payload["address"],
                    "category": category,
                    "created_by": created_by,
                    "latitude": payload["latitude"],
                    "longitude": payload["longitude"],
                },
            )
            location.description = payload["description"]
            location.address = payload["address"]
            location.category = category
            location.created_by = created_by
            location.latitude = payload["latitude"]
            location.longitude = payload["longitude"]
            location.save(
                update_fields=[
                    "description",
                    "address",
                    "category",
                    "created_by",
                    "latitude",
                    "longitude",
                ]
            )
            locations.append(location)
        return locations

    def _seed_subscriptions(self, users, locations, rnd):
        LocationSubscription.objects.filter(user__in=users, location__in=locations).delete()

        for location in locations:
            LocationSubscription.objects.get_or_create(user=users[0], location=location)

        # users[1] deliberately has no subscriptions
        for user in users[2:]:
            count = rnd.randint(1, 4)
            for location in rnd.sample(locations, k=count):
                LocationSubscription.objects.get_or_create(user=user, location=location)

    def _seed_reviews_and_reactions(self, users, locations, rnd):
        Review.objects.filter(author__in=users, location__in=locations).delete()

        reviews_count = 0
        reactions_count = 0
        review_texts = [
            "Дуже сподобалось, приємна атмосфера і зручна локація.",
            "Гарне місце для вихідних, повернусь ще раз.",
            "Сервіс хороший, але в пікові години трохи людно.",
            "Чисто, акуратно і зручний доїзд громадським транспортом.",
            "Цікава програма, рекомендую для сімейного відпочинку.",
            "Добре організований простір, є що подивитися.",
            "Порадувала якість, ціна відповідає очікуванням.",
        ]

        for location in locations:
            review_authors_count = rnd.randint(2, min(10, len(users)))
            review_authors = rnd.sample(users, k=review_authors_count)

            for author in review_authors:
                review, _ = Review.objects.get_or_create(
                    location=location,
                    author=author,
                    defaults={
                        "text": rnd.choice(review_texts),
                        "rating": rnd.randint(1, 5),
                    },
                )
                review.text = rnd.choice(review_texts)
                review.rating = rnd.randint(1, 5)
                review.save(update_fields=["text", "rating", "updated_at"])
                reviews_count += 1

                possible_reactors = [user for user in users if user != author]
                reactor_count = rnd.randint(0, len(possible_reactors))
                reactors = rnd.sample(possible_reactors, k=reactor_count)

                for reactor in reactors:
                    reaction = rnd.choice(
                        [ReviewReaction.Reaction.LIKE, ReviewReaction.Reaction.DISLIKE]
                    )
                    ReviewReaction.objects.update_or_create(
                        review=review,
                        user=reactor,
                        defaults={"reaction": reaction},
                    )
                    reactions_count += 1

        return reviews_count, reactions_count
