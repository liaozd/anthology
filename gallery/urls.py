from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("cases/<slug:slug>/", views.case_study, name="case-study"),
]
