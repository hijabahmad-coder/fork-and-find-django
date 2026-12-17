from django import forms

from accounts.models import User


def positive_id(value):
    try:
        value = int(value)
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


class AdminCafeteriaAddForm(forms.Form):
    name = forms.CharField(required=False)
    department = forms.CharField(required=False)
    location = forms.CharField(required=False)
    timings = forms.CharField(required=False)

    FIELD_LIMITS = (
        ('name', 100),
        ('department', 100),
        ('location', 150),
        ('timings', 100),
    )

    def clean(self):
        cleaned_data = super().clean()
        for field, limit in self.FIELD_LIMITS:
            value = cleaned_data.get(field, '')
            if not value or len(value) > limit:
                self.add_error(
                    None,
                    '{} is required (max {} characters).'.format(
                        field.capitalize(),
                        limit,
                    ),
                )
        return cleaned_data


class AdminCafeteriaAssignmentForm(forms.Form):
    cafe_id = forms.CharField(required=False, strip=False)
    owner_id = forms.CharField(required=False, strip=False)

    def clean(self):
        cleaned_data = super().clean()
        if 'owner_id' not in self.data:
            self.add_error(None, 'Invalid request.')
            return cleaned_data

        cafe_id = positive_id(cleaned_data.get('cafe_id'))
        owner_id_value = cleaned_data.get('owner_id', '')
        owner_id = None if owner_id_value == '' else positive_id(owner_id_value)

        if cafe_id is None or (
            owner_id_value != '' and owner_id is None
        ):
            self.add_error(None, 'Invalid request.')
            return cleaned_data

        owner = None
        if owner_id is not None:
            owner = User.objects.filter(
                user_id=owner_id,
                role='owner',
                is_approved=True,
            ).first()
            if owner is None:
                self.add_error(None, 'That user is not an approved owner.')
                return cleaned_data

        cleaned_data['cafe_id'] = cafe_id
        cleaned_data['owner'] = owner
        return cleaned_data


class AdminOwnerActionForm(forms.Form):
    user_id = forms.CharField(required=False, strip=False)
    action = forms.CharField(required=False, strip=False)
    reason = forms.CharField(required=False, strip=True, max_length=500)

    def clean(self):
        cleaned_data = super().clean()
        user_id = positive_id(cleaned_data.get('user_id'))
        action = cleaned_data.get('action', '')

        if user_id is None or action not in ('approve', 'reject'):
            self.add_error(None, 'Invalid request.')
            return cleaned_data

        if action == 'reject' and not cleaned_data.get('reason'):
            self.add_error(None, 'Enter a rejection reason.')

        cleaned_data['user_id'] = user_id
        return cleaned_data


class AdminCafeteriaDeleteForm(forms.Form):
    cafe_id = forms.CharField(required=False, strip=False)

    def clean(self):
        cleaned_data = super().clean()
        cafe_id = positive_id(cleaned_data.get('cafe_id'))
        if cafe_id is None:
            self.add_error(None, 'Invalid request.')
            return cleaned_data
        cleaned_data['cafe_id'] = cafe_id
        return cleaned_data


class AdminReviewDeleteForm(forms.Form):
    review_id = forms.CharField(required=False, strip=False)

    def clean(self):
        cleaned_data = super().clean()
        review_id = positive_id(cleaned_data.get('review_id'))
        if review_id is None:
            self.add_error(None, 'Invalid request.')
            return cleaned_data
        cleaned_data['review_id'] = review_id
        return cleaned_data
