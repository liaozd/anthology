from django.shortcuts import render

from .models import Project


def home(request):
    """Gallery homepage: cards for the projects this visitor may see."""
    projects = Project.objects.visible_to(request.user)
    return render(request, "gallery/index.html", {"projects": projects})
