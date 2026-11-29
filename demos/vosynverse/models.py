from django.db import models


class MediaItem(models.Model):
    """A library entry: video / audio / text / image, referenced by URL."""

    class Type(models.TextChoices):
        VIDEO = "video", "Video"
        AUDIO = "audio", "Audio"
        TEXT = "text", "Text"
        IMAGE = "image", "Image"

    title = models.CharField(max_length=150)
    summary = models.TextField(blank=True)
    type = models.CharField(max_length=10, choices=Type.choices)
    source_url = models.URLField(
        blank=True, help_text="Media URL for video / audio / image items"
    )
    text_body = models.TextField(blank=True, help_text="Body text for text items")
    tags = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} [{self.type}]"

    @property
    def type_badge_class(self):
        return f"vv-type-{self.type}"

    @property
    def type_icon(self):
        return {
            "video": "🎬",
            "audio": "🎵",
            "text": "📄",
            "image": "🖼️",
        }.get(self.type, "")


class TranscriptSegment(models.Model):
    """One timed transcript segment (start/end in seconds)."""

    media = models.ForeignKey(
        MediaItem, on_delete=models.CASCADE, related_name="transcript_segments"
    )
    order = models.PositiveIntegerField(default=0)
    start = models.FloatField(help_text="Start time in seconds")
    end = models.FloatField(help_text="End time in seconds")
    text = models.TextField()

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return f"#{self.order} {self.start:.0f}s-{self.end:.0f}s"


class TranslationCache(models.Model):
    """Cached gateway translation per (segment, language)."""

    segment = models.ForeignKey(
        TranscriptSegment, on_delete=models.CASCADE, related_name="translations"
    )
    lang = models.CharField(max_length=12)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["segment", "lang"], name="uniq_segment_lang")
        ]


class PeerSession(models.Model):
    """A Peer Play watch party. Host-authoritative playback state lives here."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        ENDED = "ended", "Ended"

    media = models.ForeignKey(
        MediaItem, on_delete=models.CASCADE, related_name="peer_sessions"
    )
    code = models.CharField(max_length=8, unique=True)
    host_name = models.CharField(max_length=40)
    host_key = models.CharField(max_length=32, editable=False)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.ACTIVE
    )
    playing = models.BooleanField(default=False)
    position = models.FloatField(default=0.0)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.code} ({self.status})"


class ChatMessage(models.Model):
    session = models.ForeignKey(
        PeerSession, on_delete=models.CASCADE, related_name="messages"
    )
    display_name = models.CharField(max_length=40)
    text = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class Reaction(models.Model):
    session = models.ForeignKey(
        PeerSession, on_delete=models.CASCADE, related_name="reactions"
    )
    display_name = models.CharField(max_length=40)
    emoji = models.CharField(max_length=8)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class PlaybackProgress(models.Model):
    """Per-visitor playback position (anonymous session key)."""

    media = models.ForeignKey(
        MediaItem, on_delete=models.CASCADE, related_name="progress_records"
    )
    visitor_key = models.CharField(max_length=64)
    position = models.FloatField(default=0.0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["media", "visitor_key"], name="uniq_media_visitor"
            )
        ]
