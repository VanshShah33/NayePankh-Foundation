"""
Tests for the attendance app:
  - Attendance model (unique constraint, auto total_hours)
  - AttendanceDashboard view (admin only)
  - MarkAttendance view (admin only)
  - QR scan check-in flow (any authenticated user)
"""
import datetime
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User

from attendance.models import Attendance
from events.models import Event, EventRegistration
from volunteers.models import VolunteerProfile


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_event(status='upcoming'):
    return Event.objects.create(
        name='Health Camp',
        description='Community health camp',
        category='health',
        date=datetime.date.today(),
        start_time=datetime.time(9, 0),
        end_time=datetime.time(13, 0),
        location='Community Hall',
        address='Sector 10, Noida',
        required_volunteers=10,
        status=status,
    )


def make_volunteer(username='vol1', status='active'):
    user = User.objects.create_user(
        username=username, email=f'{username}@test.com', password='TestPass123',
        first_name='Vol', last_name='Test',
    )
    user.profile.is_verified = True
    user.profile.save()
    VolunteerProfile.objects.create(
        user=user, gender='M',
        date_of_birth=datetime.date(1998, 3, 20),
        address='Addr', city='Noida', state='UP', pincode='201301',
        education='BSc', occupation='Student',
        skills='First Aid', interests='Health',
        availability='weekends',
        emergency_contact_name='EC', emergency_contact_number='9000000003',
        status=status,
    )
    return user


def make_admin(username='admin1'):
    user = User.objects.create_superuser(
        username=username, email=f'{username}@test.com', password='AdminPass123'
    )
    return user


# ── Model Tests ───────────────────────────────────────────────────────────────

class AttendanceModelTests(TestCase):

    def setUp(self):
        self.vol_user = make_volunteer()
        self.event = make_event()

    def test_create_attendance_record(self):
        att = Attendance.objects.create(
            volunteer=self.vol_user,
            event=self.event,
            date=datetime.date.today(),
            status='present',
        )
        self.assertEqual(att.status, 'present')
        self.assertEqual(att.total_hours, 0.0)

    def test_total_hours_auto_calculated(self):
        now = datetime.datetime.now()
        att = Attendance.objects.create(
            volunteer=self.vol_user,
            event=self.event,
            date=datetime.date.today(),
            status='present',
            check_in_time=now,
            check_out_time=now + datetime.timedelta(hours=4),
        )
        self.assertAlmostEqual(float(att.total_hours), 4.0, places=1)

    def test_unique_together_volunteer_event_date(self):
        from django.db import IntegrityError
        today = datetime.date.today()
        Attendance.objects.create(
            volunteer=self.vol_user, event=self.event, date=today, status='present'
        )
        with self.assertRaises(IntegrityError):
            Attendance.objects.create(
                volunteer=self.vol_user, event=self.event, date=today, status='absent'
            )

    def test_str_representation(self):
        att = Attendance.objects.create(
            volunteer=self.vol_user,
            event=self.event,
            date=datetime.date.today(),
            status='present',
        )
        self.assertIn(self.vol_user.username, str(att))
        self.assertIn(self.event.name, str(att))

    def test_total_hours_zero_if_checkout_before_checkin(self):
        now = datetime.datetime.now()
        att = Attendance.objects.create(
            volunteer=self.vol_user,
            event=self.event,
            date=datetime.date.today(),
            status='present',
            check_in_time=now,
            check_out_time=now - datetime.timedelta(hours=1),  # invalid
        )
        self.assertEqual(float(att.total_hours), 0.0)


# ── Dashboard View Tests ──────────────────────────────────────────────────────

class AttendanceDashboardViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.admin = make_admin()

    def test_dashboard_accessible_to_admin(self):
        self.client.login(username='admin1', password='AdminPass123')
        response = self.client.get(reverse('attendance:attendance_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'attendance/attendance_dashboard.html')

    def test_dashboard_blocked_for_anonymous(self):
        response = self.client.get(reverse('attendance:attendance_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_dashboard_blocked_for_volunteer(self):
        make_volunteer()
        self.client.login(username='vol1', password='TestPass123')
        response = self.client.get(reverse('attendance:attendance_dashboard'))
        self.assertEqual(response.status_code, 302)


# ── Mark Attendance View Tests ────────────────────────────────────────────────

class MarkAttendanceViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.admin = make_admin()
        self.client.login(username='admin1', password='AdminPass123')
        self.event = make_event()
        self.vol_user = make_volunteer()
        EventRegistration.objects.create(
            volunteer=self.vol_user, event=self.event, status='assigned'
        )

    def test_mark_attendance_get_with_event(self):
        response = self.client.get(
            reverse('attendance:mark_attendance') + f'?event={self.event.pk}'
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'attendance/mark_attendance.html')

    def test_mark_attendance_post_creates_record(self):
        today = datetime.date.today().isoformat()
        data = {
            'event_id': self.event.pk,
            'date': today,
            f'status_{self.vol_user.pk}': 'present',
        }
        self.client.post(reverse('attendance:mark_attendance'), data)
        self.assertTrue(
            Attendance.objects.filter(
                volunteer=self.vol_user,
                event=self.event,
                status='present',
            ).exists()
        )


# ── QR Scan View Tests ────────────────────────────────────────────────────────

class QRScanViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.event = make_event()
        self.vol_user = make_volunteer()
        EventRegistration.objects.create(
            volunteer=self.vol_user, event=self.event, status='assigned'
        )

    def test_qr_scan_page_loads_for_assigned_volunteer(self):
        self.client.login(username='vol1', password='TestPass123')
        response = self.client.get(
            reverse('attendance:qr_scan', kwargs={'event_id': self.event.event_id})
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'attendance/qr_scan_confirm.html')

    def test_qr_scan_redirects_anonymous(self):
        response = self.client.get(
            reverse('attendance:qr_scan', kwargs={'event_id': self.event.event_id})
        )
        self.assertEqual(response.status_code, 302)

    def test_qr_scan_invalid_event_returns_404(self):
        self.client.login(username='vol1', password='TestPass123')
        response = self.client.get(
            reverse('attendance:qr_scan', kwargs={'event_id': 'NP-EVT-9999-99999'})
        )
        self.assertEqual(response.status_code, 404)
