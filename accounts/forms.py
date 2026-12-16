from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from .models import User


def valid_name(value):
    if not value or len(value) > 100:
        return False

    expecting_letter = True
    for character in value:
        if character.isalpha():
            if expecting_letter:
                expecting_letter = False
        elif character in " .'-":
            if expecting_letter:
                return False
            expecting_letter = True
        else:
            return False
    return not expecting_letter


class LoginForm(forms.Form):
    email = forms.CharField(required=False)
    password = forms.CharField(required=False, strip=False)

    def clean_email(self):
        return self.cleaned_data['email'].strip()

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get('email') or not cleaned_data.get('password'):
            self.add_error(None, 'Email and password are required.')
        return cleaned_data


class SignupForm(forms.Form):
    name = forms.CharField(required=False)
    email = forms.CharField(required=False)
    password = forms.CharField(required=False, strip=False)
    confirm_password = forms.CharField(required=False, strip=False)
    role = forms.CharField(required=False, strip=False)

    def clean_name(self):
        return self.cleaned_data['name'].strip()

    def clean_email(self):
        return self.cleaned_data['email'].strip()

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get('name', '')
        email = cleaned_data.get('email', '')
        password = cleaned_data.get('password', '')
        confirm_password = cleaned_data.get('confirm_password', '')
        role = cleaned_data.get('role', '')
        errors = []

        if not valid_name(name):
            errors.append(
                'Enter a valid name using letters, spaces, apostrophes, hyphens or periods (max 100 characters).'
            )

        try:
            validate_email(email)
            valid_email = len(email) <= 150
        except ValidationError:
            valid_email = False
        if not valid_email:
            errors.append('Enter a valid email address.')

        if len(password.encode('utf-8')) < 8:
            errors.append('Password must be at least 8 characters.')
        if password != confirm_password:
            errors.append('Passwords do not match.')
        if role not in ('student', 'owner'):
            errors.append('Invalid role.')

        if not errors and User.objects.filter(email=email).exists():
            errors.append('That email is already registered.')

        for error in errors:
            self.add_error(None, error)
        return cleaned_data
