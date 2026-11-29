"""Read-only public API views plus site-wide JSON error handlers for /api/.

Visibility semantics are the site's own: the querysets only ever expose
public + active projects, and a non-public slug 404s without revealing
whether it is missing, inactive, or merely restricted.
"""
from django.http import JsonResponse
from django.views import defaults
from rest_framework import generics

from api.serializers import ProjectPublicSerializer
from gallery.models import Project


def _api_error(status, message, code, error_type):
    return JsonResponse(
        {"error": {"message": message, "code": code, "type": error_type}},
        status=status,
    )


def not_found(request, exception=None):
    """Root handler404: JSON envelope under /api/, Django's default elsewhere."""
    if request.path.startswith("/api/"):
        return _api_error(404, "Not found.", "not_found", "not_found_error")
    return defaults.page_not_found(request, exception)


def server_error(request):
    """Root handler500: JSON envelope under /api/, Django's default elsewhere."""
    if request.path.startswith("/api/"):
        return _api_error(500, "Internal server error.", "server_error", "api_error")
    return defaults.server_error(request)


class ProjectListAPIView(generics.ListAPIView):
    """Public, active projects — the same list the gallery shows anonymously."""

    serializer_class = ProjectPublicSerializer
    queryset = Project.objects.filter(
        is_active=True, visibility=Project.Visibility.PUBLIC
    ).order_by("-created_at")


class ProjectDetailAPIView(generics.RetrieveAPIView):
    serializer_class = ProjectPublicSerializer
    lookup_field = "slug"
    queryset = Project.objects.filter(
        is_active=True, visibility=Project.Visibility.PUBLIC
    )
