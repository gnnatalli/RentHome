# RentHome

## Project Description

RentHome is a Django REST Framework backend application for rental property management in Germany.

It supports user authentication by email, listing creation and availability management, keyword search, filtering and sorting, booking workflows, reviews and ratings, as well as search and view analytics.

## Technologies

- Python
- Django & Django REST Framework
- `pytest`
- MySQL / SQLite (local development and testing)
- Docker & AWS EC2 (planned next stage)

## Project Structure

- `users` — user registration, email authentication, and permissions
- `listings` — rental listings, search, filtering, sorting, and soft deletion
- `bookings` — booking creation, cancellation, and owner confirmation/rejection
- `reviews` — ratings and reviews after completed bookings
- `analytics` — search query history, listing view tracking, and popularity metrics

## Current Progress

- Core domain models, constraints, and migrations configured
- DRF endpoints, permissions, and serializers implemented across all apps
- Django Admin configured for `users`, `listings`, `bookings`, `reviews`, and `analytics`
- Automated test suite covered with `pytest`

## Local Setup & Tests

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py runserver
pytest
