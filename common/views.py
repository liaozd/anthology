from django.http import HttpResponse, JsonResponse


def healthz(request):
    """Deployment health probe."""
    return JsonResponse({"status": "ok"})


def robots_txt(request):
    """robots.txt: crawl public pages, keep management & API surfaces out."""
    lines = [
        "User-Agent: *",
        "Disallow: /admin/",
        "Disallow: /accounts/",
        "Disallow: /api/",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")
