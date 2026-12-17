from io import StringIO
from uuid import uuid4

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse

from accounts.models import User
from cafes.models import MenuItem, Order, OrderItem, Review


class StudentReviewTests(TestCase):
    def setUp(self):
        call_command('seed_demo', stdout=StringIO())
        self.student = User.objects.get(pk=6)

    def test_review_pages_require_student_role(self):
        self.client.logout()
        for name, args in (
            ('student_reviews', ()),
            ('student_review_form', (1,)),
        ):
            response = self.client.get(reverse(name, args=args))
            self.assertRedirects(
                response,
                reverse('login'),
                fetch_redirect_response=False,
            )

        self.client.force_login(User.objects.get(pk=2))
        for name, args in (
            ('student_reviews', ()),
            ('student_review_form', (1,)),
        ):
            response = self.client.get(reverse(name, args=args))
            self.assertEqual(response.status_code, 403)

    def test_review_list_only_contains_current_students_reviews(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse('student_reviews'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context['reviews'].values_list('review_id', flat=True)),
            [5, 3, 1],
        )
        self.assertContains(response, 'Doodh Patti Chai')
        self.assertNotContains(response, 'Proper chowmein')

    def test_review_form_prefills_existing_review(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse('student_review_form', args=[1]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['review'].rating, 5)
        self.assertEqual(
            response.context['form'].initial['comment'],
            'Best biryani on campus, great portion.',
        )
        self.assertContains(response, 'class="star-picker"')
        self.assertContains(
            response,
            'id="rating-5" name="rating" value="5" required checked',
        )
        self.assertContains(response, 'id="comment-count"')
        self.assertContains(response, 'maxlength="500"')

    def test_student_can_create_and_update_review(self):
        self.client.force_login(self.student)
        item = MenuItem.objects.get(pk=2)
        order = Order.objects.create(
            student=self.student,
            cafe=item.cafe,
            status=Order.Status.PICKED_UP,
            pickup_time=timezone.now(),
            total=item.price,
            token=uuid4(),
        )
        OrderItem.objects.create(
            order=order,
            item=item,
            item_name=item.name,
            unit_price=item.price,
            quantity=1,
        )
        path = reverse('student_review_add')
        cafe_path = reverse(
            'cafeteria_detail',
            args=[item.cafe_id],
        )

        response = self.client.post(path, {
            'item': '2',
            'rating': '4',
            'comment': 'Fresh and tasty.',
        })
        self.assertRedirects(response, cafe_path)
        self.assertTrue(
            Review.objects.filter(
                item_id=2,
                user=self.student,
                rating=4,
                comment='Fresh and tasty.',
            ).exists(),
        )

        response = self.client.post(path, {
            'item': '2',
            'rating': '3',
            'comment': 'Still good, but a little salty.',
        })
        self.assertRedirects(response, cafe_path)
        self.assertEqual(
            Review.objects.filter(item_id=2, user=self.student).count(),
            1,
        )
        self.assertTrue(
            Review.objects.filter(
                item_id=2,
                user=self.student,
                rating=3,
                comment='Still good, but a little salty.',
            ).exists(),
        )

    def test_invalid_review_does_not_save(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse('student_review_add'), {
            'item': '2',
            'rating': '6',
            'comment': 'Out of range.',
        }, follow=True)

        self.assertRedirects(response, reverse('home'))
        self.assertContains(response, 'Review not saved.')
        self.assertFalse(Review.objects.filter(item_id=2, user=self.student).exists())

    def test_student_can_delete_only_their_own_review(self):
        self.client.force_login(self.student)
        own_review = Review.objects.get(item_id=1, user=self.student)
        another_review, _ = Review.objects.get_or_create(
            item_id=2,
            user_id=7,
            defaults={'rating': 4, 'comment': 'A review by another student.'},
        )
        path = reverse('student_review_delete')

        response = self.client.post(path, {'item_id': another_review.item_id})
        self.assertRedirects(response, reverse('student_reviews'))
        self.assertTrue(Review.objects.filter(pk=another_review.pk).exists())
        self.assertFalse(Review.objects.filter(item_id=2, user=self.student).exists())

        another_review_for_same_item = Review.objects.get(item_id=1, user_id=7)
        response = self.client.post(path, {'item_id': own_review.item_id})
        self.assertRedirects(response, reverse('student_reviews'))
        self.assertFalse(Review.objects.filter(pk=own_review.pk).exists())
        self.assertTrue(Review.objects.filter(pk=another_review_for_same_item.pk).exists())

    def test_review_save_and_delete_are_post_only(self):
        self.client.force_login(self.student)
        for name in ('student_review_add', 'student_review_delete'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 405)
