from django.core.management.base import BaseCommand

from common.registry import iter_demo_metas, project_url_error, screenshots_error
from gallery.external import iter_external_metas
from gallery.models import Project


class Command(BaseCommand):
    help = (
        "Upsert gallery.Project rows from the demo apps' anthology_meta "
        "declarations and the external projects declared under "
        "gallery/external/. Code fields (title/summary/tags/address/case "
        "content) are refreshed; admin-owned fields (visibility, restricted "
        "users/groups, is_active) are preserved on update."
    )

    def _error(self, meta, reason):
        self.stderr.write(
            self.style.ERROR(f"Declaration {meta.slug!r} ({meta.title!r}): {reason}; skipped.")
        )

    def _links_error(self, meta):
        """Why `links`/`links_zh` cannot be used as card links, or "" if valid."""
        for label, address in meta.links:
            if not label:
                return "link labels must not be empty"
            if message := project_url_error(address):
                return f"link {address!r}: {message}"
        if meta.links_zh and len(meta.links_zh) != len(meta.links):
            # Like screenshots_zh, the translated list mirrors the English one;
            # a mismatched count would silently desync the labels.
            return "links_zh must have the same number of entries as links"
        return ""

    def _defaults(self, meta, kind, address, repo_url, embed):
        case = meta.case_study or None
        external = kind == Project.Kind.EXTERNAL
        return {
            "title": meta.title,
            "summary": meta.summary,
            "tags": list(meta.tags),
            "title_zh": meta.title_zh,
            "summary_zh": meta.summary_zh,
            "tags_zh": list(meta.tags_zh),
            "links": [list(pair) for pair in meta.links],
            "links_zh": [list(pair) for pair in meta.links_zh],
            "kind": kind,
            "url_prefix": "" if external else address,
            "external_url": address if external else "",
            "repo_url": repo_url,
            "embed": embed,
            # Case content is code-authoritative: dropping the
            # declaration clears the fields on the next sync.
            "case_problem": case.problem if case else "",
            "case_solution": case.solution if case else "",
            "case_stack": case.stack if case else "",
            "case_results": case.results if case else "",
            "case_og_image": case.og_image if case else "",
            "case_screenshots": [list(pair) for pair in case.screenshots] if case else [],
            "case_problem_zh": case.problem_zh if case else "",
            "case_solution_zh": case.solution_zh if case else "",
            "case_stack_zh": case.stack_zh if case else "",
            "case_results_zh": case.results_zh if case else "",
            "case_screenshots_zh": [list(pair) for pair in case.screenshots_zh] if case else [],
        }

    def _collect(self):
        """Yield (meta, defaults) for every valid declaration. A slug declared
        twice is dropped from both so neither wins silently."""
        candidates = []
        for meta in iter_demo_metas():
            if not meta.slug or not meta.url_prefix:
                self._error(meta, "DemoMeta needs both slug and url_prefix")
                continue
            case_error = screenshots_error(meta.case_study)
            if case_error:
                self._error(meta, case_error)
                continue
            if links_error := self._links_error(meta):
                self._error(meta, links_error)
                continue
            candidates.append(
                (meta, self._defaults(meta, Project.Kind.DEMO, meta.url_prefix, meta.repo_url, False))
            )

        for meta in iter_external_metas():
            if not meta.slug:
                self._error(meta, "declaration needs a slug")
                continue
            invalid = [
                f"{label} {message}"
                for label, value, allow_empty in (
                    ("url", meta.url, False),
                    ("repo_url", meta.repo_url, True),
                )
                if (message := project_url_error(value, allow_empty=allow_empty))
            ]
            # The platform is served over https; the browser would block an
            # http iframe as mixed content, so embed only secure targets.
            if meta.embed and meta.url.startswith("http://"):
                invalid.append("embed=True requires an https URL or a site-relative path")
            if case_error := screenshots_error(meta.case_study):
                invalid.append(case_error)
            if links_error := self._links_error(meta):
                invalid.append(links_error)
            if invalid:
                self._error(meta, "; ".join(invalid))
                continue
            candidates.append(
                (meta, self._defaults(meta, Project.Kind.EXTERNAL, meta.url, meta.repo_url, meta.embed))
            )

        slugs = [meta.slug for meta, _ in candidates]
        for meta, defaults in candidates:
            if slugs.count(meta.slug) > 1:
                self._error(meta, "slug is declared by more than one declaration")
                continue
            yield meta, defaults

    def handle(self, *args, **options):
        created = updated = 0
        for meta, defaults in self._collect():
            project, was_created = Project.objects.update_or_create(
                slug=meta.slug, defaults=defaults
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
