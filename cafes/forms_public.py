import re
from decimal import Decimal, InvalidOperation

from django import forms


class SearchForm(forms.Form):
    q = forms.CharField(required=False)
    max_price = forms.CharField(required=False, strip=False)
    min_rating = forms.CharField(required=False, strip=False)

    def clean_max_price(self):
        value = self.cleaned_data['max_price']
        if value == '':
            return None

        numeric_value = value.strip()
        if not re.fullmatch(
            r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?',
            numeric_value,
        ):
            return None

        try:
            price = Decimal(numeric_value)
        except InvalidOperation:
            return None

        if not price.is_finite() or price < 0:
            return None
        return price

    def clean_min_rating(self):
        value = self.cleaned_data['min_rating']
        if not re.fullmatch(r'[0-9]+', value):
            return None

        rating = int(value)
        return rating if 1 <= rating <= 5 else None
