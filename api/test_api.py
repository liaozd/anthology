"""Public API contract tests (tasks 2.1-2.4)."""
from django.test import TestCase

from gallery.models import Project

ERROR_SHAPE_KEYS = {"message", "code", "type"}


class ProjectListTests(TestCase):
    def setUp(self):
        self.public = Project.objects.create(
            slug="open", title="Open", url_prefix="/demos/open/", summary="s"
        )
        Project.objects.create(
            slug="login-only",
            title="LoginOnly",
            url_prefix="/demos/login-only/",
            visibility=Project.Visibility.AUTHENTICATED,
        )
        Project.objects.create(
            slug="secret",
            title="Secret",
            url_prefix="/demos/secret/",
            visibility=Project.Visibility.RESTRICTED,
        )
        Project.objects.create(
            slug="zombie", title="Zombie", url_prefix="/demos/zombie/", is_active=False
        )

    def test_anonymous_list_only_public_active(self):
        response = self.client.get("/api/v1/projects/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual([item["slug"] for item in body["results"]], ["open"])
        # pagination envelope present
        self.assertIn("count", body)
        self.assertIn("next", body)

    def test_list_item_fields(self):
        response = self.client.get("/api/v1/projects/")
        item = response.json()["results"][0]
        self.assertEqual(
            set(item.keys()),
            {
                "slug",
                "title",
                "summary",
                "tags",
                "kind",
                "repo_url",
                "entry_url",
                "case_url",
            },
        )
        self.assertEqual(item["entry_url"], "/demos/open/")
        self.assertEqual(item["kind"], "demo")
        self.assertIsNone(item["repo_url"])
        self.assertIsNone(item["case_url"])

    def test_external_entry_url_follows_launch_mode(self):
        self.public.delete()
        Project.objects.create(
            slug="linked",
            title="Linked",
            kind=Project.Kind.EXTERNAL,
            external_url="https://example.com/app/",
            repo_url="https://example.com/app/repo",
            summary="s",
        )
        Project.objects.create(
            slug="framed",
            title="Framed",
            kind=Project.Kind.EXTERNAL,
            external_url="/ext/framed/",
            embed=True,
            summary="s",
        )
        Project.objects.create(
            slug="hidden",
            title="Hidden",
            kind=Project.Kind.EXTERNAL,
            external_url="https://example.com/hidden/",
            visibility=Project.Visibility.RESTRICTED,
        )
        items = {item["slug"]: item for item in self.client.get("/api/v1/projects/").json()["results"]}
        self.assertEqual(items["linked"]["entry_url"], "/go/linked/")
        self.assertEqual(items["framed"]["entry_url"], "/embed/framed/")
        self.assertEqual(items["linked"]["kind"], "external")
        self.assertEqual(
            items["linked"]["repo_url"], "https://example.com/app/repo"
        )
        self.assertNotIn("hidden", items)
        response = self.client.get("/api/v1/projects/hidden/")
        self.assertEqual(response.status_code, 404)

    def test_list_paginated(self):
        for i in range(21):
            Project.objects.create(slug=f"p{i}", title=f"P{i}", url_prefix=f"/demos/p{i}/")
        response = self.client.get("/api/v1/projects/")
        body = response.json()
        self.assertEqual(body["count"], 22)
        self.assertIsNotNone(body["next"])
        page2 = self.client.get(body["next"]).json()
        self.assertEqual(len(page2["results"]) + 20, 22)


class ProjectDetailTests(TestCase):
    def setUp(self):
        self.public = Project.objects.create(
            slug="open", title="Open", url_prefix="/demos/open/", summary="s"
        )
        Project.objects.create(
            slug="login-only",
            title="LoginOnly",
            url_prefix="/demos/login-only/",
            visibility=Project.Visibility.AUTHENTICATED,
        )
        Project.objects.create(
            slug="secret",
            title="Secret",
            url_prefix="/demos/secret/",
            visibility=Project.Visibility.RESTRICTED,
        )
        Project.objects.create(
            slug="zombie", title="Zombie", url_prefix="/demos/zombie/", is_active=False
        )

    def test_public_detail_fields_match_list(self):
        list_item = self.client.get("/api/v1/projects/").json()["results"][0]
        response = self.client.get("/api/v1/projects/open/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), list_item)

    def test_hidden_slugs_404_indistinguishably(self):
        bodies = []
        for slug in ("login-only", "secret", "zombie", "nope"):
            response = self.client.get(f"/api/v1/projects/{slug}/")
            self.assertEqual(response.status_code, 404)
            bodies.append(response.json())
        # identical body for missing / inactive / non-public: no existence leak
        self.assertEqual(bodies[0], bodies[1])
        self.assertEqual(bodies[0], bodies[2])
        self.assertEqual(bodies[0], bodies[3])
        self.assertEqual(set(bodies[0]["error"].keys()), ERROR_SHAPE_KEYS)
        self.assertEqual(bodies[0]["error"]["type"], "not_found_error")


class ReadOnlyBoundaryTests(TestCase):
    def setUp(self):
        Project.objects.create(slug="open", title="Open", url_prefix="/demos/open/")

    def test_write_methods_rejected_on_list(self):
        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.client, method)("/api/v1/projects/")
                self.assertEqual(response.status_code, 405)
                self.assertEqual(
                    response.json()["error"]["type"], "invalid_request_error"
                )
        self.assertEqual(Project.objects.filter(slug="open").count(), 1)

    def test_write_methods_rejected_on_detail(self):
        response = self.client.post("/api/v1/projects/open/")
        self.assertEqual(response.status_code, 405)

    def test_unknown_api_path_json_404(self):
        response = self.client.get("/api/v1/nope/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["type"], "not_found_error")


class SchemaAndDocsTests(TestCase):
    def test_openapi_schema_covers_v1_endpoints(self):
        response = self.client.get("/api/schema.yaml")
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("/api/v1/projects", content)
        self.assertIn("/api/v1/projects/{slug}", content)

    def test_swagger_ui_served(self):
        response = self.client.get("/api/docs/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"swagger", response.content.lower())
