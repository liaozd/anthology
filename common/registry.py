"""Project registration protocol.

Each bid demo app declares a `META` object in its `anthology_meta.py`
module, each external project in a module under `gallery/external/`. The
gallery upserts these declarations into `gallery.Project` via
`manage.py sync_projects`; the admin then owns visibility/granting.
"""
from dataclasses import dataclass, field
from importlib import import_module
from urllib.parse import urlparse


@dataclass(frozen=True)
class CaseStudy:
    """Code-declared case-study narrative for a project. `stack`/`results` are
    newline-separated items; `og_image` is an optional static file path.
    `screenshots` is an ordered sequence of `(static_path, caption)` pairs.
    `*_zh` fields are optional simplified-Chinese display content; `screenshots_zh`
    must keep the same order as `screenshots` and replace only captions."""

    problem: str = ""
    solution: str = ""
    stack: str = ""
    results: str = ""
    og_image: str = ""
    screenshots: tuple = field(default_factory=tuple)
    problem_zh: str = ""
    solution_zh: str = ""
    stack_zh: str = ""
    results_zh: str = ""
    screenshots_zh: tuple = field(default_factory=tuple)


@dataclass(frozen=True)
class DemoMeta:
    slug: str
    title: str
    summary: str = ""
    tags: tuple = field(default_factory=tuple)
    url_prefix: str = ""
    initial_visibility: str = "public"
    repo_url: str = ""
    # Extra card links as (label, address) pairs, e.g. a mobile-only page.
    # Addresses follow the same rules as external urls (http(s) or a
    # site-relative path); `links_zh` replaces the whole list for zh.
    links: tuple = field(default_factory=tuple)
    links_zh: tuple = field(default_factory=tuple)
    case_study: CaseStudy | None = None
    title_zh: str = ""
    summary_zh: str = ""
    tags_zh: tuple = field(default_factory=tuple)


@dataclass(frozen=True)
class ExternalProjectMeta:
    """A project that lives outside this repo (own repository and/or deployment).

    `url` is where the application itself is served: an http(s) URL, or a
    site-relative path when it is mounted behind this platform's entry
    nginx. `embed` shows it inside the platform's embed host page instead of
    redirecting to it.
    """

    slug: str
    title: str
    url: str
    summary: str = ""
    tags: tuple = field(default_factory=tuple)
    repo_url: str = ""
    embed: bool = False
    initial_visibility: str = "public"
    # Extra card links as (label, address) pairs, same rules as `url`.
    links: tuple = field(default_factory=tuple)
    links_zh: tuple = field(default_factory=tuple)
    case_study: CaseStudy | None = None
    title_zh: str = ""
    summary_zh: str = ""
    tags_zh: tuple = field(default_factory=tuple)


def screenshots_error(case):
    """Why `screenshots_zh` cannot replace English captions, or "" if it can."""
    if case is None or not case.screenshots_zh:
        return ""
    english_paths = tuple(path for path, _ in case.screenshots)
    chinese_paths = tuple(path for path, _ in case.screenshots_zh)
    if english_paths != chinese_paths:
        return "screenshots_zh must keep the same image order as screenshots"
    return ""


def project_url_error(url, *, allow_empty=False):
    """Why `url` cannot be used as a project address, or "" when it is valid.

    Accepts http(s) URLs and site-relative paths that start with a single "/"
    (so "//host" and "/\\host" cannot resolve to an off-site address).
    """
    if not url:
        return "" if allow_empty else "address is required"
    if url.startswith("/"):
        if url.startswith("//") or url[1:].startswith("\\"):
            return "site-relative paths must start with a single '/'"
        return ""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return "must be an http(s) URL or a site-relative path"
    return ""


def iter_demo_metas():
    """Yield the DemoMeta declared by each installed demo app."""
    from django.apps import apps

    for app_config in apps.get_app_configs():
        try:
            module = import_module(f"{app_config.name}.anthology_meta")
        except ModuleNotFoundError:
            continue
        meta = getattr(module, "META", None)
        if isinstance(meta, DemoMeta):
            yield meta
