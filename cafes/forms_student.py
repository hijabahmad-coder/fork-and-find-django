from django import forms

from .models import MenuItem


class ReviewInputForm(forms.Form):
    item = forms.ModelChoiceField(
        queryset=MenuItem.objects.all(),
        widget=forms.HiddenInput,
    )
    rating = forms.ChoiceField(
        choices=[(rating, '{} star{}'.format(rating, '' if rating == 1 else 's'))
                 for rating in range(1, 6)],
    )
    comment = forms.CharField(
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={'rows': 4}),
    )


class ReviewDeleteForm(forms.Form):
    review_id = forms.IntegerField(min_value=1)
