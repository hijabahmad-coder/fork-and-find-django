from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Now
from django.utils import timezone

from cafes.validators import validate_image_size


class Cafeteria(models.Model):
    cafe_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    department = models.CharField(max_length=100)
    location = models.CharField(max_length=150)
    timings = models.CharField(max_length=100)
    days = models.CharField(max_length=30, null=True, blank=True)
    description = models.CharField(max_length=500, null=True, blank=True)
    image = models.ImageField(max_length=100, upload_to='', null=True, blank=True,
                              validators=[validate_image_size])
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, models.SET_NULL,
                                 db_column='owner_id', null=True, blank=True)

    class Meta:
        db_table = 'Cafeterias'


class MenuItem(models.Model):
    item_id = models.AutoField(primary_key=True)
    cafe = models.ForeignKey(Cafeteria, models.CASCADE, db_column='cafe_id',
                             related_name='items')
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    category = models.CharField(max_length=50)
    description = models.CharField(max_length=500, null=True, blank=True)
    image = models.ImageField(max_length=100, upload_to='', null=True, blank=True,
                              validators=[validate_image_size])
    available = models.BooleanField(default=True, db_default=True)

    class Meta:
        db_table = 'Menu_Items'
        constraints = [
            models.UniqueConstraint(fields=['cafe', 'name'], name='uq_cafe_item'),
        ]


class Review(models.Model):
    review_id = models.AutoField(primary_key=True)
    item = models.ForeignKey(MenuItem, models.CASCADE, db_column='item_id',
                             related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE,
                             db_column='user_id')
    rating = models.PositiveSmallIntegerField()
    comment = models.CharField(max_length=500, blank=True, default='', db_default='')
    date = models.DateTimeField(default=timezone.now, db_default=Now())

    class Meta:
        db_table = 'Reviews'
        constraints = [
            models.UniqueConstraint(fields=['item', 'user'], name='uq_item_user'),
            models.CheckConstraint(condition=Q(rating__gte=1, rating__lte=5),
                                   name='chk_rating'),
        ]
