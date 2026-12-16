from django import forms


class ReviewSaveForm(forms.Form):
    item_id = forms.IntegerField(min_value=1)
    rating = forms.IntegerField(min_value=1, max_value=5)
    comment = forms.CharField(required=False, max_length=500, strip=True)


class ReviewDeleteForm(forms.Form):
    item_id = forms.IntegerField(min_value=1)
