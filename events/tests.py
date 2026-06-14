"""
Tests for the events app:
  - Event model (auto-ID, QR code generation)
  - Event CRUD views (admin only)
  - Event registration / apply flow (volunteer)
  - Volunteer assignment / approval / rejection (admin)
  - Feedback submission
  - Announcement creation
"""
import datetime
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User

from events.models import Event, EventRegistration, EventFeedback, Announcement
from volunteers.models import VolunteerProfile
from accounts.models import UserProfile


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_event(name='Test Drive', status='upcoming', date=None):
    return Event.objects.create(
        name=name,
        description='Test event description',
        category='education',
        date=date or datetime.date.today() + datetime.timedelta(days=7),
        start_time=datetime.time(9, 0),
        end_time=datetime.time(13, 0),
        location='Noida Sector-15',
        address='Test address, Noida',
        required_volunteers=5,
        status=status,
    )


def make_volunteer_user(username='vol1', status='active'):
    user = User.objects.create_user(
        username=username, email=f'{username}@test.com',
        password='TestPass123', first_name='Vol', last_name='User',
    )
    user.profile.is_verified = True
    user.profile.save()
    VolunteerProfile.objects.create(
        user=user, gender='F',
        date_of_birth=datetime.date(2000, 1, 1),
        address='Addr', city='Delhi', state='Delhi', pincode='110001',
        education='BA', occupation='Student',
        skills='Teaching', interests='Education',
        availability='weekends',
        emergency_contact_name='EC', emergency_contact_number='9000000002',
        status=status,
    )
    return user


def make_admin(username='adm1'):
    user = User.objects.create_superuser(
        username=username, email=f'{username}@test.com', password='AdminPass123'
    )
    return user


# ── Model Tests ───────────────────────────────────────────────────────────────

class EventModelTests(TestCase):

    def test_event_id_auto_generated(self):
        event = make_event()
        year = datetime.datetime.now().year
        self.assertTrue(event.event_id.startswith(f'NP-EVT-{year}-'))

    def test_event_qr_code_generated(self):
        event = make_event()
        self.assertIsNotNone(event.qr_code_image)
        self.assertTrue(event.qr_code_image.name.endswith('.png'))

    def test_event_str_contains_name_and_id(self):
        event = make_event('Blood Drive')
        self.assertIn('Blood Drive', str(event))
        self.assertIn(event.event_id, str(event))

    def test_event_registration_unique_together(self):
        from django.db import IntegrityError
        event = make_event()
        user = make_volunteer_user()
        EventRegistration.objects.create(volunteer=user, event=event)
        with self.assertRaises(IntegrityError):
            EventRegistration.objects.create(volunteer=user, event=event)


# ── Public Event Views ────────────────────────────────────────────────────────

class EventPublicViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.event = make_event()

    def test_event_list_accessible_to_anonymous(self):
        response = self.client.get(reverse('events:event_list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'events/event_list.html')

    def test_event_detail_accessible_to_anonymous(self):
        response = self.client.get(
            reverse('events:event_detail', kwargs={'pk': self.event.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'events/event_detail.html')

    def test_event_list_search_filter(self):
        response = self.client.get(
            reverse('events:event_list') + '?search=Test Drive'
        )
        self.assertEqual(response.status_code, 200)

    def test_event_list_category_filter(self):
        response = self.client.get(
            reverse('events:event_list') + '?category=education'
        )
        self.assertEqual(response.status_code, 200)


# ── Event Apply Flow ──────────────────────────────────────────────────────────

class EventApplyTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.event = make_event()
        self.vol_user = make_volunteer_user()
        self.client.login(username='vol1', password='TestPass123')

    def test_volunteer_can_apply_for_upcoming_event(self):
        self.client.post(
            reverse('events:event_apply', kwargs={'pk': self.event.pk})
        )
        self.assertTrue(
            EventRegistration.objects.filter(
                volunteer=self.vol_user, event=self.event
            ).exists()
        )

    def test_duplicate_apply_doesnt_create_second_registration(self):
        url = reverse('events:event_apply', kwargs={'pk': self.event.pk})
        self.client.post(url)
        self.client.post(url)
        count = EventRegistration.objects.filter(
            volunteer=self.vol_user, event=self.event
        ).count()
        self.assertEqual(count, 1)

    def test_cannot_apply_for_completed_event(self):
        completed_event = make_event('Old Drive', status='completed',
                                     date=datetime.date.today() - datetime.timedelta(days=10))
        self.client.post(
            reverse('events:event_apply', kwargs={'pk': completed_event.pk})
        )
        self.assertFalse(
            EventRegistration.objects.filter(
                volunteer=self.vol_user, event=completed_event
            ).exists()
        )

    def test_pending_volunteer_cannot_apply(self):
        pending_user = make_volunteer_user('pending1', status='pending')
        self.client.login(username='pending1', password='TestPass123')
        self.client.post(
            reverse('events:event_apply', kwargs={'pk': self.event.pk})
        )
        self.assertFalse(
            EventRegistration.objects.filter(
                volunteer=pending_user, event=self.event
            ).exists()
        )

    def test_anonymous_user_redirected_on_apply(self):
        self.client.logout()
        response = self.client.post(
            reverse('events:event_apply', kwargs={'pk': self.event.pk})
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)


# ── Admin Assignment Flow ─────────────────────────────────────────────────────

class EventAssignmentTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.admin = make_admin()
        self.client.login(username='adm1', password='AdminPass123')
        self.event = make_event()
        self.vol_user = make_volunteer_user()

    def test_admin_can_assign_volunteer_directly(self):
        self.client.post(
            reverse('events:event_assign_volunteers', kwargs={'pk': self.event.pk}),
            {'volunteer_id': self.vol_user.pk, 'action': 'assign'},
        )
        reg = EventRegistration.objects.get(volunteer=self.vol_user, event=self.event)
        self.assertEqual(reg.status, 'assigned')

    def test_admin_can_approve_pending_registration(self):
        EventRegistration.objects.create(
            volunteer=self.vol_user, event=self.event, status='pending'
        )
        self.client.post(
            reverse('events:event_assign_volunteers', kwargs={'pk': self.event.pk}),
            {'volunteer_id': self.vol_user.pk, 'action': 'approve'},
        )
        reg = EventRegistration.objects.get(volunteer=self.vol_user, event=self.event)
        self.assertEqual(reg.status, 'assigned')

    def test_admin_can_reject_registration(self):
        EventRegistration.objects.create(
            volunteer=self.vol_user, event=self.event, status='pending'
        )
        self.client.post(
            reverse('events:event_assign_volunteers', kwargs={'pk': self.event.pk}),
            {'volunteer_id': self.vol_user.pk, 'action': 'reject'},
        )
        reg = EventRegistration.objects.get(volunteer=self.vol_user, event=self.event)
        self.assertEqual(reg.status, 'rejected')

    def test_admin_can_mark_volunteer_completed(self):
        EventRegistration.objects.create(
            volunteer=self.vol_user, event=self.event, status='assigned'
        )
        self.client.post(
            reverse('events:event_assign_volunteers', kwargs={'pk': self.event.pk}),
            {'volunteer_id': self.vol_user.pk, 'action': 'complete'},
        )
        reg = EventRegistration.objects.get(volunteer=self.vol_user, event=self.event)
        self.assertEqual(reg.status, 'completed')


# ── Event CRUD (Admin) ────────────────────────────────────────────────────────

class EventAdminCRUDTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.admin = make_admin()
        self.client.login(username='adm1', password='AdminPass123')

    def test_create_event(self):
        response = self.client.post(
            reverse('events:event_create'),
            {
                'name': 'New Tree Plantation',
                'description': 'Plant trees across the city.',
                'category': 'tree',
                'date': (datetime.date.today() + datetime.timedelta(days=14)).isoformat(),
                'start_time': '08:00',
                'end_time': '12:00',
                'location': 'Sector 62',
                'address': 'Near park, Sector 62, Noida',
                'required_volunteers': 20,
                'status': 'upcoming',
            },
        )
        self.assertTrue(Event.objects.filter(name='New Tree Plantation').exists())

    def test_delete_event(self):
        event = make_event('Delete Me')
        self.client.post(
            reverse('events:event_delete', kwargs={'pk': event.pk})
        )
        self.assertFalse(Event.objects.filter(pk=event.pk).exists())

    def test_volunteer_cannot_create_event(self):
        vol = make_volunteer_user('volu1')
        self.client.login(username='volu1', password='TestPass123')
        response = self.client.get(reverse('events:event_create'))
        self.assertEqual(response.status_code, 302)


# ── Feedback ──────────────────────────────────────────────────────────────────

class FeedbackTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.event = make_event('Completed Event', status='completed',
                                date=datetime.date.today() - datetime.timedelta(days=5))
        self.vol_user = make_volunteer_user()
        self.reg = EventRegistration.objects.create(
            volunteer=self.vol_user, event=self.event, status='completed'
        )
        self.client.login(username='vol1', password='TestPass123')

    def test_submit_feedback(self):
        self.client.post(
            reverse('events:submit_feedback', kwargs={'pk': self.event.pk}),
            {'rating': 5, 'review': 'Great event!'},
        )
        self.assertTrue(EventFeedback.objects.filter(registration=self.reg).exists())

    def test_duplicate_feedback_blocked(self):
        EventFeedback.objects.create(registration=self.reg, rating=4)
        self.client.post(
            reverse('events:submit_feedback', kwargs={'pk': self.event.pk}),
            {'rating': 3, 'review': 'Second attempt'},
        )
        self.assertEqual(
            EventFeedback.objects.filter(registration=self.reg).count(), 1
        )


# ── Announcements ─────────────────────────────────────────────────────────────

class AnnouncementTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.admin = make_admin()
        self.client.login(username='adm1', password='AdminPass123')

    def test_admin_can_create_announcement(self):
        self.client.post(
            reverse('events:create_announcement'),
            {
                'title': 'Important Notice',
                'content': 'Please attend the upcoming session.',
                'target_audience': 'all',
            },
        )
        self.assertTrue(Announcement.objects.filter(title='Important Notice').exists())
