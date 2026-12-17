from datetime import datetime, timedelta
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from cafes.models import MenuItem, Order, Review

NOON = datetime(2026, 12, 17, 12, 0)


@patch('django.utils.timezone.now', return_value=NOON)
class OrderTests(TestCase):
    def setUp(self):
        call_command('seed_demo', stdout=StringIO())
        self.student = User.objects.get(email='ayesha@forkfind.test')
        self.item = MenuItem.objects.filter(available=True, cafe__owner__isnull=False).first()
        self.owner = self.item.cafe.owner
        self.client.force_login(self.student)

    def place(self, pickup='13:00'):
        self.client.post(reverse('cart_update', args=[self.item.pk]), {'quantity': 2})
        self.client.get(reverse('cart'))
        self.client.post(reverse('checkout'), {
            'pickup': pickup, 'token': self.client.session['token']})
        return Order.objects.first()

    def test_order_saves_price_snapshot(self, _):
        order = self.place()
        self.assertEqual(order.total, self.item.price * 2)
        self.assertEqual(order.lines.get().unit_price, self.item.price)

    def test_past_pickup_time_rejected(self, _):
        self.assertIsNone(self.place('11:00'))

    def test_sold_out_item_not_added(self, _):
        MenuItem.objects.filter(pk=self.item.pk).update(available=False)
        self.assertIsNone(self.place_sold_out())

    def place_sold_out(self):
        self.client.post(reverse('cart_update', args=[self.item.pk]), {'quantity': 1})
        return self.client.session.get('cart', {}).get(str(self.item.pk))

    def test_owner_cannot_skip_and_student_cannot_cancel_later(self, _):
        order = self.place()
        url = reverse('owner_order_action', args=[order.pk])
        self.client.force_login(self.owner)
        for _i in range(2):  # second click is stale
            self.client.post(url, {'action': 'next', 'from': 'pending'})
        order.refresh_from_db()
        self.assertEqual(order.status, 'preparing')
        self.client.force_login(self.student)
        self.client.post(reverse('order_cancel', args=[order.pk]))
        order.refresh_from_db()
        self.assertEqual(order.status, 'preparing')

    def test_status_is_private(self, _):
        order = self.place()
        other = User.objects.create_user('x@test.example', 'pw', name='X')
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse('order_status', args=[order.pk])).status_code, 404)

    def test_new_review_needs_picked_up_order(self, _):
        Review.objects.filter(user=self.student, item=self.item).delete()
        data = {'item_id': self.item.pk, 'rating': 5}
        self.client.post(reverse('student_review_add'), data)
        self.assertFalse(Review.objects.filter(user=self.student, item=self.item).exists())
        order = self.place()
        Order.objects.filter(pk=order.pk).update(status='picked_up')
        self.client.post(reverse('student_review_add'), data)
        self.assertTrue(Review.objects.filter(user=self.student, item=self.item).exists())

    def test_order_pages_render(self, _):
        order = self.place()
        for name in ('cart', 'my_orders'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        self.assertContains(self.client.get(reverse('item_detail', args=[self.item.pk])), 'Add to cart')
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(reverse('owner_orders')), f'#{order.pk}')
