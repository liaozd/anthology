from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.utils import timezone


class ExpiryAuthenticationForm(AuthenticationForm):
    """Login form that rejects accounts past their valid_until.

    Wrong-username and wrong-password stay indistinguishable (the base
    class's generic message); expiry is a separate, explicit message.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("username", "password"):
            self.fields[name].widget.attrs.setdefault("class", "form-control")

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.valid_until is not None and timezone.now() > user.valid_until:
            raise forms.ValidationError(
                "This account has expired. Please ask the administrator to reissue it.",
                code="expired",
            )
