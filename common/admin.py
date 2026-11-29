from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class IssuedUserAdmin(UserAdmin):
    """User admin with the expiry field surfaced for account issuance."""

    fieldsets = UserAdmin.fieldsets + (
        ("Account issuance", {"fields": ("valid_until",)}),
    )
    list_display = UserAdmin.list_display + ("valid_until",)
    list_filter = UserAdmin.list_filter + ("valid_until",)
