"""Declarations for projects that live outside this repo.

Drop one module per project into this package, each defining
`META = ProjectMeta(...)`. `manage.py sync_projects` discovers them
automatically; visibility and grants stay admin-owned like any demo.
"""
import pkgutil
from importlib import import_module

from common.registry import ExternalProjectMeta

ProjectMeta = ExternalProjectMeta


def iter_external_metas():
    """Yield the ExternalProjectMeta declared by each module in this package."""
    for module_info in pkgutil.iter_modules(__path__):
        meta = getattr(import_module(f"{__name__}.{module_info.name}"), "META", None)
        if isinstance(meta, ExternalProjectMeta):
            yield meta
