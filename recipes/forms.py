from django import forms
from .models import UploadedImage


class ImageUploadForm(forms.ModelForm):
    """Form for uploading ingredient images."""

    class Meta:
        model = UploadedImage
        fields = ['image']
        widgets = {
            'image': forms.FileInput(attrs={
                'accept': 'image/*',
                'class': 'file-input',
            })
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            # Validate file size (max 10MB)
            if image.size > 10 * 1024 * 1024:
                raise forms.ValidationError('Image file too large ( > 10MB )')

            # Validate file type
            valid_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
            if image.content_type not in valid_types:
                raise forms.ValidationError(
                    'Unsupported file type. Please upload JPEG, PNG, GIF, or WebP.'
                )
        return image


class IngredientForm(forms.Form):
    """Form for editing ingredients."""
    ingredients = forms.CharField(
        widget=forms.Textarea(attrs={
            'placeholder': 'Enter ingredients separated by commas',
            'rows': 3,
            'class': 'ingredient-textarea',
        }),
        help_text='Enter ingredients separated by commas'
    )
