"""The single enforcement point for project visibility.

Every demo page and demo data API goes through `project_access_required`;
the rules (public / authenticated / restricted, 404-on-no-access) live
here and nowhere else.
"""
from functools import wraps

from django.http import Http404
from django.shortcuts import redirect


def project_access_required(slug):
    """View decorator enforcing gallery.Project visibility for one project.

    - public: anyone.
    - authenticated: any logged-in user (anonymous -> login redirect with
      next so they land back on the original URL).
    - restricted: logged-in users granted via admin (users/groups);
      everyone else gets 404 — the project's existence is not revealed.
    """

    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            from gallery.models import Project

            try:
                project = Project.objects.get(slug=slug, is_active=True)
            except Project.DoesNotExist:
                raise Http404("No project matches the given slug.")

            if project.visibility == Project.Visibility.PUBLIC:
                return view(request, *args, **kwargs)

            if not request.user.is_authenticated:
                login_url = f"/accounts/login/?next={request.get_full_path()}"
                return redirect(login_url)

            if project.visibility == Project.Visibility.AUTHENTICATED:
                return view(request, *args, **kwargs)

            # restricted
            if project.is_authorized(request.user):
                return view(request, *args, **kwargs)
            raise Http404("No project matches the given slug.")

        return wrapped

    return decorator
