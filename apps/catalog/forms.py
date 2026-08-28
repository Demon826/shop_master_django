from django import forms
from .models import Review


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.HiddenInput(attrs={'id': 'id_rating_input', 'value': '5'}),
            'comment': forms.Textarea(attrs={
                'class': 'form-control rounded-3 p-3',
                'rows': 4,
                'placeholder': 'Поделитесь впечатлениями о товаре: качество, удобство, доставка...',
                'required': True
            }),
        }