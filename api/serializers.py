"""Serializers for the read-only public API.

Only public-safe fields are exposed; visibility filtering happens in the
view querysets (same semantics as the site), never here.
"""
from rest_framework import serializers

from gallery.models import Project


class ProjectPublicSerializer(serializers.ModelSerializer):
    entry_url = serializers.CharField(source="url_prefix", read_only=True)
    case_url = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = ["slug", "title", "summary", "tags", "entry_url", "case_url"]

    def get_case_url(self, obj):
        return f"/cases/{obj.slug}/" if obj.has_case_study else None
