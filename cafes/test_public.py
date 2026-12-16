from django.core.management import call_command
from django.db.models import Avg
from django.db.models.functions import Round
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from cafes.models import MenuItem, Review


class PublicBrowseTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def test_search_trims_query_and_orders_unrated_meals_last(self):
        response = self.client.get(reverse('search'), {'q': ' Biryani '})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['q'], 'Biryani')
        self.assertEqual(
            [item.item_id for item in response.context['results']],
            [1, 5],
        )

    def test_search_applies_max_price_and_minimum_rating_independently(self):
        response = self.client.get(reverse('search'), {'max_price': '200'})
        self.assertEqual(
            [item.item_id for item in response.context['results']],
            [7, 8, 9, 3, 10],
        )

        response = self.client.get(reverse('search'), {'min_rating': '5'})
        self.assertEqual(
            [item.item_id for item in response.context['results']],
            [7, 4],
        )

    def test_search_combines_price_and_unrounded_rating_filters(self):
        response = self.client.get(
            reverse('search'),
            {'max_price': '250', 'min_rating': '4'},
        )

        self.assertEqual(
            [item.item_id for item in response.context['results']],
            [7, 1, 8],
        )

        for user_number in range(18):
            user = User.objects.create_user(
                email=f'reviewer{user_number}@example.test',
                password='password',
                name=f'Reviewer {user_number}',
            )
            Review.objects.create(item_id=1, user=user, rating=5)

        response = self.client.get(reverse('search'), {'min_rating': '5'})
        item_ids = [item.item_id for item in response.context['results']]
        biryani = MenuItem.objects.annotate(
            avg_rating=Round(Avg('reviews__rating'), 1),
        ).get(pk=1)

        self.assertEqual(str(biryani.avg_rating), '5.0')
        self.assertNotIn(1, item_ids)

    def test_invalid_filters_are_ignored_and_echoed(self):
        response = self.client.get(reverse('search'), {
            'q': '   ',
            'max_price': 'Infinity',
            'min_rating': '5.0',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['q'], '')
        self.assertEqual(response.context['max_price'], 'Infinity')
        self.assertEqual(response.context['min_rating'], '5.0')
        self.assertEqual(response.context['total'], 10)

    def test_search_shows_sold_out_badge_and_empty_state(self):
        response = self.client.get(reverse('search'), {'q': 'Fried Rice'})

        self.assertContains(response, 'Sold out')
        self.assertContains(response, "element.form.submit()")

        response = self.client.get(reverse('search'), {'q': 'No matching item'})
        self.assertContains(response, 'No matching meals found.')

    def test_cafeteria_orders_items_and_reviews_newest_first(self):
        response = self.client.get(
            reverse('cafeteria_detail', args=[1]),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item.name for item in response.context['items']],
            ['Beef Pulao', 'Chicken Biryani', 'Raita'],
        )
        review_dates = [review.date for review in response.context['reviews']]
        self.assertEqual(review_dates, sorted(review_dates, reverse=True))
        self.assertContains(response, 'id="reviews"')
        self.assertNotContains(response, 'Write a review')

    def test_student_sees_write_review_link(self):
        student = User.objects.get(pk=6)
        self.client.force_login(student)

        response = self.client.get(reverse('cafeteria_detail', args=[1]))

        self.assertContains(response, 'Write a review')
        self.assertContains(response, 'href="/student/review/1/"')

    def test_item_detail_sold_out_and_empty_reviews(self):
        response = self.client.get(reverse('item_detail', args=[6]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sold out today')
        self.assertContains(response, 'No reviews yet.')

    def test_unknown_ids_return_php_not_found_text(self):
        cafe_response = self.client.get(
            reverse('cafeteria_detail', args=[999]),
        )
        item_response = self.client.get(reverse('item_detail', args=[999]))

        self.assertEqual(cafe_response.status_code, 404)
        self.assertEqual(cafe_response.content, b'Cafeteria not found.')
        self.assertEqual(item_response.status_code, 404)
        self.assertEqual(item_response.content, b'Meal not found.')
