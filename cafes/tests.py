from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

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


class PhaseTwoLayoutTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def test_home_url_and_template_data(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'base.html')
        self.assertTemplateUsed(response, 'cafes/home.html')
        self.assertEqual(
            [cafe.name for cafe in response.context['cafes']],
            ['Biryani Point', 'Chai Adda', 'Dragon Wok', 'Green Bites'],
        )
        self.assertEqual(
            [meal.item_id for meal in response.context['top_meals']],
            [7, 4, 1],
        )

    def test_all_named_urls_resolve(self):
        routes = {
            'home': (),
            'search': (),
            'cafeteria_detail': (1,),
            'item_detail': (1,),
            'login': (),
            'signup': (),
            'logout': (),
            'student_reviews': (),
            'student_review_form': (1,),
            'student_review_add': (),
            'student_review_delete': (),
            'owner_dashboard': (),
            'owner_cafe_edit': (),
            'owner_menu': (),
            'owner_menu_add': (),
            'owner_menu_edit': (1,),
            'owner_menu_delete': (),
            'owner_menu_toggle': (),
            'owner_reviews': (),
            'admin_dashboard': (),
            'admin_cafeterias': (),
            'admin_owners': (),
            'admin_reviews': (),
        }
        for name, args in routes.items():
            with self.subTest(name=name):
                reverse(name, args=args)

    def test_post_only_stubs_reject_get(self):
        routes = (
            'student_review_add',
            'student_review_delete',
            'owner_menu_delete',
            'owner_menu_toggle',
        )
        for name in routes:
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 405)
