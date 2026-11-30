import json

from django.http import Http404
from django.shortcuts import render

from common.permissions import ensure_project_access

from .models import Project


def home(request):
    """Gallery homepage: cards for the projects this visitor may see."""
    projects = Project.objects.visible_to(request.user)
    return render(request, "gallery/index.html", {"projects": projects})


def case_study(request, slug):
    """Showcase case-study page for one project.

    Visibility is enforced centrally; a project without declared case
    content 404s (the page simply does not exist for it).
    """
    response = ensure_project_access(request, slug)
    if response is not None:
        return response
    project = Project.objects.get(slug=slug, is_active=True)
    if not project.has_case_study:
        raise Http404("No project matches the given slug.")
    og_image = project.case_og_image or "theme/img/og-default.png"
    # schema.org structured data for the case study. Django's json_script
    # hardcodes type="application/json", so embed manually; escaping <, >, &
    # keeps the JSON safe inside a script tag.
    case_jsonld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": project.title,
            "description": project.case_solution,
            "applicationCategory": "DemoApplication",
            "operatingSystem": "Web",
            "url": request.build_absolute_uri(f"/cases/{project.slug}/"),
            "author": {"@type": "Organization", "name": "Anthology"},
        }
    ).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return render(
        request,
        "gallery/case_study.html",
        {
            "project": project,
            "og_image": og_image,
            "case_jsonld": case_jsonld,
        },
    )
