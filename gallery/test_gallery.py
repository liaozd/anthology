"""Gallery visibility filtering and homepage rendering (task 2.4)."""
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from .models import Project

from common.models import User


class VisibleToTests(TestCase):
    def setUp(self):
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
        self.granted.restricted_projects.add(self.restricted)
        self.member = User.objects.create_user("member", password="pw")
        group = Group.objects.create(name="clients")
        self.member.groups.add(group)
        self.restricted.restricted_groups.add(group)

    def test_anonymous_sees_only_public(self):
        slugs = set(Project.objects.visible_to(None).values_list("slug", flat=True))
        self.assertEqual(slugs, {"open"})

    def test_logged_in_sees_public_and_authenticated_not_restricted(self):
        slugs = set(
            Project.objects.visible_to(self.stranger).values_list("slug", flat=True)
        )
        self.assertEqual(slugs, {"open", "login-only"})

    def test_granted_user_sees_restricted(self):
        slugs = set(
            Project.objects.visible_to(self.granted).values_list("slug", flat=True)
        )
        self.assertEqual(slugs, {"open", "login-only", "secret"})

    def test_group_member_sees_restricted(self):
        slugs = set(
            Project.objects.visible_to(self.member).values_list("slug", flat=True)
        )
        self.assertEqual(slugs, {"open", "login-only", "secret"})

    def test_inactive_projects_never_visible(self):
        self.public.is_active = False
        self.public.save()
        slugs = set(Project.objects.visible_to(None).values_list("slug", flat=True))
        self.assertEqual(slugs, set())


class HomeViewTests(TestCase):
    def setUp(self):
        Project.objects.create(
            slug="open",
            title="Open Demo",
            summary="an open demo",
            tags=["django", "ai"],
            url_prefix="/demos/open/",
        )
        Project.objects.create(
            slug="secret",
            title="Secret Demo",
            url_prefix="/demos/secret/",
            visibility=Project.Visibility.RESTRICTED,
        )

    def test_home_shows_public_card_with_metadata(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("Open Demo", content)
        self.assertIn("/demos/open/", content)
        self.assertIn("django", content)

    def test_home_hides_restricted_from_anonymous(self):
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, "Secret Demo")

    def test_home_empty_state_when_no_projects(self):
        Project.objects.all().delete()
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No demos yet")
