from django.db import models


class Rating(models.IntegerChoices):
    ONE = 1, '1 star'
    TWO = 2, '2 stars'
    THREE = 3, '3 stars'
    FOUR = 4, '4 stars'
    FIVE = 5, '5 stars'