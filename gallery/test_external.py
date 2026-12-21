"""External projects: declaration sync, launch / embed / auth endpoints,
card rendering and admin (change `add-external-projects`)."""
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from common.models import User
from common.registry import CaseStudy, ExternalProjectMeta
from gallery.models import Project


def meta(**overrides):
    fields = {
        "slug": "ext",
        "title": "External App",
        "url": "https://ext.example.com/app/",
        "summary": "An app that lives elsewhere.",
        "tags": ("maps",),
    }
    return ExternalProjectMeta(**{**fields, **overrides})


def make_external(slug="ext", visibility=Project.Visibility.PUBLIC, **fields):
    values = {
        "slug": slug,
        "title": f"{slug.title()} App",
        "kind": Project.Kind.EXTERNAL,
        "external_url": "https://ext.example.com/app/",
        "visibility": visibility,
    }
    values.update(fields)
    return Project.objects.create(**values)


class SyncExternalTests(TestCase):
    def _sync(self, *metas):
        out, err = StringIO(), StringIO()
        with patch(
            "gallery.management.commands.sync_projects.iter_external_metas",
            return_value=list(metas),
        ):
            call_command("sync_projects", stdout=out, stderr=err)
        return out.getvalue(), err.getvalue()

    def test_creates_external_row_with_kind_and_address(self):
        self._sync(
            meta(
                repo_url="https://github.com/example/app",
                embed=True,
                initial_visibility="restricted",
                case_study=CaseStudy(
                    problem="p",
                    solution="s",
                    screenshots=(("cases/ext/a.png", "First"), ("cases/ext/b.png", "Second")),
                ),
            )
        )
        project = Project.objects.get(slug="ext")
        self.assertEqual(project.kind, Project.Kind.EXTERNAL)
        self.assertEqual(project.external_url, "https://ext.example.com/app/")
        self.assertEqual(project.url_prefix, "")
        self.assertEqual(project.repo_url, "https://github.com/example/app")
        self.assertTrue(project.embed)
        self.assertEqual(project.visibility, Project.Visibility.RESTRICTED)
        self.assertEqual(
            project.case_screenshots,
            [["cases/ext/a.png", "First"], ["cases/ext/b.png", "Second"]],
        )
        # Existing demos keep their kind.
        self.assertEqual(Project.objects.get(slug="hello-llm").kind, Project.Kind.DEMO)

    def test_resync_is_idempotent_and_keeps_admin_fields(self):
        self._sync(meta())
        project = Project.objects.get(slug="ext")
        project.visibility = Project.Visibility.AUTHENTICATED
        project.is_active = False
        project.save()
        out, _ = self._sync(meta(title="Renamed"))
        project.refresh_from_db()
        self.assertEqual(Project.objects.filter(slug="ext").count(), 1)
        self.assertEqual(project.title, "Renamed")
        self.assertEqual(project.visibility, Project.Visibility.AUTHENTICATED)
        self.assertFalse(project.is_active)
        self.assertIn("0 created, 3 updated", out)

    def test_kind_follows_the_declaration(self):
        """A slug that moves between a demo and an external project flips kind."""
        self._sync(meta())
        self.assertEqual(Project.objects.get(slug="ext").kind, Project.Kind.EXTERNAL)
        self._sync(meta(url="/demos/ext/"))
        project = Project.objects.get(slug="ext")
        self.assertEqual(project.kind, Project.Kind.EXTERNAL)
        self.assertEqual(project.external_url, "/demos/ext/")
        # Dropping the declaration leaves the row (admin decides its fate).
        self._sync()
        self.assertEqual(Project.objects.filter(slug="ext").count(), 1)

    def test_demo_and_external_sharing_a_slug_are_both_skipped(self):
        _, err = self._sync(meta(slug="hello-llm", url="https://ext.example.com/"))
        self.assertIn("more than one declaration", err)
        # Neither declaration won: only the untouched demo remains.
        self.assertEqual(
            Project.objects.get(slug="vosynverse").kind, Project.Kind.DEMO
        )
        self.assertEqual(list(Project.objects.values_list("slug", flat=True)), ["vosynverse"])

    def test_invalid_declarations_are_skipped_with_a_reason(self):
        cases = {
            meta(url="javascript:alert(1)"): "url must be an http(s) URL",
            meta(url="//evil.example.com/"): "single '/'",
            meta(url="/\\evil.example.com/"): "single '/'",
            meta(url="ftp://ext.example.com/"): "url must be an http(s) URL",
            meta(url=""): "url address is required",
            meta(repo_url="gopher://x/"): "repo_url must be an http(s) URL",
            meta(url="http://ext.example.com/", embed=True): "embed=True requires",
        }
        for declaration, reason in cases.items():
            with self.subTest(url=declaration.url, repo=declaration.repo_url):
                _, err = self._sync(declaration)
                self.assertNotIn("ext", [p.slug for p in Project.objects.all()])
                self.assertIn(reason, err)
        # Site-relative addresses and empty repo_url are fine.
        out, err = self._sync(meta(url="/ext/tankhop/", embed=True))
        self.assertEqual(err, "")
        self.assertIn("1 created", out)

    def test_real_declarations_are_discovered(self):
        out = StringIO()
        call_command("sync_projects", stdout=out)
        slugs = set(Project.objects.values_list("slug", flat=True))
        self.assertIn("daxiao-calls", slugs)
        self.assertIn("tankhop", slugs)
        tankhop = Project.objects.get(slug="tankhop")
        self.assertEqual(tankhop.external_url, "/ext/tankhop/")
        self.assertEqual(tankhop.entry_url, "/embed/tankhop/")


class LaunchTests(TestCase):
    def setUp(self):
        self.linked = make_external("linked", repo_url="https://github.com/example/linked")
        self.authed = make_external(
            "login-only", visibility=Project.Visibility.AUTHENTICATED
        )
        self.secret = make_external("secret-external", visibility=Project.Visibility.RESTRICTED)
        self.zombie = make_external("zombie-external", is_active=False)
        self.demo = Project.objects.create(slug="demo", title="Demo", url_prefix="/demos/demo/")
        self.stranger = User.objects.create_user("stranger", password="pw")
        self.granted = User.objects.create_user("granted", password="pw")
        self.granted.restricted_projects.add(self.secret)

    def test_anonymous_public_redirects_to_the_address(self):
        response = self.client.get("/go/linked/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "https://ext.example.com/app/")

    def test_anonymous_non_public_redirects_to_login_with_next(self):
        for slug in ("login-only", "secret-external"):
            with self.subTest(slug=slug):
                response = self.client.get(f"/go/{slug}/")
                self.assertEqual(response.status_code, 302)
                self.assertEqual(
                    response["Location"], f"/accounts/login/?next=/go/{slug}/"
                )

    def test_logged_in_without_grant_gets_404_without_title(self):
        self.client.force_login(self.stranger)
        response = self.client.get("/go/secret-external/")
        self.assertEqual(response.status_code, 404)
        self.assertNotIn("Secret-External App", response.content.decode())

    def test_granted_user_is_redirected(self):
        self.client.force_login(self.granted)
        response = self.client.get("/go/secret-external/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "https://ext.example.com/app/")

    def test_inactive_or_missing_404(self):
        for slug in ("zombie-external", "nope"):
            with self.subTest(slug=slug):
                self.assertEqual(self.client.get(f"/go/{slug}/").status_code, 404)

    def test_demo_launches_at_its_mount_path(self):
        response = self.client.get("/go/demo/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/demos/demo/")

    def test_post_is_rejected(self):
        response = self.client.post("/go/linked/")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(self.client.head("/go/linked/").status_code, 302)


class EmbedTests(TestCase):
    def setUp(self):
        self.framed = make_external("framed", external_url="/ext/framed/", embed=True)
        self.linked = make_external("linked")
        self.secret = make_external(
            "secret-external", external_url="/ext/secret/", embed=True,
            visibility=Project.Visibility.RESTRICTED,
        )
        # Plain-http targets are never framed (mixed content on an https page).
        self.http = make_external(
            "http-framed", external_url="http://ext.example.com/", embed=True
        )
        self.demo = Project.objects.create(slug="demo", title="Demo", url_prefix="/demos/demo/")
        self.stranger = User.objects.create_user("stranger", password="pw")
        self.granted = User.objects.create_user("granted", password="pw")
        self.granted.restricted_projects.add(self.secret)

    def test_anonymous_public_sees_host_page_with_declared_src(self):
        response = self.client.get("/embed/framed/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<iframe class="anth-embed-frame" src="/ext/framed/"')
        self.assertContains(response, '<meta name="robots" content="noindex">')
        self.assertContains(response, "Open in new tab")
        self.assertContains(response, f'href="/go/framed/" target="_blank"')
        self.assertContains(response, 'title="Framed App"')
        # A standalone layout: no site navbar or footer around the frame.
        self.assertNotContains(response, "anth-navbar")

    def test_anonymous_non_public_redirects_to_login_with_next(self):
        response = self.client.get("/embed/secret-external/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response["Location"], "/accounts/login/?next=/embed/secret-external/"
        )

    def test_logged_in_without_grant_gets_404_without_title(self):
        self.client.force_login(self.stranger)
        response = self.client.get("/embed/secret-external/")
        self.assertEqual(response.status_code, 404)
        self.assertNotIn("Secret-External App", response.content.decode())

    def test_embed_page_only_for_embeddable_external_projects(self):
        for slug in ("linked", "demo", "http-framed", "nope"):
            with self.subTest(slug=slug):
                self.assertEqual(self.client.get(f"/embed/{slug}/").status_code, 404)

    def test_plain_http_target_launches_by_redirect_instead(self):
        self.assertEqual(self.http.entry_url, "/go/http-framed/")
        self.assertEqual(self.client.get("/go/http-framed/").status_code, 302)


class AuthCheckTests(TestCase):
    def setUp(self):
        self.public = make_external("ext")
        self.authed = make_external("login-only", visibility=Project.Visibility.AUTHENTICATED)
        self.secret = make_external("secret-external", visibility=Project.Visibility.RESTRICTED)
        self.zombie = make_external("zombie-external", is_active=False)
        self.stranger = User.objects.create_user("stranger", password="pw")
        self.granted = User.objects.create_user("granted", password="pw")
        self.granted.restricted_projects.add(self.secret)

    def test_anonymous_matrix(self):
        expected = {"ext": 204, "login-only": 401, "secret-external": 401, "zombie-external": 401, "nope": 401}
        for slug, status in expected.items():
            with self.subTest(slug=slug):
                response = self.client.get(f"/internal/auth/{slug}/")
                self.assertEqual(response.status_code, status)
                self.assertEqual(response["Cache-Control"], "max-age=0, no-cache, no-store, must-revalidate, private")
                self.assertEqual(response.content, b"")

    def test_logged_in_matrix(self):
        expected = {"ext": 204, "login-only": 204, "secret-external": 403, "zombie-external": 403, "nope": 403}
        self.client.force_login(self.stranger)
        for slug, status in expected.items():
            with self.subTest(slug=slug):
                self.assertEqual(self.client.get(f"/internal/auth/{slug}/").status_code, status)

    def test_granted_user_allowed(self):
        self.client.force_login(self.granted)
        self.assertEqual(self.client.get("/internal/auth/secret-external/").status_code, 204)

    def test_post_is_rejected(self):
        self.assertEqual(self.client.post("/internal/auth/ext/").status_code, 405)

    def test_endpoint_path_matches_site_relative_declaration(self):
        self.assertEqual(reverse("project-auth-check", args=["tankhop"]), "/internal/auth/tankhop/")


class CardRenderingTests(TestCase):
    def card(self, project):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        start = html.index('anth-tag flex-shrink-0">' + project.slug + '<')
        return html[start - 400 : start + 1200]

    def test_demo_card_opens_in_same_tab_without_source(self):
        project = Project.objects.create(
            slug="demo", title="Demo Card", url_prefix="/demos/demo/"
        )
        card = self.card(project)
        self.assertIn('href="/demos/demo/">Demo Card</a>', card)
        self.assertIn('href="/demos/demo/">Open demo', card)
        self.assertNotIn("Live demo", card)
        self.assertNotIn("Source", card)

    def test_embedded_external_card_opens_host_page_in_same_tab(self):
        project = make_external("framed", external_url="/ext/framed/", embed=True)
        card = self.card(project)
        self.assertIn('href="/embed/framed/">Framed App</a>', card)
        self.assertIn('href="/embed/framed/">Open demo', card)
        self.assertNotIn("Live demo", card)
        self.assertNotIn("_blank", card)

    def test_link_out_card_opens_new_tab_with_source(self):
        project = make_external(
            "linked", repo_url="https://github.com/example/linked"
        )
        card = self.card(project)
        self.assertIn('href="/go/linked/" target="_blank" rel="noopener">Linked App</a>', card)
        self.assertIn('href="/go/linked/" target="_blank" rel="noopener">Live demo', card)
        self.assertIn(
            'href="https://github.com/example/linked" target="_blank" rel="noopener">Source', card
        )

    def test_link_out_card_without_source(self):
        project = make_external("linked")
        self.assertNotIn("Source", self.card(project))

    def test_hero_covers_both_kinds(self):
        self.assertContains(self.client.get(reverse("home")), "standalone project")


class CasePageExternalTests(TestCase):
    def case_project(self, **fields):
        project = make_external("ext", case_problem="p", case_solution="s", **fields)
        return project

    def test_link_out_case_page_ctas(self):
        self.case_project(repo_url="https://github.com/example/linked")
        response = self.client.get("/cases/ext/")
        self.assertContains(response, 'href="/go/ext/" target="_blank" rel="noopener">Live demo')
        self.assertContains(
            response, 'href="https://github.com/example/linked" target="_blank" rel="noopener">Source code'
        )
        self.assertNotContains(response, ">Open demo")
        self.assertNotContains(response, "anth-shot")

    def test_embedded_case_page_cta(self):
        self.case_project(external_url="/ext/ext/", embed=True)
        response = self.client.get("/cases/ext/")
        self.assertContains(response, 'href="/embed/ext/">Open demo')
        self.assertNotContains(response, "Live demo")

    def test_screenshots_render_with_captions_and_og_fallback(self):
        # Real static paths: with manifest storage (DEBUG off in the deploy
        # container) {% static %} resolves through collectstatic's manifest.
        shots = [
            ["cases/daxiao-calls/market-chart.png", "First shot"],
            ["cases/daxiao-calls/agent-trace.png", "Second shot"],
        ]
        self.case_project(case_screenshots=shots)
        response = self.client.get("/cases/ext/")
        html = response.content.decode()
        self.assertIn('alt="First shot"', html)
        self.assertIn('alt="Second shot"', html)
        self.assertEqual(html.count("loading=\"lazy\""), 2)
        self.assertIn("First shot</figcaption>", html)
        self.assertEqual(response.context["og_image"], shots[0][0])


class ProjectAdminTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            "staff", password="pw", is_staff=True, is_superuser=True
        )
        self.external = make_external("ext", external_url="/ext/ext/", embed=True)
        self.client.force_login(self.staff)

    def test_list_and_change_pages_render(self):
        self.assertEqual(self.client.get("/admin/gallery/project/").status_code, 200)
        response = self.client.get("/admin/gallery/project/%d/change/" % self.external.pk)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("under a site path behind the auth endpoint", html)
        # External fields are read-only in the admin.
        self.assertNotIn('name="external_url"', html)
        # Declared Chinese content is code-owned: no editing entry at all.
        self.assertNotIn('name="title_zh"', html)
        self.assertNotIn('name="case_problem_zh"', html)
