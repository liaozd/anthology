from django.contrib import admin

from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("slug", "title", "kind", "visibility", "is_active", "updated_at")
    list_filter = ("kind", "visibility", "is_active")
    search_fields = ("slug", "title", "summary")
    filter_horizontal = ("restricted_users", "restricted_groups")
    readonly_fields = (
        "kind",
        "external_url",
        "repo_url",
        "embed",
        "access_scope_note",
        "created_at",
        "updated_at",
    )

    @admin.display(description="What the platform protects")
    def access_scope_note(self, obj):
        return (
            "Launch redirects and cross-origin embeds only protect the platform's "
            "entry point. The application itself is protected by mounting it "
            "under a site path behind the auth endpoint (docs/deployment.md)."
        )

    fieldsets = (
        (
            "Basics (maintained by sync_projects)",
            {
                "fields": (
                    "slug",
                    "title",
                    "kind",
                    "summary",
                    "tags",
                    "url_prefix",
                    "external_url",
                    "repo_url",
                    "embed",
                    "access_scope_note",
                )
            },
        ),
        (
            "Access control",
            {"fields": ("visibility", "restricted_users", "restricted_groups", "is_active")},
        ),
        ("Timestamps", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )
