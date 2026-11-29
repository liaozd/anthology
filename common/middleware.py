from django.contrib.auth import logout
from django.utils import timezone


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
            and timezone.now() > user.valid_until
        ):
            logout(request)
        return self.get_response(request)
