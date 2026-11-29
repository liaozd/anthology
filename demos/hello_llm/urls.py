from django.urls import path

from . import views

app_name = "hello_llm"

urlpatterns = [
    path("", views.index, name="index"),
    path("chat/", views.chat, name="chat"),
]
