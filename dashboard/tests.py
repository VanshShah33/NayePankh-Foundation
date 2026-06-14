from django.test import TestCase
from django.urls import reverse

class PublicPagesTest(TestCase):
    def test_home_page_accessible_without_login(self):
        """Verify that the home page is publicly accessible and does not redirect."""
        response = self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')

    def test_about_page_accessible_without_login(self):
        """Verify that the about page is publicly accessible and does not redirect."""
        response = self.client.get(reverse('dashboard:about'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'about.html')

    def test_contact_page_accessible_without_login(self):
        """Verify that the contact page is publicly accessible and does not redirect."""
        response = self.client.get(reverse('dashboard:contact'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'contact.html')

    def test_dashboard_redirects_anonymous_user(self):
        """Verify that accessing the dashboard redirecting to the login page."""
        response = self.client.get(reverse('dashboard:index'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

