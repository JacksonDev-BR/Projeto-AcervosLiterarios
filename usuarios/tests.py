from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse


class LoginTests(TestCase):
	def setUp(self):
		user, _ = User.objects.get_or_create(username='1234')
		user.set_password('123')
		user.save()

	def test_valid_credentials_redirect_to_dashboard(self):
		response = self.client.post(reverse('login'), {
			'identifier': '1234',
			'password': '123',
		})

		self.assertRedirects(response, reverse('dasshboard'))

	def test_invalid_credentials_show_error(self):
		response = self.client.post(reverse('login'), {
			'identifier': '1234',
			'password': 'senha-incorreta',
		})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Credenciais inválidas.')

	def test_dashboard_requires_authentication(self):
		response = self.client.get(reverse('dasshboard'))

		self.assertRedirects(response, f"{reverse('login')}?next={reverse('dasshboard')}")
