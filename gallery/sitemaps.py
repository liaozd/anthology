"""Sitemap sections: only publicly discoverable pages, ever.

Non-public / inactive projects are excluded here so the sitemap never
leaks their existence.
"""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Project


def _public_projects():
    return Project.objects.filter(
        is_active=True, visibility=Project.Visibility.PUBLIC
    )


class StaticViewSitemap(Sitemap):
    priority = 1.0
    changefreq = "weekly"

    def items(self):
        return ["home"]

    def location(self, item):
        return reverse(item)


class ProjectSitemap(Sitemap):
    priority = 0.8
    changefreq = "weekly"

    def items(self):
        # External projects leave the site (redirect) or sit behind a sign-in
        # (embed host); only their case pages are listed, via CaseStudySitemap.
        return _public_projects().filter(kind=Project.Kind.DEMO)

    def location(self, obj):
        return obj.url_prefix

    def lastmod(self, obj):
        return obj.updated_at


class CaseStudySitemap(Sitemap):
    priority = 0.9
    changefreq = "weekly"

    def items(self):
        return [p for p in _public_projects() if p.has_case_study]

    def location(self, obj):
        return reverse("case-study", args=[obj.slug])

    def lastmod(self, obj):
        return obj.updated_at
