# Location Popularity Map

## Quick Start (Docker)

```bash
cp env.example .env
docker compose up -d --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_demo_data
# optional: create admin user for /admin
docker compose exec web python manage.py createsuperuser
```

API base URL: `http://localhost:8001`

## 1. Project Overview

Location Popularity Map is a Django REST Framework API for managing locations, reviews, reactions, and user subscriptions.

The project stores `average_rating` and `popularity_score` directly in `Location` and recalculates them after review/reaction changes.

## 2. Core Features

- User registration, login, logout, and current user endpoint (`me`)
- Session + cookie authentication (no JWT)
- Password reset via email
- Categories and locations CRUD
- Reviews with one-review-per-user-per-location constraint
- Review reactions (like/dislike) with one-reaction-per-user-per-review constraint
- Location subscriptions with one-subscription-per-user-per-location constraint
- Subscription toggle by repeated `POST`
- Reaction toggle/update by repeated `POST`
- Location search and filtering
- Location export (CSV)
- Email notifications to location subscribers when a new review is created
- Redis-backed response caching for selected read endpoints
- Demo data seeding command

## 3. Tech Stack

- Python
- Django
- Django REST Framework
- PostgreSQL
- Redis
- django-filter
- Django Authentication (session/cookies)

Note: `pandas` is present in dependencies but not required by current export implementation (CSV uses Python `csv` module).

## 4. Domain Model

| Model | Fields |
|---|---|
| `Category` | `name`, `slug`, `created_at`, `updated_at` |
| `Location` | `title`, `description`, `address`, `category`, `created_by`, `average_rating`, `popularity_score`, `latitude`, `longitude`, `created_at`, `updated_at` |
| `Review` | `location`, `author`, `text`, `rating`, `created_at`, `updated_at` |
| `ReviewReaction` | `review`, `user`, `reaction` (`like`/`dislike`), `created_at` |
| `LocationSubscription` | `user`, `location`, `created_at` |

### Constraints

- One `Review` per `(author, location)`
- One `ReviewReaction` per `(user, review)`
- One `LocationSubscription` per `(user, location)`

## 5. Business Logic

- `Location.average_rating` and `Location.popularity_score` are cached fields in DB.
- They are recalculated explicitly in service logic:
  - after review create/update/delete
  - after reaction create/update/delete

### Popularity Formula

```text
popularity_score =
    (average_rating * 10)
    + min(reviews_count, 20)
    + (likes / (likes + dislikes)) * 30
```

Rule:
- if `likes + dislikes == 0`, then reaction part is `0`.

## 6. API Endpoints

Base URL (Docker): `http://localhost:8001`

### Auth Endpoints

| Method | Path | Purpose | Auth |
|---|---|---|---|
| `POST` | `/api/auth/register/` | Register user | Public |
| `POST` | `/api/auth/login/` | Login and create session | Public |
| `POST` | `/api/auth/logout/` | Logout current user | Authenticated |
| `GET` | `/api/auth/me/` | Current user data | Authenticated |
| `POST` | `/api/auth/password-reset/` | Request reset email | Public |
| `POST` | `/api/auth/password-reset-confirm/` | Confirm reset with `uid` + `token` | Public |

### Category Endpoints

| Method | Path | Purpose | Auth |
|---|---|---|---|
| `GET` | `/api/locations/categories/` | List categories | Public |
| `POST` | `/api/locations/categories/` | Create category | Admin only (`is_staff`) |
| `GET` | `/api/locations/categories/{id}/` | Retrieve category | Public |
| `PATCH` | `/api/locations/categories/{id}/` | Update category | Admin only (`is_staff`) |
| `DELETE` | `/api/locations/categories/{id}/` | Delete category | Admin only (`is_staff`) |

### Location Endpoints

| Method | Path | Purpose | Auth |
|---|---|---|---|
| `GET` | `/api/locations/locations/` | List locations | Public |
| `POST` | `/api/locations/locations/` | Create location | Authenticated |
| `GET` | `/api/locations/locations/{id}/` | Retrieve location | Public |
| `PATCH` | `/api/locations/locations/{id}/` | Update location | Owner or admin |
| `DELETE` | `/api/locations/locations/{id}/` | Delete location | Owner or admin |
| `GET` | `/api/locations/locations/export/` | Export locations as CSV | Authenticated |

### Review Endpoints

| Method | Path | Purpose | Auth |
|---|---|---|---|
| `GET` | `/api/reviews/reviews/` | List reviews | Public |
| `POST` | `/api/reviews/reviews/?location=<id>` | Create review | Authenticated |
| `GET` | `/api/reviews/reviews/{id}/` | Retrieve review | Public |
| `PATCH` | `/api/reviews/reviews/{id}/` | Update review | Author or admin |
| `DELETE` | `/api/reviews/reviews/{id}/` | Delete review | Author or admin |

### Review Reaction Endpoints

| Method | Path | Purpose | Auth |
|---|---|---|---|
| `GET` | `/api/reviews/review-reactions/` | List reactions | Public |
| `GET` | `/api/reviews/review-reactions/{id}/` | Retrieve reaction | Public |
| `POST` | `/api/reviews/review-reactions/` | Toggle/update reaction (`like`/`dislike`) | Authenticated |

### Subscription Endpoints

| Method | Path | Purpose | Auth |
|---|---|---|---|
| `GET` | `/api/locations/subscriptions/` | List current user's subscriptions | Authenticated |
| `POST` | `/api/locations/subscriptions/` | Toggle subscribe/unsubscribe by location | Authenticated |
| `DELETE` | `/api/locations/subscriptions/{id}/` | Delete own subscription | Authenticated |

## 7. Request/Response Examples

### Register

`POST /api/auth/register/`

```json
{
  "username": "ivan",
  "email": "ivan@example.com",
  "password": "StrongPass123!"
}
```

Response `201`:

```json
{
  "id": 1,
  "username": "ivan",
  "email": "ivan@example.com"
}
```

### Create Location

`POST /api/locations/locations/`

```json
{
  "title": "Central Park",
  "description": "Nice place",
  "address": "NYC",
  "category": 1,
  "latitude": 40.785091,
  "longitude": -73.968285
}
```

Response `201` (shortened):

```json
{
  "id": 10,
  "title": "Central Park",
  "category": 1,
  "created_by": 3,
  "average_rating": "0.00",
  "popularity_score": "0.00"
}
```

### Create Review

`POST /api/reviews/reviews/?location=10`

```json
{
  "text": "Great place",
  "rating": 5
}
```

Response `201`:

```json
{
  "id": 21,
  "location": 10,
  "author": 3,
  "text": "Great place",
  "rating": 5
}
```

### Toggle Subscription

`POST /api/locations/subscriptions/`

```json
{
  "location": 10
}
```

- If no subscription exists -> `201 Created`
- If already subscribed -> `204 No Content` (unsubscribe)

## 8. Search and Filtering

Location list supports:

- `?category=<category_id>`
- `?average_rating=<number>`
- `?search=<text>` (searches in `title`, `description`)

Examples:

- `/api/locations/locations/?category=1`
- `/api/locations/locations/?average_rating=4.5`
- `/api/locations/locations/?search=park`

## 9. Email Notifications

On **review create** only:

- system finds subscribers of the review's location
- sends plain-text email with location title, author, rating, and review text
- skips users without email
- deduplicates recipient emails

No notification is sent on review update/delete.

## 10. Caching

Redis-backed cache is configured via `django-redis`.

Cached endpoints (60 seconds):

- `GET /api/locations/categories/`
- `GET /api/locations/categories/{id}/`
- `GET /api/locations/locations/`
- `GET /api/locations/locations/{id}/`

## 11. Installation and Local Setup

### Option A: Docker (recommended)

```bash
cp env.example .env
docker compose up -d --build
docker compose exec web python manage.py migrate
```

Seed demo data:

```bash
docker compose exec web python manage.py seed_demo_data
```

Create superuser (optional, for Django admin):

```bash
docker compose exec web python manage.py createsuperuser
```

### Option B: Local Python

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp env.example .env
python app/manage.py migrate
python app/manage.py runserver 0.0.0.0:8000
```

## 12. Environment Variables (`env.example`)

| Variable | Description |
|---|---|
| `DEBUG` | Django debug mode |
| `SECRET_KEY` | Django secret key |
| `ALLOWED_HOSTS` | Allowed hosts |
| `POSTGRES_DB` | PostgreSQL DB name |
| `POSTGRES_USER` | PostgreSQL user |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `POSTGRES_HOST` | PostgreSQL host |
| `POSTGRES_PORT` | PostgreSQL port |
| `REDIS_HOST` | Redis host |
| `REDIS_PORT` | Redis port |
| `REDIS_DB` | Redis DB index |
| `REDIS_PASSWORD` | Redis password (optional) |
| `REDIS_URL` | Full Redis URL (optional, overrides host/port/db/password) |
| `EMAIL_BACKEND` | Django email backend (default: console backend for local dev) |
| `EMAIL_HOST` | SMTP host |
| `EMAIL_PORT` | SMTP port |
| `EMAIL_HOST_USER` | SMTP username |
| `EMAIL_HOST_PASSWORD` | SMTP password / app password |
| `EMAIL_USE_TLS` | TLS flag (`1`/`0`) |
| `EMAIL_USE_SSL` | SSL flag (`1`/`0`) |
| `DEFAULT_FROM_EMAIL` | Sender email |

For real email sending, set `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` and fill SMTP credentials.

## 13. Database Migrations

```bash
docker compose exec web python manage.py makemigrations
docker compose exec web python manage.py migrate
```

Check migration status:

```bash
docker compose exec web python manage.py makemigrations --check --dry-run
```

## 14. Running the Server

With Docker:

```bash
docker compose up -d --build
```

API base URL:

```text
http://localhost:8001
```

## 15. Running Redis / Background Tasks

- Redis is required for cache.
- No Celery or background worker is used in current implementation.
- Email sending is synchronous.

## 16. Assumptions / Notes

- Session-based auth requires CSRF token for unsafe methods (`POST`, `PATCH`, `DELETE`) when session is used.
- Review create requires location in query param: `?location=<id>` (or `?location_id=<id>`).
- Export endpoint currently returns CSV only.
- Category write operations are allowed only for admin users (`is_staff`).
- Location update/delete are allowed only for location owner (`created_by`) or admin.
- Review update/delete are allowed only for review author or admin.
