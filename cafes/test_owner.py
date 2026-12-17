from datetime import timedelta
from io import BytesIO
from pathlib import Path
import tempfile

from PIL import Image
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from cafes.models import Cafeteria, MenuItem, Review


def make_image_upload(name, image_format='JPEG'):
    image = Image.new('RGB', (12, 12), 'green')
    stream = BytesIO()
    image.save(stream, format=image_format)
    content_type = {
        'JPEG': 'image/jpeg',
        'PNG': 'image/png',
        'WEBP': 'image/webp',
    }[image_format]
    return SimpleUploadedFile(name, stream.getvalue(), content_type=content_type)


class OwnerTestCase(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)
        self.owner = User.objects.get(pk=2)
        self.media_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_directory.cleanup)
        media_settings = override_settings(MEDIA_ROOT=self.media_directory.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)


class OwnerPermissionTests(OwnerTestCase):
    def test_owner_pages_require_owner_role(self):
        pages = (
            ('owner_dashboard', ()),
            ('owner_cafe_edit', ()),
            ('owner_menu', ()),
            ('owner_menu_add', ()),
            ('owner_menu_edit', (1,)),
            ('owner_reviews', ()),
        )
        for user_id in (1, 6):
            self.client.force_login(User.objects.get(pk=user_id))
            for name, args in pages:
                with self.subTest(user_id=user_id, name=name):
                    response = self.client.get(reverse(name, args=args))
                    self.assertEqual(response.status_code, 403)
            self.client.logout()

        for name, args in pages:
            with self.subTest(name=name):
                response = self.client.get(reverse(name, args=args))
                self.assertRedirects(
                    response,
                    reverse('login'),
                    fetch_redirect_response=False,
                )

    def test_post_only_owner_actions_reject_get_before_permission_check(self):
        for name in ('owner_menu_delete', 'owner_menu_toggle'):
            with self.subTest(name=name):
                self.assertEqual(
                    self.client.get(reverse(name)).status_code,
                    405,
                )

    def test_pages_without_an_assigned_cafeteria_redirect(self):
        Cafeteria.objects.filter(owner=self.owner).update(owner=None)
        self.client.force_login(self.owner)

        for name, args in (
            ('owner_cafe_edit', ()),
            ('owner_menu', ()),
            ('owner_menu_add', ()),
            ('owner_reviews', ()),
        ):
            with self.subTest(name=name):
                response = self.client.get(reverse(name, args=args))
                self.assertRedirects(response, reverse('owner_dashboard'))


class OwnerWorkspaceTests(OwnerTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def test_dashboard_shows_cafe_counts_and_two_latest_reviews(self):
        Review.objects.filter(pk=1).update(date=timezone.now() + timedelta(days=1))
        Review.objects.filter(pk=2).update(date=timezone.now() - timedelta(days=1))

        response = self.client.get(reverse('owner_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['menu_count'], 3)
        self.assertEqual(response.context['review_count'], 2)
        self.assertEqual(
            [review.review_id for review in response.context['recent_reviews']],
            [1, 2],
        )
        self.assertContains(response, 'Recent reviews')
        self.assertContains(response, 'Biryani Point')

    def test_dashboard_shows_unassigned_state(self):
        Cafeteria.objects.filter(owner=self.owner).update(owner=None)

        response = self.client.get(reverse('owner_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['cafe'])
        self.assertContains(response, 'No cafeteria yet')

    def test_cafe_edit_accepts_webp_based_on_content_and_updates_fields(self):
        response = self.client.post(reverse('owner_cafe_edit'), {
            'name': ' New Cafe ',
            'department': ' Computer Science ',
            'location': ' Main campus ',
            'timings': ' 8:00 AM - 5:00 PM ',
            'days': 'Monday–Friday',
            'description': '',
            'image': make_image_upload('photo.jpg', 'WEBP'),
        })

        self.assertRedirects(response, reverse('owner_dashboard'))
        cafe = Cafeteria.objects.get(pk=1)
        self.assertEqual(cafe.name, 'New Cafe')
        self.assertEqual(cafe.department, 'Computer Science')
        self.assertEqual(cafe.location, 'Main campus')
        self.assertEqual(cafe.timings, '8:00 AM - 5:00 PM')
        self.assertEqual(cafe.days, 'Monday–Friday')
        self.assertIsNone(cafe.description)
        self.assertRegex(cafe.image.name, r'^[a-f0-9]{24}\.webp$')
        self.assertTrue((Path(settings.MEDIA_ROOT) / cafe.image.name).is_file())

    def test_cafe_edit_requires_an_image_and_rejects_fake_or_oversized_files(self):
        cafe = Cafeteria.objects.get(pk=1)
        cafe_data = {
            'name': cafe.name,
            'department': cafe.department,
            'location': cafe.location,
            'timings': cafe.timings,
            'days': '',
            'description': '',
        }

        response = self.client.post(reverse('owner_cafe_edit'), cafe_data)
        self.assertContains(response, 'A cafeteria image is required.')

        response = self.client.post(reverse('owner_cafe_edit'), {
            **cafe_data,
            'image': SimpleUploadedFile(
                'fake.jpg',
                b'this is not an image',
                content_type='image/jpeg',
            ),
        })
        self.assertContains(response, 'Please choose a JPG, PNG or WebP image.')
        self.assertEqual(list(Path(settings.MEDIA_ROOT).iterdir()), [])

        response = self.client.post(reverse('owner_cafe_edit'), {
            **cafe_data,
            'image': SimpleUploadedFile(
                'large.jpg',
                b'x' * (2 * 1024 * 1024 + 1),
                content_type='image/jpeg',
            ),
        })
        self.assertContains(response, 'The image must be 2 MB or smaller.')
        self.assertEqual(list(Path(settings.MEDIA_ROOT).iterdir()), [])

    def test_menu_crud_rounds_price_and_preserves_or_replaces_images(self):
        response = self.client.post(reverse('owner_menu_add'), {
            'name': 'Test meal',
            'price': '10.005',
            'category': 'Snacks',
            'description': '  ',
            'image': make_image_upload('meal.png', 'PNG'),
        })

        self.assertRedirects(response, reverse('owner_menu'))
        item = MenuItem.objects.get(cafe_id=1, name='Test meal')
        self.assertEqual(str(item.price), '10.01')
        self.assertIsNone(item.description)
        original_image = item.image.name
        original_path = Path(settings.MEDIA_ROOT) / original_image
        self.assertTrue(original_path.is_file())

        response = self.client.post(
            reverse('owner_menu_edit', args=[item.item_id]),
            {
                'name': 'Test meal updated',
                'price': '11',
                'category': 'Snacks',
                'description': 'Updated description',
            },
        )
        self.assertRedirects(response, reverse('owner_menu'))
        item.refresh_from_db()
        self.assertEqual(item.name, 'Test meal updated')
        self.assertEqual(item.image.name, original_image)
        self.assertTrue(original_path.is_file())

        response = self.client.post(
            reverse('owner_menu_edit', args=[item.item_id]),
            {
                'name': 'Test meal updated',
                'price': '11',
                'category': 'Snacks',
                'description': 'Updated description',
                'image': make_image_upload('replacement.webp', 'WEBP'),
            },
        )
        self.assertRedirects(response, reverse('owner_menu'))
        item.refresh_from_db()
        self.assertRegex(item.image.name, r'^[a-f0-9]{24}\.webp$')
        self.assertFalse(original_path.exists())
        self.assertTrue((Path(settings.MEDIA_ROOT) / item.image.name).is_file())

    def test_duplicate_menu_item_does_not_leave_an_uploaded_file(self):
        response = self.client.post(reverse('owner_menu_add'), {
            'name': 'Raita',
            'price': '10',
            'category': 'Sides',
            'description': '',
            'image': make_image_upload('duplicate.jpg'),
        })

        self.assertContains(response, 'You already have an item with that name.')
        self.assertEqual(list(Path(settings.MEDIA_ROOT).iterdir()), [])
        self.assertEqual(MenuItem.objects.filter(cafe_id=1, name='Raita').count(), 1)

    def test_menu_validation_runs_before_image_validation(self):
        response = self.client.post(reverse('owner_menu_add'), {
            'name': '',
            'price': '0',
            'category': '',
            'description': '',
            'image': SimpleUploadedFile(
                'fake.jpg',
                b'not an image',
                content_type='image/jpeg',
            ),
        })

        self.assertContains(response, 'Item name is required (max 100 characters).')
        self.assertContains(response, 'Price must be greater than 0 and at most 100000.')
        self.assertNotContains(response, 'Please choose a JPG, PNG or WebP image.')
        self.assertEqual(list(Path(settings.MEDIA_ROOT).iterdir()), [])

    def test_menu_add_and_edit_require_an_image_when_none_exists(self):
        data = {
            'name': 'New meal',
            'price': '10',
            'category': 'Snacks',
            'description': '',
        }
        response = self.client.post(reverse('owner_menu_add'), data)
        self.assertContains(response, 'A food image is required.')
        self.assertEqual(MenuItem.objects.filter(cafe_id=1).count(), 3)

        MenuItem.objects.filter(pk=1).update(image=None)
        response = self.client.post(
            reverse('owner_menu_edit', args=[1]),
            {
                'name': 'Chicken Biryani',
                'price': '250',
                'category': 'Rice',
                'description': '',
            },
        )
        self.assertContains(response, 'A food image is required.')
        self.assertEqual(MenuItem.objects.get(pk=1).name, 'Chicken Biryani')

    def test_menu_list_toggle_delete_and_reviews_are_scoped_to_owner(self):
        response = self.client.get(reverse('owner_menu'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item.item_id for item in response.context['items']],
            [2, 1, 3],
        )
        self.assertContains(response, 'Mark sold out')

        response = self.client.post(
            reverse('owner_menu_toggle'),
            {'item_id': '1'},
        )
        self.assertRedirects(response, reverse('owner_menu'))
        self.assertFalse(MenuItem.objects.get(pk=1).available)

        response = self.client.get(reverse('owner_reviews'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(response.context['reviews'].values_list('review_id', flat=True)),
            {1, 2},
        )

        review = Review.objects.get(pk=1)
        item = review.item
        item.image.name = 'a' * 24 + '.jpg'
        item.image.storage.save(
            item.image.name,
            SimpleUploadedFile('old.jpg', b'old photo'),
        )
        item.save(update_fields=['image'])
        image_path = Path(settings.MEDIA_ROOT) / item.image.name

        response = self.client.post(
            reverse('owner_menu_delete'),
            {'item_id': str(item.item_id)},
        )
        self.assertRedirects(response, reverse('owner_menu'))
        self.assertFalse(MenuItem.objects.filter(pk=item.item_id).exists())
        self.assertFalse(Review.objects.filter(pk=review.review_id).exists())
        self.assertTrue(image_path.is_file())

    def test_owner_cannot_edit_delete_or_toggle_another_cafes_item(self):
        other_item = MenuItem.objects.get(pk=4)
        original_name = other_item.name

        response = self.client.get(
            reverse('owner_menu_edit', args=[other_item.item_id]),
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.content,
            b'403 Forbidden: access denied.',
        )

        response = self.client.post(
            reverse('owner_menu_edit', args=[other_item.item_id]),
            {
                'name': 'Modified by the wrong owner',
                'price': '1',
                'category': 'Snacks',
                'description': '',
            },
        )
        self.assertEqual(response.status_code, 403)

        for action in ('owner_menu_delete', 'owner_menu_toggle'):
            with self.subTest(action=action):
                response = self.client.post(
                    reverse(action),
                    {'item_id': str(other_item.item_id)},
                )
                self.assertEqual(response.status_code, 403)
                self.assertEqual(
                    response.content,
                    b'403 Forbidden: access denied.',
                )

        other_item.refresh_from_db()
        self.assertEqual(other_item.name, original_name)
        self.assertTrue(other_item.available)
        self.assertTrue(MenuItem.objects.filter(pk=other_item.item_id).exists())
