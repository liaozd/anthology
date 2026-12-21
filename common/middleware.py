from django.conf import settings
from django.contrib.auth import logout
from django.middleware.locale import LocaleMiddleware
from django.utils import translation
from django.utils.cache import patch_vary_headers
from django.utils.timezone import now


class ValidUntilMiddleware:
    """Accounts whose valid_until has passed are treated as anonymous.

    Runs after AuthenticationMiddleware: an expired account's existing
    session is ended on the next request, so the user falls back to the
    anonymous view of the platform (public projects only).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if (
            user is not None
            and user.is_authenticated
            and user.valid_until is not None
            and now() > user.valid_until
        ):
            logout(request)
        return self.get_response(request)


class AnthologyLocaleMiddleware(LocaleMiddleware):
    """LocaleMiddleware plus an operations rule: /admin/ stays English."""

    def process_request(self, request):
        if request.path.startswith("/admin/"):
            translation.activate(settings.LANGUAGE_CODE)
            request.LANGUAGE_CODE = translation.get_language()
            return
        return super().process_request(request)


class LanguageVaryMiddleware:
    """Mark language-sensitive HTML responses so caches cannot mix variants."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if "text/html" in response.get("Content-Type", ""):
            patch_vary_headers(response, ["Accept-Language", "Cookie"])
        return response
