"""SEO discovery layer: sitemap + robots.txt (tasks 4.2-4.3)."""
from django.test import TestCase

from gallery.models import Project

from .test_case import make_project


class SitemapTests(TestCase):
    def setUp(self):
        self.public_case = make_project("open")
        self.public_bare = make_project("bare", with_case=False)
        self.hidden_case = make_project(
            "secret", visibility=Project.Visibility.RESTRICTED
        )
        self.inactive = make_project("zombie", is_active=False)

    def _sitemap_urls(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        return content

    def test_public_pages_listed(self):
        content = self._sitemap_urls()
        for expected in (
            "/",  # home
            self.public_case.url_prefix,  # demo page
            "/cases/open/",  # case page
        ):
            self.assertIn(expected, content)

    def test_non_public_never_listed(self):
        content = self._sitemap_urls()
        self.assertNotIn("/demos/secret/", content)
        self.assertNotIn("/cases/secret/", content)
        self.assertNotIn("/demos/zombie/", content)

    def test_external_project_only_via_case_page(self):
        Project.objects.create(
            slug="ext",
            title="Ext",
            kind=Project.Kind.EXTERNAL,
            external_url="/ext/ext/",
            embed=True,
            case_problem="p",
            case_solution="s",
        )
        content = self.client.get("/sitemap.xml").content.decode()
        self.assertIn("/cases/ext/", content)
        for absent in ("/go/ext/", "/embed/ext/", "/ext/ext/"):
            self.assertNotIn(absent, content)

    def test_case_page_absent_from_sitemap_without_content(self):
        content = self._sitemap_urls()
        self.assertNotIn("/cases/bare/", content)


class RobotsTests(TestCase):
    def test_disallows_and_sitemap_line(self):
        response = self.client.get("/robots.txt")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain")
        content = response.content.decode()
        self.assertIn("Disallow: /admin/", content)
        self.assertIn("Disallow: /accounts/", content)
        self.assertIn("Disallow: /api/", content)
        self.assertIn("Disallow: /internal/", content)
        self.assertIn("Sitemap: http://testserver/sitemap.xml", content)
