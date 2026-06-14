from django.urls import path
from django.contrib.auth import views as auth_views
from .views import (
    RegisterView, CustomLoginView, CustomLogoutView, VerifyEmailView,
    CustomPasswordResetView, CustomPasswordResetConfirmView, CustomPasswordChangeView,
    VerifyEmailWallView
)

app_name = 'accounts'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', CustomLogoutView.as_view(), name='logout'),
    path('verify-email/', VerifyEmailView.as_view(), name='verify_email'),
    path('verify-email-wall/', VerifyEmailWallView.as_view(), name='verify_email_wall'),
    path('password-change/', CustomPasswordChangeView.as_view(), name='password_change'),
    path('password-reset/', CustomPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='accounts/password_reset_done.html'
    ), name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/', CustomPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password-reset-complete/', auth_views.PasswordResetCompleteView.as_view(
        template_name='accounts/password_reset_complete.html'
    ), name='password_reset_complete'),
]
