"""SEO polish: favicon, twitter card, canonical, html lang, JSON-LD (tasks 8.1-8.4)."""
import json
import re
from unittest import mock

from django.test import TestCase, override_settings

from .test_case import make_project


class FaviconTests(TestCase):
    def test_favicon_route_resolves_to_asset(self):
        response = self.client.get("/favicon.ico", follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")

    def test_pages_reference_favicon(self):
        response = self.client.get("/")
        self.assertContains(response, 'rel="icon"')
        self.assertContains(response, "favicon-32")


class CanonicalTests(TestCase):
    def setUp(self):
        make_project("open")

    # Production sets CANONICAL_ORIGIN via env; the fallback only applies when
    # it is empty, which is exactly what this test exercises.
    @override_settings(CANONICAL_ORIGIN="")
    def test_fallback_to_request_host(self):
        response = self.client.get("/cases/open/")
        self.assertContains(
            response, '<link rel="canonical" href="http://testserver/cases/open/">'
        )

    @override_settings(CANONICAL_ORIGIN="https://anthology.lumiq.top")
    def test_configured_origin_wins(self):
        response = self.client.get("/cases/open/")
        self.assertContains(
            response, 'href="https://anthology.lumiq.top/cases/open/"'
        )


class LangAttributeTests(TestCase):
    def test_platform_pages_are_english(self):
        for url in ("/", "/accounts/login/"):
            response = self.client.get(url)
            self.assertContains(response, '<html lang="en"')


class TwitterCardTests(TestCase):
    def setUp(self):
        self.project = make_project("open")

    def test_case_page_twitter_tags_match_og(self):
        response = self.client.get("/cases/open/")
        self.assertContains(response, 'name="twitter:card" content="summary_large_image"')
        og_image = re.search(
            r'property="og:image" content="([^"]+)"', response.content.decode()
        ).group(1)
        twitter_image = re.search(
            r'name="twitter:image" content="([^"]+)"', response.content.decode()
        ).group(1)
        self.assertEqual(og_image, twitter_image)

    def test_home_twitter_tags_present(self):
        response = self.client.get("/")
        self.assertContains(response, 'name="twitter:card"')


class JsonLdTests(TestCase):
    def test_case_page_embeds_parseable_structured_data(self):
        project = make_project("open")
        response = self.client.get("/cases/open/")
        content = response.content.decode()
        match = re.search(
            r'<script id="case-ld" type="application/ld\+json">(.*?)</script>',
            content,
            re.DOTALL,
        )
        self.assertIsNotNone(match, "JSON-LD script tag missing")
        data = json.loads(match.group(1))
        self.assertEqual(data["@type"], "SoftwareApplication")
        self.assertEqual(data["name"], project.title)
        self.assertEqual(data["description"], project.case_solution)
        self.assertEqual(data["url"], "http://testserver/cases/open/")


class IcpFilingTests(TestCase):
    def setUp(self):
        make_project("open")

    @override_settings(ICP_FILING_NUMBER="京ICP备2026000000号-1")
    def test_configured_number_and_miit_link_render_on_platform_pages(self):
        for url in ("/", "/accounts/login/", "/cases/open/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, "京ICP备2026000000号-1")
                self.assertContains(response, 'href="https://beian.miit.gov.cn/"')
                self.assertContains(response, 'rel="noopener noreferrer"')

    @override_settings(ICP_FILING_NUMBER="")
    def test_unconfigured_number_renders_no_link_or_placeholder(self):
        for url in ("/", "/accounts/login/", "/cases/open/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertNotContains(response, "beian.miit.gov.cn")
                self.assertNotContains(response, "ICP")
