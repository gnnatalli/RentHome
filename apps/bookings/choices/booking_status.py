from django.db import models


class BookingStatus(models.TextChoices):
    PENDING = 'pending', 'PENDING'
    APPROVED = 'approved', 'APPROVED'
    REJECTED = 'rejected', 'REJECTED'
    CANCELLED = 'cancelled', 'CANCELLED'
    COMPLETED = 'completed', 'COMPLETED'