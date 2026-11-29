"""DB counting-window rate limiter: one row per (token, minute window).

The increment is atomic (upsert + F-expression); no Redis, no background
jobs. Stale windows for a token are pruned when a new window opens.
"""
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from .models import RateLimitCounter


def consume_rate_limit(token):
    """Count one request against the token's current minute window.

    Returns True when the request is within the token's rpm_limit.
    """
    window = timezone.now().replace(second=0, microsecond=0)
    with transaction.atomic():
        counter = (
            RateLimitCounter.objects.select_for_update()
            .filter(token=token, window_start=window)
            .first()
        )
        if counter is None:
            # New window: prune stale ones, then create the fresh counter.
            RateLimitCounter.objects.filter(
                token=token, window_start__lt=window
            ).delete()
            try:
                counter = RateLimitCounter.objects.create(
                    token=token, window_start=window, count=1
                )
                return counter.count <= token.rpm_limit
            except IntegrityError:
                counter = (
                    RateLimitCounter.objects.select_for_update()
                    .filter(token=token, window_start=window)
                    .first()
                )
        counter.count = F("count") + 1
        counter.save(update_fields=["count"])
        counter.refresh_from_db(fields=["count"])
        return counter.count <= token.rpm_limit
