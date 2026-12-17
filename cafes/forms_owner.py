from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django import forms


CAFE_DAY_OPTIONS = (
    'Monday–Friday',
    'Monday–Saturday',
    'Monday–Sunday',
    'Saturday–Sunday',
)


def positive_id(value):
    try:
        value = int(value)
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


class CafeEditForm(forms.Form):
    name = forms.CharField(required=False)
    department = forms.CharField(required=False)
    location = forms.CharField(required=False)
    timings = forms.CharField(required=False)
    days = forms.CharField(required=False)
    description = forms.CharField(required=False)

    def clean(self):
        cleaned_data = super().clean()
        for field in ('name', 'department', 'location', 'timings'):
            value = cleaned_data.get(field, '')
            if value == '' or len(value) > 150:
                self.add_error(
                    None,
                    '{} is required (max 150 characters).'.format(
                        field.capitalize(),
                    ),
                )

        days = cleaned_data.get('days', '')
        if days and days not in CAFE_DAY_OPTIONS:
            self.add_error(None, 'Please choose the days from the list.')

        description = cleaned_data.get('description', '')
        if len(description) > 500:
            self.add_error(
                None,
                'Description can be at most 500 characters.',
            )
        return cleaned_data


class MenuItemForm(forms.Form):
    name = forms.CharField(required=False)
    price = forms.CharField(required=False)
    category = forms.CharField(required=False)
    description = forms.CharField(required=False)

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get('name', '')
        if name == '' or len(name) > 100:
            self.add_error(None, 'Item name is required (max 100 characters).')

        price_text = cleaned_data.get('price', '')
        try:
            price = Decimal(price_text)
        except (InvalidOperation, ValueError):
            price = None

        if (
            price is None
            or not price.is_finite()
            or price <= 0
            or price > 100000
        ):
            self.add_error(
                None,
                'Price must be greater than 0 and at most 100000.',
            )
        else:
            try:
                cleaned_data['price'] = price.quantize(
                    Decimal('0.01'),
                    rounding=ROUND_HALF_UP,
                )
            except InvalidOperation:
                self.add_error(
                    None,
                    'Price must be greater than 0 and at most 100000.',
                )

        category = cleaned_data.get('category', '')
        if category == '' or len(category) > 50:
            self.add_error(None, 'Category is required (max 50 characters).')

        description = cleaned_data.get('description', '')
        if len(description) > 500:
            self.add_error(
                None,
                'Description can be at most 500 characters.',
            )
        return cleaned_data
