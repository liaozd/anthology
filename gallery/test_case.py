"""Case-study page, visibility matrix, and gallery card entry (tasks 3.2-3.4)."""
from django.test import TestCase

from common.models import User
from gallery.models import Project


def make_project(slug, visibility=Project.Visibility.PUBLIC, with_case=True, **kw):
    project = Project.objects.create(
        slug=slug, title=slug.title(), url_prefix=f"/demos/{slug}/", visibility=visibility, **kw
    )
    if with_case:
        project.case_problem = "The problem statement."
        project.case_solution = "The solution narrative."
        project.case_stack = "Django\nhttpx"
        project.case_results = "Green CI\nFast onboarding"
        project.save()
    return project


class CaseStudyVisibilityMatrixTests(TestCase):
    """anonymous / logged-in ungranted / logged-in granted x three tiers."""

    def setUp(self):
        self.public = make_project("open")
        self.authed = make_project(
            "login-only", visibility=Project.Visibility.AUTHENTICATED
        )
        self.restricted = make_project(
            "secret", visibility=Project.Visibility.RESTRICTED
        )
        self.stranger = User.objects.create_user("stranger", password="pw")
        self.granted = User.objects.create_user("granted", password="pw")
        self.granted.restricted_projects.add(self.restricted)

    def _status_for(self, url, as_user):
        self.client.logout()
        if as_user == "anonymous":
            pass
        elif as_user == "stranger":
            self.client.force_login(self.stranger)
        elif as_user == "granted":
            self.client.force_login(self.granted)
        return self.client.get(url)

    def test_public_case_anonymous_200(self):
        response = self.client.get("/cases/open/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The problem statement.")
        self.assertContains(response, "Open demo")

    def test_matrix(self):
        expectations = {
            ("open", "anonymous"): 200,
            ("open", "stranger"): 200,
            ("open", "granted"): 200,
            # authenticated tier: anonymous redirects to login
            ("login-only", "anonymous"): 302,
            ("login-only", "stranger"): 200,
            ("login-only", "granted"): 200,
            # restricted tier: everyone without grant gets 404 (no existence leak)
            ("secret", "anonymous"): 302,
            ("secret", "stranger"): 404,
            ("secret", "granted"): 200,
        }
        for (slug, user), expected in expectations.items():
            with self.subTest(slug=slug, user=user):
                response = self._status_for(f"/cases/{slug}/", user)
                self.assertEqual(response.status_code, expected)

    def test_redirect_keeps_next_target(self):
        response = self.client.get("/cases/login-only/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("next=/cases/login-only/", response["Location"])

    def test_no_case_content_404(self):
        make_project("bare", with_case=False)
        response = self.client.get("/cases/bare/")
        self.assertEqual(response.status_code, 404)

    def test_missing_slug_404(self):
        self.assertEqual(self.client.get("/cases/ghost/").status_code, 404)

    def test_inactive_case_404(self):
        make_project("zombie", with_case=True, is_active=False)
        self.assertEqual(self.client.get("/cases/zombie/").status_code, 404)


class CasePageMetadataTests(TestCase):
    def test_og_tags_from_case_metadata(self):
        # Must be a real static file: DEBUG=0 uses the manifest storage, which
        # raises for paths collectstatic never saw.
        project = make_project("open")
        project.case_og_image = "theme/img/og-default.png"
        project.save()
        response = self.client.get("/cases/open/")
        self.assertContains(response, 'property="og:title"')
        self.assertContains(response, 'property="og:description"')
        self.assertContains(response, 'property="og:image"')
        self.assertContains(response, "og-default")

    def test_og_image_falls_back_to_site_default(self):
        make_project("open")
        response = self.client.get("/cases/open/")
        # Manifest storage hashes filenames; assert the stable prefix only.
        self.assertContains(response, "og-default")


class GalleryCardEntryTests(TestCase):
    def test_card_shows_case_link_when_present(self):
        make_project("open")
        response = self.client.get("/")
        self.assertContains(response, "Case study")
        self.assertContains(response, '/cases/open/')

    def test_card_unchanged_without_case(self):
        make_project("bare", with_case=False)
        response = self.client.get("/")
        self.assertNotContains(response, "Case study")
        self.assertContains(response, "Open demo")
