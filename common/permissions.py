"""The single enforcement point for project visibility.

Every demo page, demo data API, and showcase page goes through
`project_access_required` (static slug) or `ensure_project_access`
(dynamic slug); the rules (public / authenticated / restricted,
404-on-no-access) live here and nowhere else.
"""
from functools import wraps

from django.http import Http404
from django.shortcuts import redirect


ALLOW, LOGIN, DENY = "allow", "login", "deny"


def resolve_project_access(request, slug):
    """Decide access for one slug without turning it into a response.

    Returns ``(project, decision)``: ``project`` is None for a missing or
    inactive project; the decision is ALLOW, LOGIN (anonymous visitor who
    could pass after signing in) or DENY.
    """
    from gallery.models import Project

    project = Project.objects.filter(slug=slug, is_active=True).first()
    if project is None:
        return None, DENY

    if project.visibility == Project.Visibility.PUBLIC:
        return project, ALLOW

    if not request.user.is_authenticated:
        return project, LOGIN

    if project.visibility == Project.Visibility.AUTHENTICATED:
        return project, ALLOW

    # restricted
    if project.is_authorized(request.user):
        return project, ALLOW
    return project, DENY


def ensure_project_access(request, slug):
    """Enforce gallery.Project visibility for one slug.

    Returns a response to honor (login redirect) or ``None`` when access is
    allowed; raises Http404 when the project is missing/inactive or the user
    lacks access — the project's existence is not revealed.

    - public: anyone.
    - authenticated: any logged-in user (anonymous -> login redirect with
      next so they land back on the original URL).
    - restricted: logged-in users granted via admin (users/groups);
      everyone else gets 404.
    """
    project, decision = resolve_project_access(request, slug)
    if decision == ALLOW:
        return None
    if decision == LOGIN:
        return redirect(f"/accounts/login/?next={request.get_full_path()}")
    raise Http404("No project matches the given slug.")


def project_access_required(slug):
    """View decorator enforcing gallery.Project visibility for one project."""

    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            response = ensure_project_access(request, slug)
            if response is not None:
                return response
            return view(request, *args, **kwargs)

        return wrapped

    return decorator
