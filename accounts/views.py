from django.shortcuts import render, redirect
from django.views import View
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    LoginView, PasswordResetView, PasswordResetConfirmView, PasswordChangeView
)
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db import transaction
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from .models import UserProfile, EmailVerificationToken
from .forms import UserForm, UserProfileForm, VolunteerProfileForm, UserUpdateForm
from volunteers.models import VolunteerProfile


# ── Registration ──────────────────────────────────────────────────────────────

class RegisterView(View):
    template_name = 'accounts/register.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard:index')
        return render(request, self.template_name, self._forms())

    def post(self, request):
        user_form = UserForm(request.POST)
        profile_form = UserProfileForm(request.POST, request.FILES)
        volunteer_form = VolunteerProfileForm(request.POST, request.FILES)

        if user_form.is_valid() and profile_form.is_valid() and volunteer_form.is_valid():
            try:
                with transaction.atomic():
                    # 1. Create the User
                    user = user_form.save(commit=False)
                    user.set_password(user_form.cleaned_data['password'])
                    user.save()

                    # 2. Update the auto-created UserProfile
                    user_profile = user.profile
                    user_profile.phone_number = profile_form.cleaned_data['phone_number']
                    if 'profile_photo' in request.FILES:
                        user_profile.profile_photo = request.FILES['profile_photo']
                    user_profile.role = 'volunteer'
                    user_profile.is_verified = False
                    user_profile.save()

                    # 3. Create VolunteerProfile
                    volunteer_profile = volunteer_form.save(commit=False)
                    volunteer_profile.user = user
                    volunteer_profile.status = 'pending'
                    if 'resume' in request.FILES:
                        volunteer_profile.resume = request.FILES['resume']
                    volunteer_profile.save()

                    # 4. Create DB-backed verification token
                    token_obj = EmailVerificationToken.objects.create(user=user)

                verify_url = request.build_absolute_uri(
                    reverse('accounts:verify_email') + f'?token={token_obj.token}'
                )

                # 5. Send verification email
                subject = 'Welcome to NayePankh Foundation – Verify Your Email'
                html_message = render_to_string('emails/welcome_verify.html', {
                    'user': user,
                    'verify_url': verify_url,
                })
                send_mail(
                    subject,
                    strip_tags(html_message),
                    None,           # uses DEFAULT_FROM_EMAIL from settings
                    [user.email],
                    html_message=html_message,
                    fail_silently=True,
                )

                messages.success(
                    request,
                    'Registration successful! A verification link has been sent to your email. '
                    'Please verify before logging in.'
                )
                return redirect('accounts:login')

            except Exception as exc:
                messages.error(request, f'An error occurred during registration: {exc}')
        else:
            messages.error(request, 'Please correct the errors below.')

        return render(request, self.template_name, {
            'user_form': user_form,
            'profile_form': profile_form,
            'volunteer_form': volunteer_form,
        })

    @staticmethod
    def _forms():
        return {
            'user_form': UserForm(),
            'profile_form': UserProfileForm(),
            'volunteer_form': VolunteerProfileForm(),
        }


# ── Email Verification ────────────────────────────────────────────────────────

class VerifyEmailView(View):
    """
    Validates a DB-backed UUID token from the verification link.
    Works across browsers, devices, and sessions (unlike the old session approach).
    Tokens expire after 24 hours.
    """
    def get(self, request):
        raw_token = request.GET.get('token', '').strip()

        if not raw_token:
            messages.error(request, 'Verification link is missing the token.')
            return redirect('accounts:login')

        try:
            token_obj = EmailVerificationToken.objects.select_related('user').get(
                token=raw_token
            )
        except (EmailVerificationToken.DoesNotExist, ValueError):
            messages.error(request, 'Verification link is invalid or has already been used.')
            return redirect('accounts:login')

        if not token_obj.is_valid():
            # Token expired – delete it so the user can request a new one
            token_obj.delete()
            messages.error(
                request,
                'This verification link has expired (valid for 24 hours). '
                'Please register again or contact support.'
            )
            return redirect('accounts:login')

        # Mark the profile as verified and delete the token
        profile = token_obj.user.profile
        profile.is_verified = True
        profile.save(update_fields=['is_verified'])
        token_obj.delete()

        messages.success(request, 'Email verified successfully! You can now log in.')
        return redirect('accounts:login')


class VerifyEmailWallView(LoginRequiredMixin, View):
    template_name = 'accounts/verify_email_wall.html'

    def get(self, request):
        if request.user.profile.is_verified:
            return redirect('dashboard:index')
        return render(request, self.template_name)


# ── Login / Logout ────────────────────────────────────────────────────────────

class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

    def form_invalid(self, form):
        messages.error(self.request, 'Invalid username or password.')
        return super().form_invalid(form)

    def form_valid(self, form):
        user = form.get_user()
        if not user.profile.is_verified and not user.is_superuser:
            messages.warning(
                self.request,
                'Your email is not verified yet. '
                'Please check your inbox for the verification link.'
            )
        messages.success(
            self.request,
            f"Welcome back, {user.get_full_name() or user.username}!"
        )
        return super().form_valid(form)


class CustomLogoutView(View):
    def post(self, request):
        logout(request)
        messages.success(request, 'You have been logged out successfully.')
        return redirect('accounts:login')


# ── Password Management ───────────────────────────────────────────────────────

class CustomPasswordResetView(PasswordResetView):
    template_name = 'accounts/password_reset.html'
    email_template_name = 'emails/password_reset_email.html'
    subject_template_name = 'emails/password_reset_subject.txt'
    success_url = reverse_lazy('accounts:password_reset_done')

    def form_valid(self, form):
        messages.success(
            self.request,
            "We've emailed you instructions for setting your password, "
            "if an account exists with the email you entered."
        )
        return super().form_valid(form)


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/password_reset_confirm.html'
    success_url = reverse_lazy('accounts:password_reset_complete')

    def form_valid(self, form):
        messages.success(self.request, 'Your password has been set. You may now log in.')
        return super().form_valid(form)


class CustomPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = 'accounts/password_change.html'
    success_url = reverse_lazy('dashboard:index')

    def form_valid(self, form):
        messages.success(self.request, 'Your password has been changed successfully.')
        return super().form_valid(form)
