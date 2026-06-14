from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import UserProfile
from volunteers.models import VolunteerProfile

class UserForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control form-control-custom'}))
    last_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control form-control-custom'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control form-control-custom'}))
    username = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control form-control-custom'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control form-control-custom'}))
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password']
        
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email

class UserProfileForm(forms.ModelForm):
    phone_number = forms.CharField(required=True, widget=forms.TextInput(attrs={'class': 'form-control form-control-custom'}))
    profile_photo = forms.ImageField(required=False, widget=forms.FileInput(attrs={'class': 'form-control form-control-custom', 'accept': 'image/*'}))
    
    class Meta:
        model = UserProfile
        fields = ['phone_number', 'profile_photo']

class VolunteerProfileForm(forms.ModelForm):
    class Meta:
        model = VolunteerProfile
        fields = [
            'gender', 'date_of_birth', 'address', 'city', 'state', 'pincode',
            'education', 'occupation', 'skills', 'interests', 'availability',
            'emergency_contact_name', 'emergency_contact_number', 'resume'
        ]
        widgets = {
            'gender': forms.Select(attrs={'class': 'form-select form-control-custom'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control form-control-custom', 'type': 'date'}),
            'address': forms.Textarea(attrs={'class': 'form-control form-control-custom', 'rows': 3}),
            'city': forms.TextInput(attrs={'class': 'form-control form-control-custom'}),
            'state': forms.TextInput(attrs={'class': 'form-control form-control-custom'}),
            'pincode': forms.TextInput(attrs={'class': 'form-control form-control-custom'}),
            'education': forms.TextInput(attrs={'class': 'form-control form-control-custom'}),
            'occupation': forms.TextInput(attrs={'class': 'form-control form-control-custom'}),
            'skills': forms.Textarea(attrs={'class': 'form-control form-control-custom', 'rows': 2, 'placeholder': 'e.g. Teaching, Gardening, Counseling'}),
            'interests': forms.Textarea(attrs={'class': 'form-control form-control-custom', 'rows': 2, 'placeholder': 'e.g. Environmentalism, Youth mentoring'}),
            'availability': forms.Select(attrs={'class': 'form-select form-control-custom'}),
            'emergency_contact_name': forms.TextInput(attrs={'class': 'form-control form-control-custom'}),
            'emergency_contact_number': forms.TextInput(attrs={'class': 'form-control form-control-custom'}),
            'resume': forms.FileInput(attrs={'class': 'form-control form-control-custom', 'accept': '.pdf,.doc,.docx'}),
        }

class UserUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control form-control-custom'}))
    last_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control form-control-custom'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control form-control-custom'}))
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']

class VolunteerAdminUpdateForm(forms.ModelForm):
    class Meta:
        model = VolunteerProfile
        fields = ['status']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select form-control-custom'}),
        }

class NGOAdminUserForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control form-control-custom'}))
    last_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control form-control-custom'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control form-control-custom'}))
    username = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control form-control-custom'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control form-control-custom'}))
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password']
        
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email
