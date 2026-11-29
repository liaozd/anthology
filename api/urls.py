from django.urls import path

from api import views

urlpatterns = [
    path("projects/", views.ProjectListAPIView.as_view(), name="api-project-list"),
    path(
        "projects/<slug:slug>/",
        views.ProjectDetailAPIView.as_view(),
        name="api-project-detail",
    ),
]
