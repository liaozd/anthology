"""Serializers for the read-only public API.

Only public-safe fields are exposed; visibility filtering happens in the
view querysets (same semantics as the site), never here.
"""
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from gallery.models import Project


class ProjectPublicSerializer(serializers.ModelSerializer):
    entry_url = serializers.CharField(read_only=True)
    repo_url = serializers.SerializerMethodField()
    case_url = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = ["slug", "title", "summary", "tags", "kind", "repo_url", "entry_url", "case_url"]

    @extend_schema_field(serializers.CharField(allow_null=True))
    @extend_schema_field(serializers.URLField(allow_null=True))
    def get_repo_url(self, obj):
        return obj.repo_url or None

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_case_url(self, obj):
        return f"/cases/{obj.slug}/" if obj.has_case_study else None
