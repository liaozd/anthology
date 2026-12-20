import json

from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from common.permissions import (
    ALLOW,
    ensure_project_access,
    resolve_project_access,
)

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
    screenshots = project.case_screenshots
    og_image = project.case_og_image or (
        screenshots[0][0] if screenshots else "theme/img/og-default.png"
    )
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


@require_http_methods(["GET", "HEAD"])
def launch(request, slug):
    """Send the visitor to where a project is served (its demo path for a demo,
    the declared address for an external project)."""
    response = ensure_project_access(request, slug)
    if response is not None:
        return response
    project = Project.objects.get(slug=slug, is_active=True)
    # The application's own address — entry_url would point back here.
    target = project.external_url if project.is_external else project.url_prefix
    if not target:
        raise Http404("No project matches the given slug.")
    return redirect(target)


@require_http_methods(["GET", "HEAD"])
def embed(request, slug):
    """Host page that shows an external application in a same-origin iframe."""
    response = ensure_project_access(request, slug)
    if response is not None:
        return response
    project = Project.objects.get(slug=slug, is_active=True)
    if not project.is_embedded:
        raise Http404("No project matches the given slug.")
    return render(request, "gallery/embed.html", {"project": project})


@never_cache
@require_http_methods(["GET", "HEAD"])
def auth_check(request, slug):
    """Answer for the entry nginx's `auth_request`: is this visitor allowed to
    reach the application mounted at the project's site-relative address?

    204 = allowed, 401 = sign in first, 403 = signed in but not allowed (or no
    such project). nginx turns 401 into the login redirect and 403 into the
    site's 404 page, so the app behind it never leaks its own login screen.
    """
    _, decision = resolve_project_access(request, slug)
    if decision == ALLOW:
        return HttpResponse(status=204)
    # Anonymous visitors always get 401, whether the project is hidden or
    # missing: nginx turns it into the login redirect and reveals nothing.
    if not request.user.is_authenticated:
        return HttpResponse(status=401)
    return HttpResponse(status=403)
