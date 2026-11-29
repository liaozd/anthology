"""Demo app registration protocol.

Each bid demo app declares a `META` object in its `anthology_meta.py`
module. The gallery upserts these declarations into `gallery.Project`
via `manage.py sync_projects`; the admin then owns visibility/granting.
"""
from dataclasses import dataclass, field
from importlib import import_module


@dataclass(frozen=True)
class CaseStudy:
    """Code-declared case-study narrative for a demo. `stack`/`results` are
    newline-separated items; `og_image` is an optional static file path."""

    problem: str = ""
    solution: str = ""
    stack: str = ""
    results: str = ""
    og_image: str = ""


@dataclass(frozen=True)
class DemoMeta:
    slug: str
    title: str
    summary: str = ""
    tags: tuple = field(default_factory=tuple)
    url_prefix: str = ""
    initial_visibility: str = "public"
    case_study: CaseStudy | None = None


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
