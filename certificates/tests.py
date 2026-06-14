"""
Tests for the certificates app:
  - Certificate model (auto certificate_number, auto verification_code)
  - VerifyCertificate public page
  - CertificateList admin view (admin only)
  - GenerateCertificate (admin only) 
  - DownloadCertificate (owner or admin)
  - BulkCertificate (admin only)
"""
import datetime
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User

from certificates.models import Certificate
from events.models import Event, EventRegistration
from volunteers.models import VolunteerProfile
from attendance.models import Attendance


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_event(status='completed', date=None):
    return Event.objects.create(
        name='Tree Plantation',
        description='City wide planting drive',
        category='tree',
        date=date or datetime.date.today() - datetime.timedelta(days=3),
        start_time=datetime.time(8, 0),
        end_time=datetime.time(12, 0),
        location='City Park',
        address='City Park, Delhi',
        required_volunteers=10,
        status=status,
    )


def make_volunteer(username='vol1', status='active'):
    user = User.objects.create_user(
        username=username, email=f'{username}@test.com', password='TestPass123',
        first_name='Vol', last_name='One',
    )
    user.profile.is_verified = True
    user.profile.save()
    VolunteerProfile.objects.create(
        user=user, gender='F',
        date_of_birth=datetime.date(1999, 5, 10),
        address='Street', city='Delhi', state='Delhi', pincode='110001',
        education='BA', occupation='Teacher',
        skills='Design', interests='Environment',
        availability='flexible',
        emergency_contact_name='EC', emergency_contact_number='9000000004',
        status=status,
    )
    return user


def make_admin(username='admin1'):
    return User.objects.create_superuser(
        username=username, email=f'{username}@test.com', password='AdminPass123'
    )


def make_certificate(vol_user, event):
    return Certificate.objects.create(
        volunteer=vol_user,
        event=event,
        total_hours=4.0,
    )


# ── Model Tests ───────────────────────────────────────────────────────────────

class CertificateModelTests(TestCase):

    def setUp(self):
        self.vol_user = make_volunteer()
        self.event = make_event()

    def test_certificate_number_auto_generated(self):
        cert = make_certificate(self.vol_user, self.event)
        year = datetime.datetime.now().year
        self.assertTrue(cert.certificate_number.startswith(f'NP-CERT-{year}-'))

    def test_verification_code_auto_generated(self):
        cert = make_certificate(self.vol_user, self.event)
        self.assertIsNotNone(cert.verification_code)
        self.assertEqual(len(cert.verification_code), 8)

    def test_certificate_numbers_are_unique(self):
        event2 = make_event()
        event2.name = 'Second Event'
        event2.save()
        cert1 = make_certificate(self.vol_user, self.event)
        vol2 = make_volunteer('vol2')
        cert2 = make_certificate(vol2, event2)
        self.assertNotEqual(cert1.certificate_number, cert2.certificate_number)

    def test_verification_codes_are_unique(self):
        event2 = make_event()
        cert1 = make_certificate(self.vol_user, self.event)
        vol2 = make_volunteer('vol2')
        cert2 = make_certificate(vol2, event2)
        self.assertNotEqual(cert1.verification_code, cert2.verification_code)

    def test_str_representation(self):
        cert = make_certificate(self.vol_user, self.event)
        self.assertIn(cert.certificate_number, str(cert))
        self.assertIn(self.vol_user.username, str(cert))


# ── Verify Certificate Public View ────────────────────────────────────────────

class VerifyCertificateTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.vol_user = make_volunteer()
        self.event = make_event()
        self.cert = make_certificate(self.vol_user, self.event)

    def test_verify_page_accessible_to_anonymous(self):
        response = self.client.get(reverse('certificates:verify_certificate'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'certificates/verify_certificate.html')

    def test_verify_with_valid_code_returns_certificate(self):
        response = self.client.get(
            reverse('certificates:verify_certificate') + f'?code={self.cert.verification_code}'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context.get('certificate'))

    def test_verify_with_certificate_number_also_works(self):
        response = self.client.get(
            reverse('certificates:verify_certificate') + f'?code={self.cert.certificate_number}'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context.get('certificate'))

    def test_verify_with_invalid_code_returns_none(self):
        response = self.client.get(
            reverse('certificates:verify_certificate') + '?code=XXXXXXXX'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context.get('certificate'))

    def test_verify_with_empty_code_shows_form_only(self):
        response = self.client.get(reverse('certificates:verify_certificate'))
        self.assertFalse(response.context.get('searched', False))


# ── Certificate List Admin View ────────────────────────────────────────────────

class CertificateListViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.admin = make_admin()
        self.vol_user = make_volunteer()
        self.event = make_event()

    def test_list_accessible_to_admin(self):
        self.client.login(username='admin1', password='AdminPass123')
        response = self.client.get(reverse('certificates:certificate_list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'certificates/certificate_list.html')

    def test_list_blocked_for_volunteer(self):
        self.client.login(username='vol1', password='TestPass123')
        response = self.client.get(reverse('certificates:certificate_list'))
        self.assertEqual(response.status_code, 302)

    def test_list_blocked_for_anonymous(self):
        response = self.client.get(reverse('certificates:certificate_list'))
        self.assertEqual(response.status_code, 302)


# ── Download Certificate ───────────────────────────────────────────────────────

class DownloadCertificateTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.admin = make_admin()
        self.vol_user = make_volunteer()
        self.event = make_event()
        self.cert = make_certificate(self.vol_user, self.event)

    def test_owner_cannot_download_without_pdf(self):
        """Certificate with no pdf_file → 404 even for the owner."""
        self.client.login(username='vol1', password='TestPass123')
        response = self.client.get(
            reverse('certificates:download_certificate', kwargs={'pk': self.cert.pk})
        )
        self.assertEqual(response.status_code, 404)

    def test_other_volunteer_cannot_download(self):
        other = make_volunteer('vol2')
        self.client.login(username='vol2', password='TestPass123')
        response = self.client.get(
            reverse('certificates:download_certificate', kwargs={'pk': self.cert.pk})
        )
        self.assertEqual(response.status_code, 404)

    def test_anonymous_redirected_on_download(self):
        response = self.client.get(
            reverse('certificates:download_certificate', kwargs={'pk': self.cert.pk})
        )
        self.assertEqual(response.status_code, 302)


# ── Bulk Certificate View ─────────────────────────────────────────────────────

class BulkCertificateViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.admin = make_admin()
        self.client.login(username='admin1', password='AdminPass123')
        self.event = make_event()
        self.vol_user = make_volunteer()
        EventRegistration.objects.create(
            volunteer=self.vol_user, event=self.event, status='completed'
        )

    def test_bulk_page_loads(self):
        response = self.client.get(reverse('certificates:bulk_certificate'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'certificates/bulk_certificate.html')

    def test_bulk_page_with_event_filter_shows_eligible_volunteers(self):
        response = self.client.get(
            reverse('certificates:bulk_certificate') + f'?event={self.event.pk}'
        )
        self.assertEqual(response.status_code, 200)
        # volunteers_data should contain our eligible volunteer
        self.assertIn(
            self.vol_user,
            [reg.volunteer for reg in response.context['volunteers_data']]
        )

    def test_bulk_generate_creates_certificates(self):
        self.client.post(
            reverse('certificates:bulk_certificate'),
            {
                'event_id': self.event.pk,
                'volunteer_ids': [self.vol_user.pk],
            },
        )
        self.assertTrue(
            Certificate.objects.filter(
                volunteer=self.vol_user, event=self.event
            ).exists()
        )

    def test_bulk_blocked_for_volunteer(self):
        self.client.logout()
        self.client.login(username='vol1', password='TestPass123')
        response = self.client.get(reverse('certificates:bulk_certificate'))
        self.assertEqual(response.status_code, 302)
