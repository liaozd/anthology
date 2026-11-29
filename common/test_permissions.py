"""Permission matrix for common.project_access_required (task 2.3)."""
from django.contrib.auth.models import AnonymousUser, Group
from django.http import Http404, HttpResponse
from django.test import RequestFactory, TestCase

from common.permissions import project_access_required
from gallery.models import Project

from .models import User


def _ok(request):
    return HttpResponse("ok")


class PermissionMatrixTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.public = Project.objects.create(
            slug="open", title="Open", url_prefix="/demos/open/"
        )
        self.authed = Project.objects.create(
            slug="login-only",
            title="LoginOnly",
            url_prefix="/demos/login-only/",
            visibility=Project.Visibility.AUTHENTICATED,
        )
        self.restricted = Project.objects.create(
            slug="secret",
            title="Secret",
            url_prefix="/demos/secret/",
            visibility=Project.Visibility.RESTRICTED,
        )
        self.stranger = User.objects.create_user("stranger", password="pw")
        self.granted = User.objects.create_user("granted", password="pw")
        self.member = User.objects.create_user("member", password="pw")
        self.granted.restricted_projects.add(self.restricted)
        group = Group.objects.create(name="clients")
        self.member.groups.add(group)
        self.restricted.restricted_groups.add(group)

    def _request(self, user=None):
        request = self.factory.get("/demos/x/")
        # RequestFactory bypasses AuthenticationMiddleware, so user must be set explicitly.
        request.user = user if user is not None else AnonymousUser()
        return request

    def _decorated(self, slug):
        return project_access_required(slug)(_ok)

    # --- public ---

    def test_public_allows_anonymous(self):
        response = self._decorated("open")(self._request())
        self.assertEqual(response.status_code, 200)

    # --- authenticated ---

    def test_authenticated_redirects_anonymous_to_login_with_next(self):
        response = self._decorated("login-only")(self._request())
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])
        self.assertIn("next=", response["Location"])

    def test_authenticated_allows_logged_in_user(self):
        response = self._decorated("login-only")(self._request(self.stranger))
        self.assertEqual(response.status_code, 200)

    # --- restricted ---

    def test_restricted_redirects_anonymous(self):
        response = self._decorated("secret")(self._request())
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_restricted_404_for_logged_in_unauthorized(self):
        with self.assertRaises(Http404):
            self._decorated("secret")(self._request(self.stranger))

    def test_restricted_allows_granted_user(self):
        response = self._decorated("secret")(self._request(self.granted))
        self.assertEqual(response.status_code, 200)

    def test_restricted_allows_group_member(self):
        response = self._decorated("secret")(self._request(self.member))
        self.assertEqual(response.status_code, 200)

    # --- unknown / inactive projects ---

    def test_missing_slug_raises_404(self):
        with self.assertRaises(Http404):
            self._decorated("nope")(self._request())

    def test_inactive_project_raises_404_even_when_public(self):
        self.public.is_active = False
        self.public.save()
        with self.assertRaises(Http404):
            self._decorated("open")(self._request())
