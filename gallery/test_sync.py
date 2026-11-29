"""sync_projects: declaration upsert behavior (task 2.2)."""
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from .models import Project


class SyncProjectsTests(TestCase):
    def _sync(self):
        out = StringIO()
        call_command("sync_projects", stdout=out)
        return out.getvalue()

    def test_creates_project_from_hello_llm_meta(self):
        self._sync()
        project = Project.objects.get(slug="hello-llm")
        self.assertEqual(project.title, "Hello LLM")
        self.assertIn("llm-gateway", project.tags)
        self.assertEqual(project.url_prefix, "/demos/hello-llm/")
        self.assertEqual(project.visibility, Project.Visibility.PUBLIC)

    def test_repeated_runs_do_not_duplicate(self):
        self._sync()
        self._sync()
        self.assertEqual(Project.objects.filter(slug="hello-llm").count(), 1)

    def test_admin_owned_fields_survive_resync(self):
        self._sync()
        project = Project.objects.get(slug="hello-llm")
        project.visibility = Project.Visibility.RESTRICTED
        project.is_active = False
        project.save()
        self._sync()
        project.refresh_from_db()
        self.assertEqual(project.visibility, Project.Visibility.RESTRICTED)
        self.assertFalse(project.is_active)
        # Code-owned fields are still refreshed.
        self.assertEqual(project.title, "Hello LLM")
