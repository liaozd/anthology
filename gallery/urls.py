from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("cases/<slug:slug>/", views.case_study, name="case-study"),
    path("go/<slug:slug>/", views.launch, name="project-launch"),
    path("embed/<slug:slug>/", views.embed, name="project-embed"),
    path("internal/auth/<slug:slug>/", views.auth_check, name="project-auth-check"),
]
