from django.db import models


class ListingType(models.TextChoices):
    APARTMENT = 'apartment', 'Apartment'
    HOUSE = 'house', 'House'
    ROOM = 'room', 'Room'