from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Platform user: created and issued by admins, never self-registered.

    Optional expiry: once valid_until has passed the account can no longer
    log in and its existing sessions are treated as anonymous
    (see common.middleware.ValidUntilMiddleware).
    """

    valid_until = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="valid until",
        help_text="Leave empty for no expiry; expired accounts cannot log in "
        "and their sessions fall back to anonymous.",
    )
