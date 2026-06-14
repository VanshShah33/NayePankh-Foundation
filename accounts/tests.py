import datetime
from django.test import TestCase
from django.contrib.auth.models import User
from accounts.models import UserProfile
from volunteers.models import VolunteerProfile
from events.models import Event

class VolunteerSystemTests(TestCase):
    def setUp(self):
        # Create a standard user
        self.user = User.objects.create_user(
            username='johndoe',
            email='johndoe@example.com',
            password='Password123',
            first_name='John',
            last_name='Doe'
        )
        
        # Create a superuser
        self.admin = User.objects.create_superuser(
            username='adminuser',
            email='admin@example.com',
            password='AdminPassword123'
        )

    def test_user_profile_creation_signal(self):
        """Test that UserProfile is automatically created on User save."""
        self.assertIsNotNone(self.user.profile)
        self.assertEqual(self.user.profile.role, 'volunteer')
        self.assertFalse(self.user.profile.is_verified)
        
        # Superuser should be super_admin
        self.assertEqual(self.admin.profile.role, 'super_admin')

    def test_volunteer_profile_id_generation(self):
        """Test that VolunteerProfile generates a volunteer_id upon save."""
        volunteer = VolunteerProfile.objects.create(
            user=self.user,
            gender='M',
            date_of_birth=datetime.date(1995, 5, 15),
            address='123 Main Street',
            city='Noida',
            state='Uttar Pradesh',
            pincode='201301',
            education='Bachelor of Technology',
            occupation='Student',
            skills='Teaching, Public Speaking',
            interests='Education drives',
            availability='weekends',
            emergency_contact_name='Jane Doe',
            emergency_contact_number='9999999999'
        )
        
        # Verify ID matches pattern: NP-VOL-YYYY-XXXXX
        year = datetime.datetime.now().year
        expected_prefix = f"NP-VOL-{year}-"
        self.assertTrue(volunteer.volunteer_id.startswith(expected_prefix))
        self.assertEqual(len(volunteer.volunteer_id), 17) # NP-VOL-2026-00001 is 17 chars

    def test_event_qr_generation(self):
        """Test that creating an Event automatically generates a unique ID and QR code image."""
        event = Event.objects.create(
            name='Education Drive for Slum Children',
            description='Weekly teaching session',
            category='education',
            date=datetime.date.today(),
            start_time=datetime.time(10, 0),
            end_time=datetime.time(13, 0),
            location='Noida Sector-15',
            address='Noida slums',
            required_volunteers=10
        )
        
        year = datetime.datetime.now().year
        expected_prefix = f"NP-EVT-{year}-"
        self.assertTrue(event.event_id.startswith(expected_prefix))
        self.assertIsNotNone(event.qr_code_image)
        self.assertTrue(event.qr_code_image.name.endswith('.png'))

    def test_anonymous_user_redirect(self):
        """Test that an anonymous user is redirected to the login page when accessing the dashboard."""
        response = self.client.get('/dashboard/')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_attendance_dashboard_view(self):
        """Test that the attendance dashboard loads correctly for an authenticated admin."""
        self.client.login(username='adminuser', password='AdminPassword123')
        response = self.client.get('/dashboard/attendance/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'attendance/attendance_dashboard.html')

    def test_certificate_verify_view(self):
        """Test that the certificate verification page loads successfully."""
        response = self.client.get('/certificates/verify/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'certificates/verify_certificate.html')

    def test_super_admin_required_blocks_volunteer(self):
        """Test that a volunteer is blocked from accessing super admin-only views."""
        self.client.login(username='johndoe', password='Password123')
        response = self.client.get('/dashboard/system-settings/')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/dashboard/', response.url)


