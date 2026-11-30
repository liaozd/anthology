def canonical_origin(request):
    """Expose the canonical origin for <link rel="canonical">.

    Env-configured origin wins (used once the public domain fronts the app);
    otherwise the current request host is the fallback.
    """
    from django.conf import settings

    origin = getattr(settings, "CANONICAL_ORIGIN", "")
    if not origin:
        origin = f"{request.scheme}://{request.get_host()}"
    return {"canonical_origin": origin}
