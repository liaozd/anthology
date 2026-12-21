"""Language selection, switching, cache headers and admin language boundary."""
from django.test import TestCase
from django.urls import reverse

from common.models import User


class LanguageResolutionTests(TestCase):
    def test_accept_language_guesses_chinese(self):
        response = self.client.get(
            "/", HTTP_ACCEPT_LANGUAGE="zh-Hans,zh;q=0.9,en;q=0.8"
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'lang="zh-hans"')

    def test_cookie_prefers_explicit_language_over_browser(self):
        self.client.cookies["anthology_lang"] = "zh-hans"
        response = self.client.get("/", HTTP_ACCEPT_LANGUAGE="en")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'lang="zh-hans"')

    def test_unsupported_accept_language_falls_back_to_english(self):
        response = self.client.get("/", HTTP_ACCEPT_LANGUAGE="fr")
        self.assertContains(response, 'lang="en"')

    def test_chinese_catalog_loads_for_active_language(self):
        response = self.client.get("/", HTTP_ACCEPT_LANGUAGE="zh-Hans")
        self.assertContains(response, "项目")
        self.assertContains(response, "登录")

    def test_set_language_persists_choice_and_returns_to_next(self):
        response = self.client.post(
            reverse("set_language"),
            {"language": "zh-hans", "next": "/accounts/login/"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/accounts/login/")
        self.assertEqual(response.cookies["anthology_lang"].value, "zh-hans")

        followed = self.client.get("/accounts/login/")
        self.assertContains(followed, 'lang="zh-hans"')

    def test_set_language_rejects_external_next(self):
        response = self.client.post(
            reverse("set_language"),
            {"language": "zh-hans", "next": "https://evil.example/"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/")
        self.assertEqual(response.cookies["anthology_lang"].value, "zh-hans")


class LanguageResponseTests(TestCase):
    def test_html_response_varies_on_language_inputs(self):
        response = self.client.get("/")
        self.assertIn("Accept-Language", response["Vary"])
        self.assertIn("Cookie", response["Vary"])


class AdminEnglishTests(TestCase):
    def test_admin_follows_english_even_with_chinese_preference(self):
        User.objects.create_superuser("admin", "admin@example.com", "pw")
        self.client.force_login(User.objects.get(username="admin"))
        self.client.cookies["anthology_lang"] = "zh-hans"
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Site administration")
        self.assertNotContains(response, "站点管理")
