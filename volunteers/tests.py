"""
Tests for the volunteers app:
  - VolunteerProfile auto-ID generation
  - Reputation points / tier calculation
  - Achievement badge logic
  - Admin-only views (volunteer list, detail, delete, approve/reject)
  - Volunteer-only views (profile, profile edit, ID card)
"""
import datetime
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User

from volunteers.models import VolunteerProfile
from accounts.models import UserProfile


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_volunteer(username='vol1', email='vol1@test.com', status='active'):
    user = User.objects.create_user(
        username=username, email=email,
        password='TestPass123',
        first_name='Test', last_name='Volunteer',
    )
    user.profile.is_verified = True
    user.profile.save()
    vol = VolunteerProfile.objects.create(
        user=user,
        gender='M',
        date_of_birth=datetime.date(1998, 6, 15),
        address='123 Volunteer Lane',
        city='Noida',
        state='Uttar Pradesh',
        pincode='201301',
        education='B.Tech',
        occupation='Student',
        skills='Teaching, Communication',
        interests='Education, Environment',
        availability='weekends',
        emergency_contact_name='Parent',
        emergency_contact_number='9000000001',
        status=status,
    )
    return user, vol


def make_admin(username='admin1', superuser=False):
    if superuser:
        user = User.objects.create_superuser(
            username=username, email=f'{username}@test.com', password='AdminPass123'
        )
    else:
        user = User.objects.create_user(
            username=username, email=f'{username}@test.com', password='AdminPass123'
        )
        user.profile.role = 'ngo_admin'
        user.profile.is_verified = True
        user.profile.save()
    return user


# ── Model Tests ───────────────────────────────────────────────────────────────

class VolunteerProfileModelTests(TestCase):

    def setUp(self):
        self.user, self.vol = make_volunteer()

    def test_volunteer_id_auto_generated(self):
        year = datetime.datetime.now().year
        self.assertTrue(self.vol.volunteer_id.startswith(f'NP-VOL-{year}-'))

    def test_volunteer_id_sequential(self):
        user2, vol2 = make_volunteer('vol2', 'vol2@test.com')
        num1 = int(self.vol.volunteer_id.split('-')[-1])
        num2 = int(vol2.volunteer_id.split('-')[-1])
        self.assertEqual(num2, num1 + 1)

    def test_reputation_points_start_at_zero(self):
        self.assertEqual(self.vol.reputation_points, 0)

    def test_reputation_tier_bronze_by_default(self):
        self.assertEqual(self.vol.reputation_tier, 'Bronze')

    def test_new_wings_badge_when_no_activity(self):
        badges = self.vol.achievement_badges
        self.assertEqual(len(badges), 1)
        self.assertEqual(badges[0]['name'], 'New Wings')

    def test_attendance_rate_100_when_no_records(self):
        self.assertEqual(self.vol.attendance_rate, 100.0)

    def test_total_hours_zero_when_no_attendance(self):
        self.assertEqual(self.vol.total_hours, 0.0)

    def test_str_representation(self):
        self.assertIn(self.vol.volunteer_id, str(self.vol))


# ── Admin View Tests ──────────────────────────────────────────────────────────

class VolunteerAdminViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.admin = make_admin('admin1')
        self.client.login(username='admin1', password='AdminPass123')
        self.user, self.vol = make_volunteer()

    def test_volunteer_list_accessible_to_admin(self):
        response = self.client.get(reverse('volunteers:volunteer_list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'volunteers/volunteer_list.html')

    def test_volunteer_list_search(self):
        response = self.client.get(
            reverse('volunteers:volunteer_list') + '?search=Noida'
        )
        self.assertEqual(response.status_code, 200)

    def test_volunteer_detail_accessible_to_admin(self):
        response = self.client.get(
            reverse('volunteers:volunteer_detail', kwargs={'pk': self.vol.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'volunteers/volunteer_detail.html')

    def test_volunteer_status_update_via_post(self):
        response = self.client.post(
            reverse('volunteers:volunteer_detail', kwargs={'pk': self.vol.pk}),
            {'status': 'inactive'},
        )
        self.assertRedirects(
            response,
            reverse('volunteers:volunteer_detail', kwargs={'pk': self.vol.pk}),
        )
        self.vol.refresh_from_db()
        self.assertEqual(self.vol.status, 'inactive')

    def test_approve_volunteer_quick_view(self):
        self.vol.status = 'pending'
        self.vol.save()
        self.client.post(
            reverse('volunteers:approve_volunteer_quick', kwargs={'pk': self.vol.pk}),
            {'action': 'approve'},
        )
        self.vol.refresh_from_db()
        self.assertEqual(self.vol.status, 'active')

    def test_reject_volunteer_quick_view(self):
        self.client.post(
            reverse('volunteers:reject_volunteer_quick', kwargs={'pk': self.vol.pk}),
        )
        self.vol.refresh_from_db()
        self.assertEqual(self.vol.status, 'inactive')

    def test_volunteer_delete(self):
        vol_pk = self.vol.pk
        user_pk = self.user.pk
        self.client.post(
            reverse('volunteers:volunteer_delete', kwargs={'pk': vol_pk})
        )
        self.assertFalse(User.objects.filter(pk=user_pk).exists())

    def test_volunteer_id_card_accessible_to_admin(self):
        response = self.client.get(
            reverse('volunteers:volunteer_id_card', kwargs={'pk': self.vol.pk})
        )
        self.assertEqual(response.status_code, 200)


# ── Volunteer Self-Service View Tests ─────────────────────────────────────────

class VolunteerSelfServiceTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.user, self.vol = make_volunteer()
        self.client.login(username='vol1', password='TestPass123')

    def test_my_profile_view(self):
        response = self.client.get(reverse('volunteers:my_profile'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'volunteers/my_profile.html')

    def test_my_profile_edit_get(self):
        response = self.client.get(reverse('volunteers:my_profile_edit'))
        self.assertEqual(response.status_code, 200)

    def test_my_id_card_view(self):
        response = self.client.get(reverse('volunteers:my_id_card'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'volunteers/digital_id_card.html')


# ── Access Control Tests ──────────────────────────────────────────────────────

class VolunteerAccessControlTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.user, self.vol = make_volunteer()

    def test_volunteer_list_blocked_for_volunteer(self):
        self.client.login(username='vol1', password='TestPass123')
        response = self.client.get(reverse('volunteers:volunteer_list'))
        # Should redirect to dashboard (no permission)
        self.assertEqual(response.status_code, 302)

    def test_volunteer_list_blocked_for_anonymous(self):
        response = self.client.get(reverse('volunteers:volunteer_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)
