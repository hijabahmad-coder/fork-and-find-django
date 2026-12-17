import os
import re
import secrets
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError


MAX_IMAGE_SIZE = 2 * 1024 * 1024
IMAGE_EXTENSIONS = {
    'JPEG': 'jpg',
    'PNG': 'png',
    'WEBP': 'webp',
}
UPLOAD_NAME_PATTERN = re.compile(r'^[a-f0-9]{24}\.(jpg|png|webp)$')


def validate_uploaded_image(uploaded_file):
    if uploaded_file is None:
        return None
    if uploaded_file.size > MAX_IMAGE_SIZE:
        raise ValidationError('The image must be 2 MB or smaller.')

    try:
        with Image.open(uploaded_file) as image:
            extension = IMAGE_EXTENSIONS.get(image.format)
            image.verify()
    except (
        Image.DecompressionBombError,
        OSError,
        SyntaxError,
        UnidentifiedImageError,
        ValueError,
        EOFError,
    ) as error:
        raise ValidationError(
            'Please choose a JPG, PNG or WebP image.',
        ) from error

    if extension is None:
        raise ValidationError('Please choose a JPG, PNG or WebP image.')

    uploaded_file.seek(0)
    return extension


def save_uploaded_image(uploaded_file, extension):
    directory = Path(settings.MEDIA_ROOT)
    if not directory.is_dir() or not os.access(directory, os.W_OK):
        raise ValidationError(
            'The uploads folder is missing or not writable. Ask the site admin to fix it.',
        )

    while True:
        filename = '{}.{}'.format(secrets.token_hex(12), extension)
        path = directory / filename
        try:
            with path.open('xb') as destination:
                for chunk in uploaded_file.chunks():
                    destination.write(chunk)
        except FileExistsError:
            continue
        except OSError as error:
            if path.exists():
                path.unlink()
            raise ValidationError('The image could not be saved.') from error
        return filename


def delete_uploaded_image(filename):
    if not filename or UPLOAD_NAME_PATTERN.fullmatch(filename) is None:
        return

    path = Path(settings.MEDIA_ROOT) / filename
    if path.is_file():
        path.unlink()
