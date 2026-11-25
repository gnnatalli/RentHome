from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    user_type = models.CharField(
        max_length=20,
        choices=[
            ('tetant', 'Teatant'),
            ('landlord', 'Landlord'),
        ],
        default='tetant',
        verbose_name='User type'
    )

    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['username']

    def __str__(self):
        return f'{self.username} ({self.get_user_type_display()})'