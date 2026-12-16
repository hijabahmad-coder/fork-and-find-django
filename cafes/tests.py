from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.models import User
from cafes.models import Cafeteria, MenuItem, Review


class SeedAndConstraintTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def snapshot(self):
        return [list(model.objects.order_by('pk').values_list('pk', flat=True))
                for model in (User, Cafeteria, MenuItem, Review)]

    def test_seed_is_repeatable(self):
        first = self.snapshot()
        self.assertEqual([len(ids) for ids in first], [7, 4, 10, 6])
        call_command('seed_demo', verbosity=0)
        self.assertEqual(self.snapshot(), first)

    def assert_rejected(self, model, **fields):
        with self.assertRaises(IntegrityError), transaction.atomic():
            model.objects.create(**fields)

    def test_duplicate_item_name(self):
        self.assert_rejected(MenuItem, cafe_id=1, name='Raita', price=1, category='x')

    def test_duplicate_review(self):
        self.assert_rejected(Review, item_id=1, user_id=6, rating=3)

    def test_rating_six(self):
        self.assert_rejected(Review, item_id=2, user_id=6, rating=6)
