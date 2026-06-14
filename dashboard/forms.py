from django import forms
from .models import ContactMessage

class ContactMessageForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control form-control-custom', 'placeholder': 'Your Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control form-control-custom', 'placeholder': 'Your Email'}),
            'subject': forms.TextInput(attrs={'class': 'form-control form-control-custom', 'placeholder': 'Subject'}),
            'message': forms.Textarea(attrs={'class': 'form-control form-control-custom', 'rows': 5, 'placeholder': 'Your Message'}),
        }
