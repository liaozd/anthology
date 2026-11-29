"""Gateway endpoint behavior: auth, routing, passthrough, key secrecy."""
import json
from datetime import timedelta
from unittest import mock

import httpx
from django.test import TestCase, override_settings
from django.utils import timezone

from gallery.models import Project

from .models import ApiToken, ProjectLLMConfig, UsageRecord
from .upstreams import OpenAICompatibleUpstream

ENDPOINT = "/api/llm/v1/chat/completions"

PROVIDERS = {
    "provA": {"base_url": "https://a.test/v1", "api_key": "key-A-secret"},
    "provB": {"base_url": "https://b.test/v1", "api_key": "key-B-secret"},
}

OK_BODY = {
    "choices": [{"message": {"content": "hi"}}],
    "usage": {"prompt_tokens": 3, "completion_tokens": 2},
}
SSE_BODY = b'data: {"choices":[{"delta":{"content":"A"}}]}\n\ndata: [DONE]\n\n'


class GatewayTestMixin(TestCase):
    def setUp(self):
        super().setUp()
        self.project = Project.objects.create(slug="g", title="G", url_prefix="/demos/g/")
        self.token, self.plaintext = ApiToken.issue(self.project, name="t")
        self.patcher = None

    def _setup_upstream(self, handler):
        """Route the view's upstream calls through a MockTransport."""
        def fake_build(provider_name, provider_config):
            return OpenAICompatibleUpstream(
                provider_name,
                provider_config["base_url"],
                provider_config["api_key"],
                transport=httpx.MockTransport(handler),
            )

        self.patcher = mock.patch("llm_gateway.views.build_upstream", fake_build)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def _post(self, payload=None, token=None, raw=None):
        token = token if token is not None else self.plaintext
        body = raw if raw is not None else json.dumps(payload or {"messages": [{"role": "user", "content": "hi"}]})
        return self.client.post(
            ENDPOINT, data=body, content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )


class AuthTests(GatewayTestMixin):
    def test_missing_token_401_openai_format(self):
        response = self.client.post(ENDPOINT, data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 401)
        error = response.json()["error"]
        self.assertEqual(error["code"], "invalid_api_key")

    def test_garbage_token_401(self):
        response = self._post(token="sk-anth-not-real")
        self.assertEqual(response.status_code, 401)

    def test_revoked_token_401(self):
        self.token.is_active = False
        self.token.save()
        self.assertEqual(self._post().status_code, 401)

    def test_expired_token_401_without_upstream_call(self):
        self.token.valid_until = timezone.now() - timedelta(minutes=1)
        self.token.save()
        calls = []
        self._setup_upstream(lambda request: calls.append(request) or httpx.Response(200, json=OK_BODY))
        response = self._post()
        self.assertEqual(response.status_code, 401)
        self.assertEqual(calls, [])
        # No usage record: the call was never authenticated.
        self.assertEqual(UsageRecord.objects.count(), 0)


class ConfigRoutingTests(GatewayTestMixin):
    @override_settings(LLM_PROVIDERS=PROVIDERS)
    def test_missing_project_config_400(self):
        calls = []
        self._setup_upstream(lambda request: calls.append(request) or httpx.Response(200, json=OK_BODY))
        response = self._post()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "project_not_configured")
        self.assertEqual(calls, [])

    @override_settings(LLM_PROVIDERS=PROVIDERS)
    def test_non_stream_success_routes_to_configured_provider(self):
        ProjectLLMConfig.objects.create(project=self.project, provider="provA", model="m-a")
        calls = []
        self._setup_upstream(lambda request: calls.append(request) or httpx.Response(200, json=OK_BODY))
        response = self._post()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["choices"][0]["message"]["content"], "hi")
        # routed to provA's base URL, authenticated with its key
        self.assertIn("https://a.test/v1/chat/completions", str(calls[0].url))
        self.assertEqual(calls[0].headers["Authorization"], "Bearer key-A-secret")
        # model defaulted from the project config
        self.assertEqual(json.loads(calls[0].content)["model"], "m-a")
        # usage recorded
        record = UsageRecord.objects.get()
        self.assertEqual(record.status, UsageRecord.Status.OK)
        self.assertEqual(record.prompt_tokens, 3)
        self.assertEqual(record.completion_tokens, 2)
        self.assertFalse(record.stream)

    @override_settings(LLM_PROVIDERS=PROVIDERS)
    def test_stream_success_is_passthrough(self):
        ProjectLLMConfig.objects.create(project=self.project, provider="provA", model="m-a")
        self._setup_upstream(
            lambda request: httpx.Response(200, content=SSE_BODY, headers={"content-type": "text/event-stream"})
        )
        response = self._post({"messages": [], "stream": True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/event-stream")
        self.assertEqual(b"".join(response.streaming_content), SSE_BODY)
        record = UsageRecord.objects.get()
        self.assertTrue(record.stream)

    @override_settings(LLM_PROVIDERS={"provA": PROVIDERS["provA"], "provB": PROVIDERS["provB"]})
    def test_two_projects_route_to_their_own_upstreams(self):
        other_project = Project.objects.create(slug="h", title="H", url_prefix="/demos/h/")
        ProjectLLMConfig.objects.create(project=self.project, provider="provA", model="m-a")
        ProjectLLMConfig.objects.create(project=other_project, provider="provB", model="m-b")
        other_token, other_plaintext = ApiToken.issue(other_project, name="t2")
        urls_hit = []

        def handler(request):
            urls_hit.append(str(request.url))
            return httpx.Response(200, json=OK_BODY)

        self._setup_upstream(handler)
        response_a = self._post()
        response_b = self.client.post(
            ENDPOINT,
            data=json.dumps({"messages": []}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {other_plaintext}",
        )
        self.assertEqual(response_a.status_code, 200)
        self.assertEqual(response_b.status_code, 200)
        self.assertIn("https://a.test/v1", urls_hit[0])
        self.assertIn("https://b.test/v1", urls_hit[1])

    def test_no_upstream_key_leaks_into_any_response(self):
        @override_settings(LLM_PROVIDERS=PROVIDERS)
        def run():
            ProjectLLMConfig.objects.create(project=self.project, provider="provA", model="m-a")
            self._setup_upstream(
                lambda request: httpx.Response(400, json={"error": {"message": "bad", "type": "t"}})
            )
            response = self._post()
            self.assertEqual(response.status_code, 400)
            self.assertNotIn("key-A-secret", response.content.decode())

        run()

    def test_error_response_never_contains_upstream_key(self):
        self._setup_upstream(lambda request: httpx.Response(200, json=OK_BODY))
        response = self.client.post(ENDPOINT, data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 401)
        self.assertNotIn("key-A-secret", response.content.decode())


class UpstreamFailureTests(GatewayTestMixin):
    @override_settings(LLM_PROVIDERS=PROVIDERS, LLM_GATEWAY_RETRY_ATTEMPTS=2, LLM_GATEWAY_RETRY_BACKOFF=0.01)
    def test_persistent_upstream_5xx_returns_502_openai_error(self):
        ProjectLLMConfig.objects.create(project=self.project, provider="provA", model="m-a")
        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(503, text="overloaded")

        with mock.patch("llm_gateway.upstreams.time.sleep"):
            self._setup_upstream(handler)
            response = self._post()
        self.assertEqual(response.status_code, 502)
        error = response.json()["error"]
        self.assertEqual(error["type"], "api_error")
        self.assertEqual(len(calls), 2)  # retried once, then gave up
        record = UsageRecord.objects.get()
        self.assertEqual(record.status, UsageRecord.Status.UPSTREAM_ERROR)

    @override_settings(LLM_PROVIDERS=PROVIDERS)
    def test_upstream_4xx_is_passed_through_unmodified(self):
        ProjectLLMConfig.objects.create(project=self.project, provider="provA", model="m-a")
        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(
                400,
                json={"error": {"message": "context too long", "type": "invalid_request_error"}},
            )

        self._setup_upstream(handler)
        response = self._post()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["message"], "context too long")
        self.assertEqual(len(calls), 1)  # no retry on 4xx


class MalformedRequestTests(GatewayTestMixin):
    @override_settings(LLM_PROVIDERS=PROVIDERS)
    def test_invalid_json_400(self):
        response = self._post(raw=b"{not json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "invalid_body")

    @override_settings(LLM_PROVIDERS=PROVIDERS)
    def test_missing_messages_400(self):
        response = self._post({"model": "m"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "invalid_messages")

    def test_get_method_405(self):
        response = self.client.get(ENDPOINT)
        self.assertEqual(response.status_code, 405)
