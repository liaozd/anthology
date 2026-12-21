"""Registry protocol defaults and the `screenshots_zh` alignment rule."""
from django.test import SimpleTestCase

from common.registry import CaseStudy, DemoMeta, ExternalProjectMeta, screenshots_error


class DeclarationDefaultsTests(SimpleTestCase):
    def test_english_only_declarations_still_construct(self):
        demo = DemoMeta(slug="d", title="D", url_prefix="/demos/d/")
        external = ExternalProjectMeta(slug="e", title="E", url="https://e.example.com/")
        case = CaseStudy(problem="p", solution="s")
        for value in (demo, external):
            self.assertEqual(value.title_zh, "")
            self.assertEqual(value.summary_zh, "")
            self.assertEqual(value.tags_zh, ())
        self.assertEqual(case.problem_zh, "")
        self.assertEqual(case.solution_zh, "")
        self.assertEqual(case.stack_zh, "")
        self.assertEqual(case.results_zh, "")
        self.assertEqual(case.screenshots_zh, ())


class ScreenshotsErrorTests(SimpleTestCase):
    def test_no_chinese_or_nothing_to_align(self):
        self.assertEqual(screenshots_error(None), "")
        self.assertEqual(screenshots_error(CaseStudy()), "")
        self.assertEqual(
            screenshots_error(
                CaseStudy(screenshots=(("a.png", "A"),), screenshots_zh=(("a.png", "甲"),))
            ),
            "",
        )

    def test_mismatched_order_or_paths_are_rejected(self):
        english = (("a.png", "A"), ("b.png", "B"))
        for zh in (
            (("a.png", "甲"),),
            (("b.png", "乙"), ("a.png", "甲")),
            (("a.png", "甲"), ("c.png", "丙")),
        ):
            with self.subTest(zh=zh):
                self.assertIn(
                    "same image order", screenshots_error(CaseStudy(screenshots=english, screenshots_zh=zh))
                )
