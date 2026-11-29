from django.contrib import admin, messages
from django.db.models import Avg, Count, Sum
from django.template.response import TemplateResponse
from django.urls import path

from .models import ApiToken, ProjectLLMConfig, UsageRecord, generate_token


@admin.register(ApiToken)
class ApiTokenAdmin(admin.ModelAdmin):
    list_display = (
        "name", "project", "suffix", "rpm_limit", "is_active", "valid_until", "created_at",
    )
    list_filter = ("project", "is_active")
    readonly_fields = ("suffix", "created_at")
    autocomplete_fields = ("project",)

    fieldsets = (
        (None, {"fields": ("project", "name")}),
        ("Limits", {"fields": ("rpm_limit", "valid_until", "is_active")}),
        ("Read-only", {"fields": ("suffix", "created_at")}),
    )

    def get_exclude(self, request, obj=None):
        # The hash is generated at creation; it is never edited or displayed.
        return ["token_hash"]

    def save_model(self, request, obj, form, change):
        if not change:
            plaintext, digest, suffix = generate_token()
            obj.token_hash = digest
            obj.suffix = suffix
            super().save_model(request, obj, form, change)
            obj._plaintext = plaintext
        else:
            super().save_model(request, obj, form, change)

    def response_add(self, request, obj, post_url_continue=None):
        self.message_user(
            request,
            "Token created. The plaintext is shown only once — copy it now: "
            f"{obj._plaintext}",
            messages.WARNING,
        )
        return super().response_add(request, obj, post_url_continue)


@admin.register(ProjectLLMConfig)
class ProjectLLMConfigAdmin(admin.ModelAdmin):
    list_display = ("project", "provider", "model", "is_enabled")
    list_filter = ("provider", "is_enabled")
    autocomplete_fields = ("project",)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "provider":
            from django import forms

            from .views import known_provider_names

            kwargs["choices"] = [(name, name) for name in known_provider_names()]
            return forms.ChoiceField(**kwargs)
        return super().formfield_for_dbfield(db_field, request, **kwargs)


@admin.register(UsageRecord)
class UsageRecordAdmin(admin.ModelAdmin):
    list_display = (
        "created_at", "project", "token", "model", "stream", "status",
        "prompt_tokens", "completion_tokens", "duration_ms", "status_code",
    )
    list_filter = ("status", "project", "stream")
    date_hierarchy = "created_at"
    readonly_fields = [f.name for f in UsageRecord._meta.get_fields()]

    def has_add_permission(self, request):
        return False

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "by-project/",
                self.admin_site.admin_view(self.by_project_view),
                name="llm_gateway_usagerecord_by_project",
            ),
        ]
        return custom + urls

    def by_project_view(self, request):
        rows = (
            UsageRecord.objects.values("project__slug")
            .annotate(
                calls=Count("id"),
                total_prompt=Sum("prompt_tokens"),
                total_completion=Sum("completion_tokens"),
                avg_duration_ms=Avg("duration_ms"),
            )
            .order_by("-calls")
        )
        context = dict(
            self.admin_site.each_context(request),
            title="Usage by project",
            rows=rows,
        )
        return TemplateResponse(
            request, "admin/llm_gateway/usage_by_project.html", context
        )
