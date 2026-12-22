"""Platform shell translation and English SEO/API-boundary rendering."""
import re
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from django.utils import translation

from common.registry import CaseStudy, DemoMeta, ExternalProjectMeta
from .models import Project
from .test_case import make_project
from .test_external import make_external


class SyncChineseDeclarationTests(TestCase):
    """Project content is code-declared, so Chinese rides the same sync path."""

    def _sync(self, *metas):
        out, err = StringIO(), StringIO()
        with patch(
            "gallery.management.commands.sync_projects.iter_external_metas",
            return_value=list(metas),
        ):
            call_command("sync_projects", stdout=out, stderr=err)
        return out.getvalue(), err.getvalue()

    def test_demo_chinese_fields_land_in_db(self):
        out, err = StringIO(), StringIO()
        meta = DemoMeta(
            slug="cn-demo",
            title="English title",
            summary="English summary",
            tags=("a",),
            url_prefix="/demos/cn-demo/",
            title_zh="中文标题",
            summary_zh="中文摘要",
            tags_zh=("甲",),
            case_study=CaseStudy(
                problem="p",
                solution="s",
                results="r",
                problem_zh="问题",
                solution_zh="方案",
                results_zh="成果",
                screenshots=(("a.png", "One"), ("b.png", "Two")),
                screenshots_zh=(("a.png", "第一"), ("b.png", "第二")),
            ),
        )
        with patch(
            "gallery.management.commands.sync_projects.iter_demo_metas",
            return_value=[meta],
        ):
            call_command("sync_projects", stdout=out, stderr=err)
        self.assertEqual(err.getvalue(), "")
        project = Project.objects.get(slug="cn-demo")
        self.assertEqual(project.title_zh, "中文标题")
        self.assertEqual(project.summary_zh, "中文摘要")
        self.assertEqual(project.tags_zh, ["甲"])
        self.assertEqual(project.case_problem_zh, "问题")
        self.assertEqual(project.case_results_zh, "成果")
        self.assertEqual(
            project.case_screenshots_zh, [["a.png", "第一"], ["b.png", "第二"]]
        )
        # English content is untouched.
        self.assertEqual(project.title, "English title")
        self.assertEqual(
            project.case_screenshots, [["a.png", "One"], ["b.png", "Two"]]
        )

    def test_resync_is_idempotent_and_clears_removed_chinese(self):
        self._sync(
            ExternalProjectMeta(
                slug="ext", title="E", url="https://e.example.com/", title_zh="乙"
            )
        )
        self._sync(
            ExternalProjectMeta(
                slug="ext", title="E", url="https://e.example.com/", title_zh="乙"
            )
        )
        self.assertEqual(Project.objects.filter(slug="ext").count(), 1)
        self.assertEqual(Project.objects.get(slug="ext").title_zh, "乙")
        # Dropping the declaration clears the Chinese field on the next sync.
        self._sync(ExternalProjectMeta(slug="ext", title="E", url="https://e.example.com/"))
        self.assertEqual(Project.objects.get(slug="ext").title_zh, "")

    def test_screenshot_order_mismatch_skips_the_declaration(self):
        _, err = self._sync(
            ExternalProjectMeta(
                slug="ext",
                title="E",
                url="https://e.example.com/",
                case_study=CaseStudy(
                    problem="p",
                    solution="s",
                    screenshots=(("a.png", "One"), ("b.png", "Two")),
                    screenshots_zh=(("b.png", "第二"), ("a.png", "第一")),
                ),
            )
        )
        self.assertIn("same image order", err)
        self.assertFalse(Project.objects.filter(slug="ext").exists())


class ProjectFallbackTests(TestCase):
    def setUp(self):
        self.project = Project.objects.create(
            slug="fb",
            title="Title",
            summary="Summary",
            tags=["en-a", "en-b"],
            case_problem="problem",
            case_solution="solution",
            case_results="",
            case_screenshots=[["a.png", "One"]],
            title_zh="标题",
            tags_zh=["甲", "乙"],
            case_problem_zh="问题",
            case_screenshots_zh=[["a.png", "第一"]],
        )

    def _localized(self, language):
        with translation.override(language):
            return (
                self.project.localized_title,
                self.project.localized_summary,
                self.project.localized_tags,
                self.project.localized_case_problem,
                self.project.localized_case_results,
                self.project.localized_case_screenshots,
            )

    def test_chinese_falls_back_per_field(self):
        title, summary, tags, problem, results, shots = self._localized("zh-hans")
        self.assertEqual(title, "标题")
        self.assertEqual(problem, "问题")
        self.assertEqual(tags, ["甲", "乙"])
        self.assertEqual(shots, [["a.png", "第一"]])
        # Missing Chinese falls back to English instead of rendering empty.
        self.assertEqual(summary, "Summary")
        self.assertEqual(results, "")

    def test_english_always_wins(self):
        title, summary, tags, problem, _, shots = self._localized("en")
        self.assertEqual((title, summary, problem), ("Title", "Summary", "problem"))
        self.assertEqual(tags, ["en-a", "en-b"])
        self.assertEqual(shots, [["a.png", "One"]])

    def test_partial_lists_fall_back_as_whole_lists(self):
        self.project.tags_zh = ["甲"]
        self.project.save()
        with translation.override("zh-hans"):
            self.assertEqual(self.project.localized_tags, ["甲"])
        self.project.tags_zh = []
        self.project.save()
        with translation.override("zh-hans"):
            self.assertEqual(self.project.localized_tags, ["en-a", "en-b"])
            self.assertEqual(self.project.localized_case_screenshots, [["a.png", "第一"]])


class ShellTranslationTests(TestCase):
    def test_home_and_login_shell_render_chinese(self):
        self.client.cookies["anthology_lang"] = "zh-hans"
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, 'lang="zh-hans"')
        self.assertContains(home, "项目")
        self.assertContains(home, "暂时还没有 demo")

        login = self.client.get("/accounts/login/")
        self.assertEqual(login.status_code, 200)
        self.assertContains(login, 'lang="zh-hans"')
        self.assertContains(login, "用户名")
        self.assertContains(login, "密码")


class EnglishSeoBoundaryTests(TestCase):
    def setUp(self):
        self.project = make_project("open")
        # Chinese content exists, so "metadata stays English" is a real boundary.
        self.project.title_zh = "公开案例"
        self.project.case_solution_zh = "中文方案说明。"
        self.project.save()

    def _canonical(self, response):
        """Canonical URL as rendered (origin comes from CANONICAL_ORIGIN env)."""
        return re.search(
            r'<link rel="canonical" href="([^"]+)"', response.content.decode()
        ).group(1)

    def test_canonical_and_social_metadata_stay_english(self):
        canonical = self._canonical(self.client.get("/cases/open/"))
        self.assertTrue(canonical.endswith("/cases/open/"))
        self.assertNotIn("/zh/", canonical)

        self.client.cookies["anthology_lang"] = "zh-hans"
        response = self.client.get("/cases/open/")
        self.assertContains(response, 'lang="zh-hans"')
        self.assertContains(response, "中文方案说明。")
        self.assertEqual(self._canonical(response), canonical)
        self.assertContains(response, 'property="og:title" content="Open — Anthology case study"')
        self.assertContains(response, 'name="description" content="The solution narrative."')
        self.assertContains(response, 'name="twitter:title" content="Open — Anthology case study"')
        self.assertContains(response, '"@type": "SoftwareApplication"')
        self.assertContains(response, '"name": "Open"')
        self.assertNotContains(response, '"name": "公开案例"')

    def test_sitemap_does_not_add_language_urls(self):
        response = self.client.get("/sitemap.xml", HTTP_ACCEPT_LANGUAGE="zh-Hans")
        content = response.content.decode()
        self.assertIn("/cases/open/", content)
        self.assertNotIn("/zh/", content)


class EmbedShellTests(TestCase):
    def test_embed_bar_is_localized_but_iframe_src_is_stable(self):
        make_external(
            "framed", external_url="/ext/framed/", embed=True, title_zh="外框应用"
        )
        self.client.cookies["anthology_lang"] = "zh-hans"
        response = self.client.get("/embed/framed/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'lang="zh-hans"')
        self.assertContains(response, "在新标签页打开")
        self.assertContains(response, '<span class="anth-embed-title">外框应用</span>')
        self.assertContains(response, 'src="/ext/framed/"')
        del self.client.cookies["anthology_lang"]
        english = self.client.get("/embed/framed/", HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(english, '<span class="anth-embed-title">Framed App</span>')
        self.assertContains(english, 'src="/ext/framed/"')


class ChineseCardAndCaseTests(TestCase):
    def setUp(self):
        self.project = Project.objects.create(
            slug="cn",
            title="English Title",
            summary="English summary",
            tags=["en-a", "en-b"],
            url_prefix="/demos/cn/",
            case_problem="The problem.",
            case_solution="The solution.",
            case_stack="Django\nhttpx",
            case_results="Shipped",
            case_screenshots=[["cases/daxiao-calls/market-chart.png", "One"]],
            title_zh="中文标题",
            tags_zh=["甲", "乙"],
            case_problem_zh="问题陈述。",
            case_stack_zh="Django\nhttpx",
            case_screenshots_zh=[["cases/daxiao-calls/market-chart.png", "第一张"]],
        )

    def test_gallery_card_follows_active_language(self):
        english = self.client.get("/")
        self.assertContains(english, ">English Title</a>")
        self.assertContains(english, "English summary")
        self.assertNotContains(english, "中文标题")
        self.client.cookies["anthology_lang"] = "zh-hans"
        chinese = self.client.get("/")
        self.assertContains(chinese, ">中文标题</a>")
        self.assertContains(chinese, ">甲<")
        # summary_zh was never declared: the card falls back, never blank.
        self.assertContains(chinese, "English summary")

    def test_case_page_follows_active_language(self):
        self.client.cookies["anthology_lang"] = "zh-hans"
        response = self.client.get("/cases/cn/")
        html = response.content.decode()
        self.assertIn("中文标题", html)
        self.assertIn("问题陈述。", html)
        self.assertIn("第一张</figcaption>", html)
        self.assertNotIn("One</figcaption>", html)
        # Partial Chinese: untranslated fields stay English.
        self.assertIn("The solution.", html)
        self.assertIn("Shipped", html)

    def test_english_request_never_sees_chinese(self):
        html = self.client.get("/cases/cn/").content.decode()
        self.assertIn("English Title", html)
        self.assertIn("The problem.", html)
        self.assertIn("One</figcaption>", html)
        self.assertNotIn("中文标题", html)


class ApiLanguageBoundaryTests(TestCase):
    """The public API is a machine contract: it stays English in every language."""

    def setUp(self):
        Project.objects.create(
            slug="open",
            title="Open",
            summary="English summary",
            tags=["en"],
            url_prefix="/demos/open/",
            case_problem="p",
            case_solution="s",
            title_zh="公开",
            summary_zh="中文摘要",
            tags_zh=["甲"],
        )

    def test_list_and_detail_ignore_browser_and_cookie_language(self):
        self.client.cookies["anthology_lang"] = "zh-hans"
        item = self.client.get(
            "/api/v1/projects/", HTTP_ACCEPT_LANGUAGE="zh-Hans,zh;q=0.9"
        ).json()["results"][0]
        self.assertEqual(item["title"], "Open")
        self.assertEqual(item["summary"], "English summary")
        self.assertEqual(item["tags"], ["en"])
        detail = self.client.get("/api/v1/projects/open/").content.decode()
        self.assertNotIn("公开", detail)
        self.assertNotIn("_zh", detail)

    def test_schema_exposes_no_language_parameters_or_fields(self):
        content = self.client.get(
            "/api/schema.yaml", HTTP_ACCEPT_LANGUAGE="zh-Hans"
        ).content.decode()
        self.assertIn("/api/v1/projects", content)
        self.assertNotIn("_zh", content)
        self.assertNotIn("accept-language", content.lower())


class DemoInternalsBoundaryTests(TestCase):
    """Demo business pages own their own copy; this change translates the shell."""

    def test_demo_body_copy_stays_english_under_chinese(self):
        from common.models import User

        User.objects.create_user("viewer", password="pw")
        Project.objects.create(slug="hello-llm", title="Hello LLM", url_prefix="/demos/hello-llm/")
        self.client.force_login(User.objects.get(username="viewer"))
        self.client.cookies["anthology_lang"] = "zh-hans"
        html = self.client.get("/demos/hello-llm/").content.decode()
        self.assertIn('lang="zh-hans"', html)
        self.assertIn("Minimal end-to-end sample", html)
        self.assertIn(
            "chat demo driven by the Anthology unified gateway.", html
        )

    def test_demo_templates_declare_no_translatable_strings(self):
        for path in (Path(__file__).resolve().parents[1] / "demos").rglob("*.html"):
            with self.subTest(template=path.name):
                text = path.read_text()
                self.assertNotIn("{% translate", text)
                self.assertNotIn("{% blocktranslate", text)
                self.assertNotIn("gettext", text)
