from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.templatetags.static import static


def healthz(request):
    """Deployment health probe."""
    return JsonResponse({"status": "ok"})


def favicon_ico(request):
    """Browsers request /favicon.ico by convention; 302 to the hashed asset
    (temporary so a future re-hash never poisons a cached permanent redirect)."""
    return HttpResponseRedirect(static("theme/img/favicon-32.png"))


def robots_txt(request):
    """robots.txt: crawl public pages, keep management & API surfaces out."""
    lines = [
        "User-Agent: *",
        "Disallow: /admin/",
        "Disallow: /accounts/",
        "Disallow: /api/",
        "Disallow: /internal/",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")
