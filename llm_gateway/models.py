import hashlib
import secrets

from django.db import models

from gallery.models import Project

TOKEN_PREFIX = "sk-anth-"


def generate_token():
    """Return (plaintext, sha256_hex, display_suffix) for a new API token."""
    plaintext = TOKEN_PREFIX + secrets.token_urlsafe(24)
    digest = hashlib.sha256(plaintext.encode()).hexdigest()
    return plaintext, digest, plaintext[-4:]


class ApiToken(models.Model):
    """Per-project gateway token. Only the SHA-256 hash is stored; the
    plaintext is shown exactly once at creation time in the admin."""

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="api_tokens"
    )
    name = models.CharField("name", max_length=100, blank=True)
    token_hash = models.CharField(max_length=64, unique=True, editable=False)
    suffix = models.CharField(
        max_length=8, editable=False, help_text="Last 4 characters, for display only"
    )
    rpm_limit = models.PositiveIntegerField("requests per minute", default=60)
    is_active = models.BooleanField("enabled", default=True)
    valid_until = models.DateTimeField("valid until", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.project.slug}:{self.name or self.suffix}"

    @classmethod
    def issue(cls, project, name="", rpm_limit=60, valid_until=None):
        """Create a token; returns (token_instance, plaintext)."""
        plaintext, digest, suffix = generate_token()
        token = cls.objects.create(
            project=project,
            name=name,
            token_hash=digest,
            suffix=suffix,
            rpm_limit=rpm_limit,
            valid_until=valid_until,
        )
        return token, plaintext


class ProjectLLMConfig(models.Model):
    """Per-project upstream binding: which provider and default model to use."""

    project = models.OneToOneField(
        Project, on_delete=models.CASCADE, related_name="llm_config"
    )
    provider = models.CharField("upstream provider", max_length=40)
    model = models.CharField("default model", max_length=120, blank=True)
    is_enabled = models.BooleanField("enabled", default=True)

    def __str__(self):
        return f"{self.project.slug} -> {self.provider}"


class RateLimitCounter(models.Model):
    """One row per (token, minute window); incremented atomically per request."""

    token = models.ForeignKey(
        ApiToken, on_delete=models.CASCADE, related_name="rate_counters"
    )
    window_start = models.DateTimeField()
    count = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["token", "window_start"], name="uniq_token_window"
            )
        ]


class UsageRecord(models.Model):
    """One row per gateway call (success or failure) for admin inspection."""

    class Status(models.TextChoices):
        OK = "ok", "Success"
        UPSTREAM_ERROR = "upstream_error", "Upstream error"
        RATE_LIMITED = "rate_limited", "Rate limited"
        CLIENT_ERROR = "client_error", "Client error"

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="usage_records"
    )
    token = models.ForeignKey(
        ApiToken,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_records",
    )
    model = models.CharField(max_length=120, blank=True)
    stream = models.BooleanField(default=False)
    prompt_tokens = models.PositiveIntegerField(null=True, blank=True)
    completion_tokens = models.PositiveIntegerField(null=True, blank=True)
    duration_ms = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OK)
    status_code = models.PositiveIntegerField(
        null=True, blank=True, help_text="HTTP status recorded on failures"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.project.slug} {self.status} {self.created_at:%m-%d %H:%M}"
