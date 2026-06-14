import uuid
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
import datetime


class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('super_admin', 'Super Admin'),
        ('ngo_admin', 'NGO Admin'),
        ('volunteer', 'Volunteer'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='volunteer')
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    profile_photo = models.ImageField(upload_to='profile_photos/', blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"

    @property
    def is_super_admin(self):
        return self.role == 'super_admin' or self.user.is_superuser

    @property
    def is_ngo_admin(self):
        return self.role == 'ngo_admin'

    @property
    def is_volunteer(self):
        return self.role == 'volunteer'


class EmailVerificationToken(models.Model):
    """
    Persistent, DB-backed email verification token.
    Replaces the old session-based approach so verification links work
    across different browsers, devices, and sessions.
    Tokens expire after 24 hours.
    """
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='email_verification_token'
    )
    token = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    TOKEN_EXPIRY_HOURS = 24

    def is_valid(self):
        """Return True if the token is still within its validity window."""
        expiry = self.created_at + datetime.timedelta(hours=self.TOKEN_EXPIRY_HOURS)
        return timezone.now() < expiry

    def refresh(self):
        """Issue a new token value and reset the creation time."""
        self.token = uuid.uuid4()
        self.created_at = timezone.now()
        self.save(update_fields=['token', 'created_at'])

    def __str__(self):
        return f"VerifyToken({self.user.username})"


# ── Signal: auto-create / update UserProfile on User save ────────────────────
@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        role = 'super_admin' if instance.is_superuser else 'volunteer'
        UserProfile.objects.create(user=instance, role=role)
    else:
        if hasattr(instance, 'profile'):
            instance.profile.save()
        else:
            role = 'super_admin' if instance.is_superuser else 'volunteer'
            UserProfile.objects.create(user=instance, role=role)
