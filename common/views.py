from django.http import JsonResponse


def healthz(request):
    """Deployment health probe."""
    return JsonResponse({"status": "ok"})
