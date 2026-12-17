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


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PREPARING = 'preparing', 'Preparing'
        READY = 'ready', 'Ready'
        PICKED_UP = 'picked_up', 'Picked up'
        CANCELLED = 'cancelled', 'Cancelled'

    order_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE,
                                db_column='student_id')
    cafe = models.ForeignKey(Cafeteria, models.PROTECT, db_column='cafe_id')
    status = models.CharField(max_length=10, choices=Status.choices,
                              default=Status.PENDING)
    pickup_time = models.DateTimeField()
    total = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(default=timezone.now)
    token = models.UUIDField(unique=True)  # stops double submit

    class Meta:
        db_table = 'Orders'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, models.CASCADE, db_column='order_id',
                              related_name='lines')
    item = models.ForeignKey(MenuItem, models.SET_NULL, db_column='item_id',
                             null=True, blank=True)
    item_name = models.CharField(max_length=100)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveSmallIntegerField()

    class Meta:
        db_table = 'Order_Items'
        constraints = [models.CheckConstraint(
            condition=Q(quantity__gte=1, quantity__lte=10), name='chk_qty')]
