"""Usage accounting: records on failure paths + per-project aggregate (task 7.2)."""
import json

import httpx
from django.test import override_settings
from django.urls import reverse

from common.models import User
from gallery.models import Project

from .models import ApiToken, ProjectLLMConfig, UsageRecord
from .test_endpoint import ENDPOINT, OK_BODY, PROVIDERS, GatewayTestMixin


class RateLimitedRecordingTests(GatewayTestMixin):
    @override_settings(LLM_PROVIDERS=PROVIDERS)
    def test_429_recorded_without_upstream_call(self):
        ProjectLLMConfig.objects.create(project=self.project, provider="provA", model="m-a")
        self.token.rpm_limit = 1
        self.token.save()
        calls = []
        self._setup_upstream(lambda request: calls.append(request) or httpx.Response(200, json=OK_BODY))

        first = self._post()
        second = self._post()
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 429)
        self.assertEqual(second.json()["error"]["code"], "rate_limit_exceeded")
        self.assertEqual(len(calls), 1)  # the 429 never touched the upstream

        statuses = list(UsageRecord.objects.values_list("status", flat=True))
        self.assertEqual(statuses, [UsageRecord.Status.RATE_LIMITED, UsageRecord.Status.OK])


class UsageAdminTests(GatewayTestMixin):
    @override_settings(LLM_PROVIDERS=PROVIDERS)
    def test_per_project_aggregate_view(self):
        ProjectLLMConfig.objects.create(project=self.project, provider="provA", model="m-a")
        self._setup_upstream(lambda request: httpx.Response(200, json=OK_BODY))
        self._post()
        self._post()

        admin_user = User.objects.create_superuser("root", "root@example.com", "pw123456")
        self.client.force_login(admin_user)
        response = self.client.get(reverse("admin:llm_gateway_usagerecord_by_project"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("g", content)  # project slug column

    def test_usage_records_listed_in_admin(self):
        UsageRecord.objects.create(
            project=self.project, token=self.token, status=UsageRecord.Status.OK,
        )
        admin_user = User.objects.create_superuser("root", "root@example.com", "pw123456")
        self.client.force_login(admin_user)
        response = self.client.get(
            reverse("admin:llm_gateway_usagerecord_changelist")
        )
        self.assertEqual(response.status_code, 200)


class TokenAdminTests(GatewayTestMixin):
    def test_token_plaintext_shown_once_hash_only_in_db(self):
        admin_user = User.objects.create_superuser("root", "root@example.com", "pw123456")
        self.client.force_login(admin_user)
        add_url = reverse("admin:llm_gateway_apitoken_add")
        response = self.client.post(
            add_url,
            {"project": self.project.pk, "name": "issued", "rpm_limit": "60", "is_active": "on"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("shown only once", content)
        self.assertIn("sk-anth-", content)

        token = ApiToken.objects.get(name="issued")
        self.assertEqual(len(token.token_hash), 64)
        self.assertNotIn(token.token_hash, content)
