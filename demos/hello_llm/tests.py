"""hello_llm demo: integration, direct-link enforcement, chat endpoint,
and demo isolation (tasks 3.2 / 4.1 / 4.2)."""
import json
from unittest import mock

from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from common.models import User
from gallery.models import Project
from llm_gateway.client import GatewayError

SSE_BYTES = 'data: {"choices":[{"delta":{"content":"Hi"}}]}\n\ndata: [DONE]\n\n'.encode()


class HelloLlmAccessTests(TestCase):
    def setUp(self):
        call_command("sync_projects")
        self.url = "/demos/hello-llm/"

    def test_gallery_auto_registers_the_demo(self):
        """No gallery code was touched; the card appears from the meta alone."""
        response = self.client.get("/")
        self.assertContains(response, "Hello LLM")

    def test_public_demo_open_to_anonymous(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Hello LLM")

    def test_page_inherits_platform_theme(self):
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, "hello_llm/index.html")
        self.assertTemplateUsed(response, "base.html")

    def test_anonymous_page_sets_csrf_cookie_for_chat(self):
        """The chat panel posts with X-CSRFToken; anonymous pages must set it."""
        response = self.client.get(self.url)
        self.assertIn("csrftoken", response.cookies)


class DirectLinkEnforcementTests(TestCase):
    """Anonymous -> login redirect (with next); unauthorized -> 404.

    Enforcement is exercised against the real mounted demo URL by flipping
    its visibility tier in the DB (as the admin would).
    """

    def setUp(self):
        call_command("sync_projects")
        self.url = "/demos/hello-llm/"
        self.user = User.objects.create_user("client", password="s3cretpw")

    def _set_visibility(self, tier):
        project = Project.objects.get(slug="hello-llm")
        project.visibility = tier
        project.save()

    def test_anonymous_authenticated_demo_redirects_to_login(self):
        self._set_visibility(Project.Visibility.AUTHENTICATED)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])
        self.assertIn("next=/demos/hello-llm/", response["Location"])

    def test_login_returns_to_original_target(self):
        self._set_visibility(Project.Visibility.AUTHENTICATED)
        self.client.login(username="client", password="s3cretpw")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_anonymous_restricted_demo_redirects_to_login(self):
        self._set_visibility(Project.Visibility.RESTRICTED)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_logged_in_unauthorized_restricted_demo_404(self):
        self._set_visibility(Project.Visibility.RESTRICTED)
        self.client.login(username="client", password="s3cretpw")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)

    def test_404_does_not_reveal_project_existence(self):
        self._set_visibility(Project.Visibility.RESTRICTED)
        self.client.login(username="client", password="s3cretpw")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)
        self.assertNotIn("Hello LLM", response.content.decode())


class ChatEndpointTests(TestCase):
    def setUp(self):
        call_command("sync_projects")
        self.url = "/demos/hello-llm/chat/"

    def _post(self, payload=None):
        return self.client.post(
            self.url,
            data=json.dumps(payload or {"message": "Hello"}),
            content_type="application/json",
        )

    def test_get_method_405(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_empty_message_400(self):
        response = self._post({"message": "  "})
        self.assertEqual(response.status_code, 400)

    def test_invalid_json_400(self):
        response = self.client.post(self.url, data=b"{bad", content_type="application/json")
        self.assertEqual(response.status_code, 400)

    @override_settings(HELLO_LLM_GATEWAY_TOKEN="")
    def test_missing_gateway_token_503(self):
        response = self._post()
        self.assertEqual(response.status_code, 503)

    @override_settings(HELLO_LLM_GATEWAY_TOKEN="sk-anth-demo-token")
    def test_success_streams_gateway_sse(self):
        with mock.patch(
            "llm_gateway.client.stream_chat_completions",
            return_value=iter([SSE_BYTES]),
        ) as mocked:
            response = self._post()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/event-stream")
        self.assertEqual(b"".join(response.streaming_content), SSE_BYTES)
        # The demo passes the issued token and never sees the upstream.
        self.assertEqual(mocked.call_args.args[0], "sk-anth-demo-token")

    @override_settings(HELLO_LLM_GATEWAY_TOKEN="sk-anth-demo-token")
    def test_gateway_error_is_forwarded_verbatim(self):
        error_body = json.dumps({"error": {"message": "Rate limit exceeded", "type": "requests"}})
        with mock.patch(
            "llm_gateway.client.stream_chat_completions",
            side_effect=GatewayError(429, error_body),
        ):
            response = self._post()
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["error"]["message"], "Rate limit exceeded")


class DemoIsolationTests(TestCase):
    """A crashing demo view must not take down the platform (task 4.2)."""

    def test_crashing_demo_does_not_take_down_platform(self):
        call_command("sync_projects")
        client = Client(raise_request_exception=False)
        with override_settings(ROOT_URLCONF="demos.tests_urls"):
            self.assertEqual(client.get("/boom/").status_code, 500)
            self.assertEqual(client.get("/demos/hello-llm/").status_code, 200)
            self.assertEqual(client.get("/").status_code, 200)
