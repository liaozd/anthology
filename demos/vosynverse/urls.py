from django.urls import path

from . import views

app_name = "vosynverse"

urlpatterns = [
    path("", views.media_index, name="index"),
    path("media/<int:media_id>/", views.media_detail, name="media_detail"),
    path("add/", views.media_add, name="media_add"),
    path("peer/<str:code>/", views.peer_page, name="peer_page"),
    # JSON API (see design D7 for the endpoint contract)
    path("api/media/", views.api_media_list, name="api_media_list"),
    path("api/progress/<int:media_id>/", views.api_progress, name="api_progress"),
    path(
        "api/transcript/<int:segment_id>/translate/",
        views.api_transcript_translate,
        name="api_transcript_translate",
    ),
    path("api/peer/start/", views.api_peer_start, name="api_peer_start"),
    path("api/peer/<str:code>/state/", views.api_peer_state, name="api_peer_state"),
    path("api/peer/<str:code>/control/", views.api_peer_control, name="api_peer_control"),
    path("api/peer/<str:code>/end/", views.api_peer_end, name="api_peer_end"),
    path("api/peer/<str:code>/chat/", views.api_peer_chat, name="api_peer_chat"),
    path("api/peer/<str:code>/chat-send/", views.api_peer_chat_send, name="api_peer_chat_send"),
    path("api/peer/<str:code>/reaction/", views.api_peer_reaction, name="api_peer_reaction"),
]
