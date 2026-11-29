"""DB counting-window rate limiter (task 7.1)."""
from django.utils import timezone
from django.test import TestCase

from gallery.models import Project

from .models import ApiToken
from .ratelimit import consume_rate_limit


class RateLimitTests(TestCase):
    def setUp(self):
        self.project = Project.objects.create(slug="r", title="R", url_prefix="/demos/r/")
        self.token, _ = ApiToken.issue(self.project, name="t", rpm_limit=2)

    def test_within_limit_allows(self):
        self.assertTrue(consume_rate_limit(self.token))
        self.assertTrue(consume_rate_limit(self.token))

    def test_beyond_limit_denies(self):
        consume_rate_limit(self.token)
        consume_rate_limit(self.token)
        self.assertFalse(consume_rate_limit(self.token))

    def test_denials_do_not_open_new_windows(self):
        for _ in range(5):
            consume_rate_limit(self.token)
        self.assertEqual(self.token.rate_counters.count(), 1)
        self.assertEqual(self.token.rate_counters.first().count, 5)

    def test_windows_are_independent_per_token(self):
        other, _ = ApiToken.issue(self.project, name="other", rpm_limit=1)
        consume_rate_limit(self.token)
        consume_rate_limit(self.token)
        self.assertTrue(consume_rate_limit(other))  # token B is untouched by A's usage

    def test_window_resets_after_the_minute_rolls(self):
        consume_rate_limit(self.token)
        consume_rate_limit(self.token)
        # simulate a new window
        now = timezone.now().replace(second=0, microsecond=0)
        from .models import RateLimitCounter
        RateLimitCounter.objects.update(window_start=now - timezone.timedelta(minutes=1))
        self.assertTrue(consume_rate_limit(self.token))
