from datetime import timedelta
from io import StringIO
from uuid import uuid4

from django.contrib import messages
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse

from accounts.models import User
from cafes.models import MenuItem, Order, OrderItem, Review


class StudentReviewTests(TestCase):
    def setUp(self):
        call_command('seed_demo', stdout=StringIO())
        self.student = User.objects.get(email='ayesha@forkfind.test')

    def login_as(self, user=None):
        self.client.force_login(user or self.student)

    def test_guest_redirects_and_other_roles_are_forbidden(self):
        response = self.client.get(reverse('student_reviews'))
        self.assertRedirects(
            response,
            reverse('login'),
            fetch_redirect_response=False,
        )
        self.assertEqual(
            [message.message for message in messages.get_messages(response.wsgi_request)],
            ['Please log in first.'],
        )

        for role in ('owner', 'admin'):
            with self.subTest(role=role):
                user = User.objects.create_user(
                    '{}@test.example'.format(role),
                    'password',
                    name=role.title(),
                    role=role,
                )
                self.login_as(user)
                response = self.client.get(reverse('student_reviews'))
                self.assertEqual(response.status_code, 403)
                self.assertEqual(
                    response.content.decode(),
                    '403 Forbidden: you do not have access to this page.',
                )

    def test_review_form_prefills_student_review_and_unknown_item_is_404(self):
        self.login_as()
        response = self.client.get(reverse('student_review_form', args=(1,)))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'student/review_form.html')
        self.assertContains(response, 'id="star5" value="5" checked')
        self.assertContains(response, 'Best biryani on campus, great portion.')
        self.assertContains(response, 'id="rf-count" aria-live="polite">38</span>')
        self.assertContains(response, 'maxlength="500"')

        missing = self.client.get(reverse('student_review_form', args=(999,)))
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.content.decode(), 'Meal not found.')

    def test_my_reviews_lists_only_the_current_student_reviews(self):
        self.login_as()
        response = self.client.get(reverse('student_reviews'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'student/my_reviews.html')
        self.assertContains(response, 'My Reviews')
        self.assertContains(response, 'Chicken Biryani')
        self.assertNotContains(response, 'Proper chowmein')

    def test_save_updates_own_review_and_ignores_posted_user_id(self):
        self.login_as()
        review = Review.objects.get(item_id=1, user=self.student)
        previous_date = timezone.now() - timedelta(days=1)
        Review.objects.filter(pk=review.pk).update(date=previous_date)

        response = self.client.post(reverse('student_review_add'), {
            'item_id': '1',
            'rating': '2',
            'comment': '  Updated comment  ',
            'user_id': '7',
        })
        self.assertRedirects(
            response,
            reverse(
                'cafeteria_detail',
                args=(MenuItem.objects.get(item_id=2).cafe_id,),
            ),
            fetch_redirect_response=False,
        )
        review.refresh_from_db()
        self.assertEqual(review.rating, 2)
        self.assertEqual(review.comment, 'Updated comment')
        self.assertEqual(review.user_id, self.student.user_id)
        self.assertGreater(review.date, previous_date)
        self.assertEqual(Review.objects.filter(item_id=1).count(), 2)

    def test_save_creates_and_updates_one_review_per_item(self):
        self.login_as()
        item = MenuItem.objects.get(item_id=2)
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

        response = self.client.post(path, {
            'item_id': '2',
            'rating': '4',
            'comment': 'Fresh and tasty.',
        })
        self.assertRedirects(
            response,
            reverse('cafeteria_detail', args=(1,)),
            fetch_redirect_response=False,
        )
        self.assertTrue(
            Review.objects.filter(
                item_id=2,
                user=self.student,
                rating=4,
                comment='Fresh and tasty.',
            ).exists(),
        )

        self.client.post(path, {
            'item_id': '2',
            'rating': '3',
            'comment': 'Still good, but a little salty.',
        })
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

    def test_invalid_or_missing_item_review_redirects_with_flash(self):
        self.login_as()
        response = self.client.post(reverse('student_review_add'), {
            'item_id': '1',
            'rating': '6',
            'comment': 'x' * 501,
        }, follow=True)
        self.assertContains(
            response,
            'Invalid review. Choose a rating from 1 to 5.',
        )

        response = self.client.post(reverse('student_review_add'), {
            'item_id': '999',
            'rating': '5',
            'comment': '',
        }, follow=True)
        self.assertContains(response, 'That menu item does not exist.')

    def test_delete_is_post_only_and_deletes_only_current_students_review(self):
        self.login_as()
        response = self.client.get(reverse('student_review_delete'))
        self.assertEqual(response.status_code, 405)

        response = self.client.post(reverse('student_review_delete'), {
            'item_id': '1',
        })
        self.assertRedirects(
            response,
            reverse('student_reviews'),
            fetch_redirect_response=False,
        )
        self.assertFalse(Review.objects.filter(item_id=1, user=self.student).exists())
        self.assertTrue(Review.objects.filter(item_id=1, user_id=7).exists())

        invalid = self.client.post(reverse('student_review_delete'), {})
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(invalid.content.decode(), 'Bad request.')

        missing = self.client.post(reverse('student_review_delete'), {
            'item_id': '999',
        }, follow=True)
        self.assertContains(missing, 'That menu item does not exist.')

    def test_deleting_nonexistent_own_review_reports_error(self):
        self.login_as()
        response = self.client.post(
            reverse('student_review_delete'),
            {'item_id': '2'},
            follow=True,
        )
        self.assertContains(response, 'You have no review on this item.')
