from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse


class LoginTests(TestCase):
	def setUp(self):
		User.objects.create_user(username='123', password='1234')

	def test_valid_credentials_redirect_to_dashboard(self):
		response = self.client.post(reverse('login'), {
			'identifier': '123',
			'password': '1234',
		})

		self.assertRedirects(response, reverse('dasshboard'))

	def test_invalid_credentials_show_error(self):
		response = self.client.post(reverse('login'), {
			'identifier': '123',
			'password': 'senha-incorreta',
		})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Credenciais inválidas.')

	def test_dashboard_requires_authentication(self):
		response = self.client.get(reverse('dasshboard'))

		self.assertRedirects(response, f"{reverse('login')}?next={reverse('dasshboard')}")
