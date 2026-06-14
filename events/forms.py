from django import forms
from .models import Event, EventFeedback, Announcement

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = [
            'name', 'description', 'category', 'date', 'start_time', 'end_time',
            'location', 'address', 'required_volunteers', 'banner', 'organizer_name', 'status'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control form-control-custom'}),
            'description': forms.Textarea(attrs={'class': 'form-control form-control-custom', 'rows': 4}),
            'category': forms.Select(attrs={'class': 'form-select form-control-custom'}),
            'date': forms.DateInput(attrs={'class': 'form-control form-control-custom', 'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control form-control-custom', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control form-control-custom', 'type': 'time'}),
            'location': forms.TextInput(attrs={'class': 'form-control form-control-custom'}),
            'address': forms.Textarea(attrs={'class': 'form-control form-control-custom', 'rows': 2}),
            'required_volunteers': forms.NumberInput(attrs={'class': 'form-control form-control-custom', 'min': 1}),
            'banner': forms.FileInput(attrs={'class': 'form-control form-control-custom', 'accept': 'image/*'}),
            'organizer_name': forms.TextInput(attrs={'class': 'form-control form-control-custom'}),
            'status': forms.Select(attrs={'class': 'form-select form-control-custom'}),
        }

class EventFeedbackForm(forms.ModelForm):
    class Meta:
        model = EventFeedback
        fields = ['rating', 'review']
        widgets = {
            'rating': forms.Select(choices=[(i, f"{i} Stars") for i in range(5, 0, -1)], attrs={'class': 'form-select form-control-custom'}),
            'review': forms.Textarea(attrs={'class': 'form-control form-control-custom', 'rows': 3, 'placeholder': 'Write your review here...'}),
        }

class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ['title', 'content', 'target_audience']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control form-control-custom'}),
            'content': forms.Textarea(attrs={'class': 'form-control form-control-custom', 'rows': 4}),
            'target_audience': forms.Select(attrs={'class': 'form-select form-control-custom'}),
        }
