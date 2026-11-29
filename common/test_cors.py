"""CORS for external frontends (task 8.1)."""
from django.test import TestCase, override_settings


class CorsTests(TestCase):
    @override_settings(CORS_ALLOWED_ORIGINS=["https://demo.example.com"])
    def test_whitelisted_origin_gets_cors_headers(self):
        response = self.client.get("/healthz/", HTTP_ORIGIN="https://demo.example.com")
        self.assertEqual(response["Access-Control-Allow-Origin"], "https://demo.example.com")

    @override_settings(CORS_ALLOWED_ORIGINS=["https://demo.example.com"])
    def test_unknown_origin_gets_no_cors_headers(self):
        response = self.client.get("/healthz/", HTTP_ORIGIN="https://evil.example")
        self.assertNotIn("Access-Control-Allow-Origin", response)

    @override_settings(CORS_ALLOWED_ORIGINS=["https://demo.example.com"])
    def test_preflight_allows_authorization_header(self):
        """EdgeOne frontends call the gateway APIs with Bearer tokens."""
        response = self.client.options(
            "/api/llm/v1/chat/completions",
            HTTP_ORIGIN="https://demo.example.com",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization, content-type",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Access-Control-Allow-Origin"], "https://demo.example.com")
        allowed_headers = response.get("Access-Control-Allow-Headers", "").lower()
        self.assertIn("authorization", allowed_headers)

    def test_no_cors_when_whitelist_empty(self):
        response = self.client.get("/healthz/", HTTP_ORIGIN="https://demo.example.com")
        self.assertNotIn("Access-Control-Allow-Origin", response)
