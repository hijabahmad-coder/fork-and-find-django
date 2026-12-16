from io import StringIO
from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from cafes.models import Cafeteria, MenuItem, Review


class AdminTestCase(TestCase):
    def setUp(self):
        call_command('seed_demo', stdout=StringIO())
        self.admin = User.objects.get(pk=1)
        self.client.force_login(self.admin)


class AdminPermissionTests(AdminTestCase):
    def test_guest_redirects_and_non_admin_roles_get_forbidden(self):
        paths = (
            'admin_dashboard',
            'admin_cafeterias',
            'admin_owners',
            'admin_reviews',
        )
        self.client.logout()
        for name in paths:
            response = self.client.get(reverse(name))
            self.assertRedirects(
                response,
                reverse('login'),
                fetch_redirect_response=False,
            )

        for user_id in (2, 6):
            self.client.force_login(User.objects.get(pk=user_id))
            for name in paths:
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 403)
                self.assertEqual(
                    response.content.decode(),
                    '403 Forbidden: you do not have access to this page.',
                )
            self.client.logout()


class AdminPageTests(AdminTestCase):
    def test_dashboard_counts_and_admin_lists(self):
        response = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(response.context['pending_owners'], 1)
        self.assertEqual(response.context['cafes'], 4)
        self.assertEqual(response.context['items'], 10)
        self.assertEqual(response.context['reviews'], 6)
        self.assertContains(response, 'Reviews (10 menu items)')

        response = self.client.get(reverse('admin_cafeterias'))
        self.assertEqual(
            [cafe.name for cafe in response.context['cafes']],
            ['Biryani Point', 'Chai Adda', 'Dragon Wok', 'Green Bites'],
        )
        self.assertEqual(
            [owner.user_id for owner in response.context['owners']],
            [2, 3, 4],
        )

        response = self.client.get(reverse('admin_owners'))
        self.assertEqual(
            [owner.user_id for owner in response.context['owners']],
            [5, 2, 3, 4],
        )
        self.assertEqual(response.context['owners'][1].cafe_name, 'Biryani Point')

    def test_add_cafeteria_validates_schema_lengths_and_creates_row(self):
        invalid = self.client.post(reverse('admin_cafeterias'), {
            'action': 'add',
            'name': 'N' * 101,
            'department': 'Computer Science',
            'location': 'Main campus',
            'timings': '8:00 AM - 5:00 PM',
        })
        self.assertEqual(invalid.status_code, 200)
        self.assertContains(invalid, 'Name is required (max 100 characters).')
        self.assertEqual(Cafeteria.objects.count(), 4)

        response = self.client.post(reverse('admin_cafeterias'), {
            'action': 'add',
            'name': ' New Cafe ',
            'department': 'Computer Science',
            'location': 'Main campus',
            'timings': '8:00 AM - 5:00 PM',
        })
        self.assertRedirects(response, reverse('admin_cafeterias'))
        self.assertTrue(Cafeteria.objects.filter(name='New Cafe').exists())

    def test_assign_unassign_and_reject_invalid_owners(self):
        path = reverse('admin_cafeterias')

        response = self.client.post(path, {
            'action': 'assign',
            'cafe_id': '4',
            'owner_id': '2',
        }, follow=True)
        self.assertContains(response, 'That owner already runs another cafeteria.')

        response = self.client.post(path, {
            'action': 'assign',
            'cafe_id': '4',
            'owner_id': '5',
        }, follow=True)
        self.assertContains(response, 'That user is not an approved owner.')

        response = self.client.post(path, {
            'action': 'assign',
            'cafe_id': '1',
            'owner_id': '',
        }, follow=True)
        self.assertContains(response, 'Owner removed from cafeteria.')
        self.assertIsNone(Cafeteria.objects.get(pk=1).owner_id)

        response = self.client.post(path, {
            'action': 'assign',
            'cafe_id': '4',
            'owner_id': '2',
        }, follow=True)
        self.assertContains(response, 'Owner assigned.')
        self.assertEqual(Cafeteria.objects.get(pk=4).owner_id, 2)

        response = self.client.post(path, {
            'action': 'assign',
            'cafe_id': '4',
            'owner_id': '',
        }, follow=True)
        self.assertContains(response, 'Owner removed from cafeteria.')
        self.assertIsNone(Cafeteria.objects.get(pk=4).owner_id)

    def test_approve_then_login_and_only_reject_pending_owners(self):
        another_pending = User.objects.create_user(
            'reject-me@forkfind.test',
            'Owner@1234',
            name='Reject Me',
            role='owner',
            is_approved=False,
        )
        response = self.client.post(reverse('admin_owners'), {
            'user_id': str(another_pending.user_id),
            'action': 'reject',
        }, follow=True)
        self.assertContains(response, 'Owner request removed.')
        self.assertFalse(User.objects.filter(pk=another_pending.pk).exists())

        response = self.client.post(reverse('admin_owners'), {
            'user_id': '5',
            'action': 'approve',
        }, follow=True)
        self.assertContains(response, 'Owner approved.')
        pending = User.objects.get(pk=5)
        self.assertTrue(pending.is_approved)

        self.client.post(reverse('logout'))
        response = self.client.post(reverse('login'), {
            'email': pending.email,
            'password': 'Owner@1234',
        })
        self.assertRedirects(response, reverse('owner_dashboard'), fetch_redirect_response=False)

        self.client.force_login(self.admin)
        response = self.client.post(reverse('admin_owners'), {
            'user_id': '5',
            'action': 'reject',
        }, follow=True)
        self.assertContains(response, 'Owner request removed.')
        self.assertTrue(User.objects.filter(pk=5, is_approved=True).exists())

        response = self.client.post(reverse('admin_owners'), {
            'user_id': '2',
            'action': 'reject',
        }, follow=True)
        self.assertContains(response, 'Owner request removed.')
        self.assertTrue(User.objects.filter(pk=2, role='owner').exists())

    def test_deleting_cafeteria_cascades_items_and_reviews(self):
        cafe_item_ids = list(
            MenuItem.objects.filter(cafe_id=1).values_list('item_id', flat=True),
        )
        response = self.client.post(reverse('admin_cafeterias'), {
            'action': 'delete',
            'cafe_id': '1',
        }, follow=True)

        self.assertContains(response, 'Cafeteria deleted.')
        self.assertFalse(Cafeteria.objects.filter(pk=1).exists())
        self.assertFalse(MenuItem.objects.filter(item_id__in=cafe_item_ids).exists())
        self.assertFalse(Review.objects.filter(item_id__in=cafe_item_ids).exists())

    def test_reviews_are_ordered_and_admin_can_delete_them(self):
        now = timezone.now()
        Review.objects.filter(pk=1).update(date=now + timedelta(days=1))
        Review.objects.filter(pk=2).update(date=now - timedelta(days=1))

        response = self.client.get(reverse('admin_reviews'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['reviews'].count(), 6)
        review_ids = [
            review.review_id for review in response.context['reviews']
        ]
        self.assertEqual(review_ids[0], 1)
        self.assertEqual(review_ids[-1], 2)
        review = Review.objects.select_related('user', 'item__cafe').get(pk=1)
        self.assertContains(response, review.date.strftime('%Y-%m-%d %H:%M:%S'))
        self.assertContains(response, review.user.name)
        self.assertContains(response, review.item.cafe.name)

        response = self.client.post(reverse('admin_reviews'), {
            'review_id': '1',
        }, follow=True)
        self.assertContains(response, 'Review deleted.')
        self.assertFalse(Review.objects.filter(pk=1).exists())
