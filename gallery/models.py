from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import get_language


class ProjectQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Projects the given user (or anonymous visitor) may see."""
        qs = self.filter(is_active=True)
        if user is None or not user.is_authenticated:
            return qs.filter(visibility=self.model.Visibility.PUBLIC)
        authorized = self.filter(visibility=self.model.Visibility.RESTRICTED).filter(
            Q(restricted_users=user) | Q(restricted_groups__in=user.groups.all())
        )
        return qs.filter(
            Q(visibility=self.model.Visibility.PUBLIC)
            | Q(visibility=self.model.Visibility.AUTHENTICATED)
            | Q(id__in=authorized)
        ).distinct()


class Project(models.Model):
    """A bid demo project registered in the gallery.

    Code declares what it *is* (title/summary/tags via anthology_meta.py and
    sync_projects); the admin decides *who can see it* (visibility,
    restricted users/groups, is_active).
    """

    class Kind(models.TextChoices):
        DEMO = "demo", "Demo (in this repo)"
        EXTERNAL = "external", "External (own repository/deployment)"

    class Visibility(models.TextChoices):
        PUBLIC = "public", "Public (anonymous)"
        AUTHENTICATED = "authenticated", "Authenticated (logged in)"
        RESTRICTED = "restricted", "Restricted (granted users)"

    slug = models.SlugField(unique=True, max_length=80)
    title = models.CharField(max_length=120)
    summary = models.TextField(blank=True)
    tags = models.JSONField(default=list, blank=True)
    url_prefix = models.CharField(max_length=200, blank=True, default="")
    # kind / external_url / repo_url / embed / case_screenshots are owned by
    # the declarations (anthology_meta.py, gallery/external/) via sync_projects.
    kind = models.CharField(
        max_length=20, choices=Kind.choices, default=Kind.DEMO, editable=False
    )
    # Where an external application is served: http(s) URL or site-relative path.
    external_url = models.CharField(max_length=500, blank=True, default="", editable=False)
    repo_url = models.URLField(max_length=300, blank=True, default="", editable=False)
    # True when the embed host page (iframe) is used instead of a redirect.
    embed = models.BooleanField(default=False, editable=False)
    visibility = models.CharField(
        max_length=20, choices=Visibility.choices, default=Visibility.PUBLIC
    )
    restricted_users = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="restricted_projects"
    )
    restricted_groups = models.ManyToManyField(
        "auth.Group", blank=True, related_name="restricted_projects"
    )
    is_active = models.BooleanField(default=True)
    # Case-study content is code-declared (anthology_meta.py -> sync_projects);
    # editable=False keeps the admin out of the write path, mirroring how
    # title/summary/tags stay code-owned.
    case_problem = models.TextField(blank=True, default="", editable=False)
    case_solution = models.TextField(blank=True, default="", editable=False)
    case_stack = models.TextField(blank=True, default="", editable=False)
    case_results = models.TextField(blank=True, default="", editable=False)
    case_og_image = models.CharField(max_length=200, blank=True, default="", editable=False)
    # [(static_path, caption), ...] shown on the case page.
    case_screenshots = models.JSONField(default=list, blank=True, editable=False)
    title_zh = models.CharField(max_length=120, blank=True, default="", editable=False)
    summary_zh = models.TextField(blank=True, default="", editable=False)
    tags_zh = models.JSONField(default=list, blank=True, editable=False)
    # Extra card links [(label, address), ...] declared in code via sync_projects.
    links = models.JSONField(default=list, blank=True, editable=False)
    links_zh = models.JSONField(default=list, blank=True, editable=False)
    case_problem_zh = models.TextField(blank=True, default="", editable=False)
    case_solution_zh = models.TextField(blank=True, default="", editable=False)
    case_stack_zh = models.TextField(blank=True, default="", editable=False)
    case_results_zh = models.TextField(blank=True, default="", editable=False)
    case_screenshots_zh = models.JSONField(default=list, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProjectQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.slug})"

    @property
    def is_external(self):
        return self.kind == self.Kind.EXTERNAL

    @property
    def is_embedded(self):
        """External applications served over plain http cannot be iframed on an
        https page, so they always launch by redirect."""
        return self.is_external and self.embed and not self.external_url.startswith(
            "http://"
        )

    @property
    def entry_url(self):
        """Where the primary call-to-action points (always a platform path)."""
        if not self.is_external:
            return self.url_prefix
        return f"/embed/{self.slug}/" if self.is_embedded else f"/go/{self.slug}/"

    @property
    def launch_new_tab(self):
        """Link-out launches leave the platform, so they open in a new tab."""
        return self.is_external and not self.is_embedded

    @property
    def has_case_study(self):
        """Whether a case-study page exists for this project (declared in code)."""
        return bool(self.case_problem and self.case_solution)

    @property
    def active_language(self):
        return get_language() or settings.LANGUAGE_CODE

    @property
    def is_zh(self):
        return self.active_language.startswith("zh")

    def _localized(self, zh_value, en_value):
        return zh_value if self.is_zh and zh_value else en_value

    @property
    def localized_title(self):
        return self._localized(self.title_zh, self.title)

    @property
    def localized_summary(self):
        return self._localized(self.summary_zh, self.summary)

    @property
    def localized_tags(self):
        return self._localized(self.tags_zh, self.tags)

    @property
    def localized_links(self):
        return self._localized(self.links_zh, self.links)

    @property
    def link_targets(self):
        """The declared links with a per-link new-tab flag for http(s) targets."""
        return [
            {"label": label, "url": url, "new_tab": url.startswith("http")}
            for label, url in self._localized(self.links_zh, self.links)
        ]

    @property
    def localized_case_problem(self):
        return self._localized(self.case_problem_zh, self.case_problem)

    @property
    def localized_case_solution(self):
        return self._localized(self.case_solution_zh, self.case_solution)

    @property
    def localized_case_stack(self):
        return self._localized(self.case_stack_zh, self.case_stack)

    @property
    def localized_case_results(self):
        return self._localized(self.case_results_zh, self.case_results)

    @property
    def localized_case_screenshots(self):
        return self._localized(self.case_screenshots_zh, self.case_screenshots)

    def is_authorized(self, user):
        """Whether the user may access this project (restricted tier)."""
        if not user.is_authenticated:
            return False
        return user in self.restricted_users.all() or self.restricted_groups.filter(
            pk__in=user.groups.all()
        ).exists()
