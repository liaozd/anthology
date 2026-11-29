"""Test-only URL module: adds a crashing demo view to the real URLconf
for the demo-isolation test (task 4.2). Never used in production."""
from django.http import HttpResponse
from django.urls import path

from anthology.urls import urlpatterns as base_patterns


def boom(request):
    raise RuntimeError("intentional demo crash for isolation testing")


urlpatterns = base_patterns + [
    path("boom/", boom, name="boom"),
]
