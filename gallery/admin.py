from django.contrib import admin

from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("slug", "title", "visibility", "is_active", "updated_at")
    list_filter = ("visibility", "is_active")
    search_fields = ("slug", "title", "summary")
    filter_horizontal = ("restricted_users", "restricted_groups")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (
            "Basics (maintained by sync_projects)",
            {"fields": ("slug", "title", "summary", "tags", "url_prefix")},
        ),
        (
            "Access control",
            {"fields": ("visibility", "restricted_users", "restricted_groups", "is_active")},
        ),
        ("Timestamps", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )
