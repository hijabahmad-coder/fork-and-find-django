from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models import Q


class UserManager(BaseUserManager):
    def create_user(self, email, password, **fields):
        user = self.model(email=email, **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    ROLES = [('student', 'student'), ('owner', 'owner'), ('admin', 'admin')]

    user_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    email = models.EmailField(max_length=150, unique=True)
    password = models.CharField(max_length=255)
    role = models.CharField(max_length=7, choices=ROLES,
                            default='student', db_default='student')
    is_approved = models.BooleanField(default=True, db_default=True)
    rejection_reason = models.CharField(max_length=500, blank=True, default='')
    last_login = None  # schema.sql has no such column

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    class Meta:
        db_table = 'Users'
        constraints = [
            models.CheckConstraint(condition=Q(role__in=['student', 'owner', 'admin']),
                                   name='chk_role'),
        ]
