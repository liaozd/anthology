"""Root URL configuration for anthology."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from common.forms import ExpiryAuthenticationForm
from common.views import healthz

urlpatterns = [
    path("admin/", admin.site.urls),
    # Auth: login/logout only — the platform has no registration.
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(authentication_form=ExpiryAuthenticationForm),
        name="login",
    ),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("healthz/", healthz),
    path("api/llm/v1/", include("llm_gateway.urls")),
    path("demos/hello-llm/", include("demos.hello_llm.urls")),
    path("demos/vosynverse/", include("demos.vosynverse.urls")),
    path("", include("gallery.urls")),
]
