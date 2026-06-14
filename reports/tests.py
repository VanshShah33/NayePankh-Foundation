import datetime
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from volunteers.models import VolunteerProfile
from events.models import Event
from attendance.models import Attendance

class ReportSystemTests(TestCase):
    def setUp(self):
        # Create a standard user/volunteer
        self.user = User.objects.create_user(
            username='johndoe',
            email='johndoe@example.com',
            password='Password123',
            first_name='John',
            last_name='Doe'
        )
        self.volunteer = VolunteerProfile.objects.create(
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
        
        # Create an admin user (needed to access Report views since they use AdminRequiredMixin)
        self.admin = User.objects.create_superuser(
            username='adminuser',
            email='admin@example.com',
            password='AdminPassword123'
        )

        # Create an event
        self.event = Event.objects.create(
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

        # Create an attendance record
        self.attendance = Attendance.objects.create(
            volunteer=self.user,
            event=self.event,
            date=datetime.date.today(),
            status='present',
            check_in_time=datetime.datetime.now(),
            check_out_time=datetime.datetime.now() + datetime.timedelta(hours=3)
        )

    def test_report_dashboard_access_for_admin(self):
        """Verify report dashboard access for authenticated admin."""
        self.client.login(username='adminuser', password='AdminPassword123')
        response = self.client.get(reverse('reports:report_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'reports/report_dashboard.html')

    def test_report_dashboard_access_denied_for_volunteer(self):
        """Verify report dashboard redirects volunteer user."""
        self.client.login(username='johndoe', password='Password123')
        response = self.client.get(reverse('reports:report_dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_export_report_pdf_format(self):
        """Verify exporting volunteer report in PDF format works and returns the PDF."""
        self.client.login(username='adminuser', password='AdminPassword123')
        response = self.client.get(reverse('reports:export_report') + "?report_type=volunteer&format=pdf")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')

    def test_export_report_csv_format(self):
        """Verify exporting attendance report in CSV format works."""
        self.client.login(username='adminuser', password='AdminPassword123')
        response = self.client.get(reverse('reports:export_report') + "?report_type=attendance&format=csv")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv')

    def test_export_report_excel_format(self):
        """Verify exporting event report in Excel format works."""
        self.client.login(username='adminuser', password='AdminPassword123')
        response = self.client.get(reverse('reports:export_report') + "?report_type=event&format=excel")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

    def test_legacy_url_mapping_reports_export_works(self):
        """Verify the legacy/cached /reports/export/ path works and resolves correctly."""
        self.client.login(username='adminuser', password='AdminPassword123')
        response = self.client.get('/reports/export/?report_type=volunteer&format=pdf&event=3&volunteer=2&attendance_status=present')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
