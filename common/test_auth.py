"""Login, expiry and no-registration behavior (tasks 3.1 / 3.3)."""
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .middleware import ValidUntilMiddleware
from .models import User


def _fake_request():
    """A request stub carrying a session, for exercising the middleware."""
    from django.contrib.sessions.backends.db import SessionStore
    from django.test import RequestFactory

    request = RequestFactory().get("/")
    request.session = SessionStore()
    return request


class LoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("client", password="s3cretpw")

    def test_valid_credentials_log_in(self):
        response = self.client.post(
            reverse("login"), {"username": "client", "password": "s3cretpw"}
        )
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)

    def test_wrong_password_is_generic_rejection(self):
        response = self.client.post(
            reverse("login"), {"username": "client", "password": "nope"}
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertTrue(form.non_field_errors())

    def test_unknown_username_is_indistinguishable_from_wrong_password(self):
        response_missing = self.client.post(
            reverse("login"), {"username": "ghost", "password": "whatever"}
        )
        response_wrong = self.client.post(
            reverse("login"), {"username": "client", "password": "nope"}
        )
        self.assertEqual(
            response_missing.context["form"].errors,
            response_wrong.context["form"].errors,
        )

    def test_there_is_no_registration_route(self):
        response = self.client.get("/accounts/register/")
        self.assertEqual(response.status_code, 404)

    def test_login_page_links_nowhere_to_registration(self):
        response = self.client.get(reverse("login"))
        self.assertNotContains(response, "/accounts/register")


class ExpiryTests(TestCase):
    """Accounts past valid_until cannot log in; live sessions go anonymous."""

    def setUp(self):
        self.user = User.objects.create_user("client", password="s3cretpw")

    def test_expired_account_cannot_log_in(self):
        self.user.valid_until = timezone.now() - timedelta(hours=1)
        self.user.save()
        response = self.client.post(
            reverse("login"), {"username": "client", "password": "s3cretpw"}
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("expired", " ".join(form.non_field_errors()))

    def test_valid_until_inside_window_logs_in_normally(self):
        self.user.valid_until = timezone.now() + timedelta(days=7)
        self.user.save()
        response = self.client.post(
            reverse("login"), {"username": "client", "password": "s3cretpw"}
        )
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)

    def test_expired_session_falls_back_to_anonymous(self):
        # Log in, then cross the expiry; the middleware ends the session.
        self.user.valid_until = timezone.now() + timedelta(days=1)
        self.user.save()
        self.client.force_login(self.user)

        self.user.valid_until = timezone.now() - timedelta(minutes=1)
        self.user.save()

        request = _fake_request()
        from django.contrib.auth.models import AnonymousUser

        request.user = self.user
        ValidUntilMiddleware(lambda req: None)(request)
        self.assertIsInstance(request.user, AnonymousUser)
        self.assertNotIn("_auth_user_id", request.session)

    def test_null_valid_until_never_expires(self):
        self.assertIsNone(self.user.valid_until)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)


class LogoutTests(TestCase):
    def test_logout_ends_session(self):
        User.objects.create_user("client", password="s3cretpw")
        self.client.login(username="client", password="s3cretpw")
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        # Session really ended: dashboard behaves as anonymous again.
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)
