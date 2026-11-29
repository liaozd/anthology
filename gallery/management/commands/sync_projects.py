from django.core.management.base import BaseCommand

from common.registry import iter_demo_metas
from gallery.models import Project


class Command(BaseCommand):
    help = (
        "Upsert gallery.Project rows from each demo app's anthology_meta "
        "declaration. Code fields (title/summary/tags/url_prefix) are "
        "refreshed; admin-owned fields (visibility, restricted users/groups, "
        "is_active) are preserved on update."
    )

    def handle(self, *args, **options):
        created = updated = 0
        for meta in iter_demo_metas():
            if not meta.slug or not meta.url_prefix:
                self.stderr.write(
                    self.style.ERROR(
                        f"DemoMeta {meta.title!r} needs both slug and url_prefix; skipped."
                    )
                )
                continue
            case = meta.case_study
            project, was_created = Project.objects.update_or_create(
                slug=meta.slug,
                defaults={
                    "title": meta.title,
                    "summary": meta.summary,
                    "tags": list(meta.tags),
                    "url_prefix": meta.url_prefix,
                    # Case content is code-authoritative: dropping the
                    # declaration clears the fields on the next sync.
                    "case_problem": case.problem if case else "",
                    "case_solution": case.solution if case else "",
                    "case_stack": case.stack if case else "",
                    "case_results": case.results if case else "",
                    "case_og_image": case.og_image if case else "",
                },
            )
            if was_created:
                # Initial visibility comes from the declaration; afterwards the admin owns it.
                if meta.initial_visibility in Project.Visibility.values:
                    project.visibility = meta.initial_visibility
                    project.save(update_fields=["visibility"])
                created += 1
            else:
                updated += 1
        self.stdout.write(
            self.style.SUCCESS(f"sync_projects: {created} created, {updated} updated")
        )
