"""Root URL configuration for anthology."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from django.views.i18n import set_language
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from common.forms import ExpiryAuthenticationForm
from common.views import favicon_ico, healthz, robots_txt
from gallery.sitemaps import CaseStudySitemap, ProjectSitemap, StaticViewSitemap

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
    path("i18n/setlang/", set_language, name="set_language"),
    path("robots.txt", robots_txt),
    path("favicon.ico", favicon_ico),
    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": {"home": StaticViewSitemap, "projects": ProjectSitemap, "cases": CaseStudySitemap}},
        name="django.contrib.sitemaps.views.sitemap",
    ),
    path("api/v1/", include("api.urls")),
    path("api/schema.yaml", SpectacularAPIView.as_view(), name="api-schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="api-schema"),
        name="api-docs",
    ),
    path("api/llm/v1/", include("llm_gateway.urls")),
    path("demos/hello-llm/", include("demos.hello_llm.urls")),
    path("demos/vosynverse/", include("demos.vosynverse.urls")),
    path("", include("gallery.urls")),
]

# JSON error envelopes under /api/, Django defaults everywhere else.
handler404 = "api.views.not_found"
handler500 = "api.views.server_error"
