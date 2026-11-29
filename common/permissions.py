"""The single enforcement point for project visibility.

Every demo page, demo data API, and showcase page goes through
`project_access_required` (static slug) or `ensure_project_access`
(dynamic slug); the rules (public / authenticated / restricted,
404-on-no-access) live here and nowhere else.
"""
from functools import wraps

from django.http import Http404
from django.shortcuts import redirect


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
    from gallery.models import Project

    try:
        project = Project.objects.get(slug=slug, is_active=True)
    except Project.DoesNotExist:
        raise Http404("No project matches the given slug.")

    if project.visibility == Project.Visibility.PUBLIC:
        return None

    if not request.user.is_authenticated:
        login_url = f"/accounts/login/?next={request.get_full_path()}"
        return redirect(login_url)

    if project.visibility == Project.Visibility.AUTHENTICATED:
        return None

    # restricted
    if project.is_authorized(request.user):
        return None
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
