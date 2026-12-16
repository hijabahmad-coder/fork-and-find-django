import io
from types import SimpleNamespace

from PIL import Image
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms import modelform_factory
from django.test import SimpleTestCase

from cafes.models import Cafeteria, MenuItem
from cafes.validators import MAX_IMAGE_SIZE, validate_image_size


class UploadValidationTests(SimpleTestCase):
    models_with_images = (Cafeteria, MenuItem)

    def valid_image(self):
        image_data = io.BytesIO()
        Image.new('RGB', (1, 1)).save(image_data, format='PNG')
        return SimpleUploadedFile(
            'image.png',
            image_data.getvalue(),
            content_type='image/png',
        )

    def test_both_model_forms_use_pillow_image_validation(self):
        for model in self.models_with_images:
            with self.subTest(model=model.__name__):
                form_class = modelform_factory(model, fields=('image',))
                valid_form = form_class(files={'image': self.valid_image()})
                self.assertTrue(valid_form.is_valid(), valid_form.errors)

                invalid_form = form_class(files={
                    'image': SimpleUploadedFile(
                        'not-an-image.png',
                        b'not an image',
                        content_type='image/png',
                    ),
                })
                self.assertFalse(invalid_form.is_valid())
                self.assertIn('image', invalid_form.errors)

    def test_both_image_fields_use_the_size_validator(self):
        for model in self.models_with_images:
            with self.subTest(model=model.__name__):
                self.assertIn(
                    validate_image_size,
                    model._meta.get_field('image').validators,
                )

        validate_image_size(SimpleNamespace(size=MAX_IMAGE_SIZE))
        with self.assertRaises(ValidationError):
            validate_image_size(SimpleNamespace(size=MAX_IMAGE_SIZE + 1))
