import json
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from common.permissions import project_access_required
from llm_gateway import client as llm_client

from .forms import AddMediaForm
from .models import (
    ChatMessage,
    MediaItem,
    PeerSession,
    PlaybackProgress,
    Reaction,
    TranscriptSegment,
    TranslationCache,
)

DEMO_SLUG = "vosynverse"
API_BASE = "/demos/vosynverse"

TRANSLATION_LANGS = {"zh": "Chinese", "en": "English", "es": "Spanish"}
REACTION_WINDOW_SECONDS = 8
PEER_SYNC_WINDOW_SECONDS = 8


# --- pages ------------------------------------------------------------------

@project_access_required(DEMO_SLUG)
def media_index(request):
    """Library home: card grid + text search."""
    query = (request.GET.get("q") or "").strip()
    items = MediaItem.objects.all()
    if query:
        items = items.filter(Q(title__icontains=query) | Q(summary__icontains=query))
    return render(request, "vosynverse/index.html", {"items": items, "query": query})


@project_access_required(DEMO_SLUG)
def media_detail(request, media_id):
    """Typed playback / reading view."""
    media = get_object_or_404(MediaItem, pk=media_id)
    segments = list(media.transcript_segments.all())
    return render(request, "vosynverse/detail.html", {"media": media, "segments": segments})


@login_required
@project_access_required(DEMO_SLUG)
def media_add(request):
    """URL-based content creation (no media storage) with optional transcript."""
    if request.method == "POST":
        form = AddMediaForm(request.POST)
        if form.is_valid():
            item = form.save()
            for segment in getattr(form, "parsed_transcript", []):
                TranscriptSegment.objects.create(media=item, **segment)
            return redirect("vosynverse:media_detail", media_id=item.id)
    else:
        form = AddMediaForm(initial={"type": MediaItem.Type.VIDEO})
    return render(request, "vosynverse/add.html", {"form": form})


@project_access_required(DEMO_SLUG)
def peer_page(request, code):
    """Peer Play session page (friendly notice once ended)."""
    session = get_object_or_404(PeerSession, code=code)
    return render(request, "vosynverse/peer.html", {"session": session, "media": session.media})


# --- library API ------------------------------------------------------------

@require_GET
def api_media_list(request):
    """GET api/media/?q= — library list with optional text search."""
    queryset = MediaItem.objects.all()
    query = (request.GET.get("q") or "").strip()
    if query:
        queryset = queryset.filter(Q(title__icontains=query) | Q(summary__icontains=query))
    items = [
        {
            "id": item.id,
            "title": item.title,
            "summary": item.summary,
            "type": item.type,
            "tags": item.tags,
            "url": f"{API_BASE}/media/{item.id}/",
        }
        for item in queryset
    ]
    return JsonResponse({"query": query, "count": len(items), "items": items})


def _visitor_key(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


@project_access_required(DEMO_SLUG)
def api_progress(request, media_id):
    """GET/POST api/progress/<media_id>/ — per-visitor playback position."""
    media = get_object_or_404(MediaItem, pk=media_id)
    visitor = _visitor_key(request)
    if request.method == "POST":
        try:
            data = json.loads(request.body or b"{}")
            position = max(0.0, float(data.get("position", 0.0)))
        except (json.JSONDecodeError, TypeError, ValueError):
            return JsonResponse({"error": "Invalid playback progress."}, status=400)
        PlaybackProgress.objects.update_or_create(
            media=media, visitor_key=visitor, defaults={"position": position}
        )
        return JsonResponse({"ok": True, "position": position})
    progress = PlaybackProgress.objects.filter(media=media, visitor_key=visitor).first()
    return JsonResponse({"position": progress.position if progress else None})


# --- translation API (via unified gateway, cached) ---------------------------

def _extract_sse_text(raw: bytes) -> str:
    """Accumulate chat-completion deltas from gateway SSE bytes."""
    parts = []
    for line in raw.decode(errors="replace").splitlines():
        line = line.strip()
        if not line.startswith("data: "):
            continue
        payload = line[len("data: "):].strip()
        if payload == "[DONE]":
            break
        try:
            event = json.loads(payload)
            delta = event.get("choices", [{}])[0].get("delta", {})
            if delta.get("content"):
                parts.append(delta["content"])
        except (json.JSONDecodeError, IndexError, AttributeError):
            continue
    return "".join(parts)


@require_POST
@project_access_required(DEMO_SLUG)
def api_transcript_translate(request, segment_id):
    """POST api/transcript/<segment_id>/translate/ {lang} -> cached translation."""
    segment = get_object_or_404(TranscriptSegment, pk=segment_id)
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Request body is not valid JSON."}, status=400)
    lang = data.get("lang") or ""
    if lang not in TRANSLATION_LANGS:
        return JsonResponse({"error": "Unsupported target language."}, status=400)

    cached = TranslationCache.objects.filter(segment=segment, lang=lang).first()
    if cached:
        return JsonResponse(
            {"segment_id": segment.id, "lang": lang, "text": cached.text, "cached": True}
        )

    token = getattr(settings, "VOSYNVERSE_GATEWAY_TOKEN", "")
    if not token:
        return JsonResponse({"error": "Translation is unavailable (gateway not configured)."}, status=503)

    messages = [
        {
            "role": "system",
            "content": (
                "You are a professional subtitle translation engine: output only "
                "the translated text, no explanations, no quotes."
            ),
        },
        {
            "role": "user",
            "content": f"Translate the following into {TRANSLATION_LANGS[lang]}:\n\n{segment.text}",
        },
    ]
    try:
        source = llm_client.stream_chat_completions(token, messages)
        raw = b"".join(source)
    except llm_client.GatewayError:
        return JsonResponse({"error": "Translation is temporarily unavailable, please retry later."}, status=502)

    text = _extract_sse_text(raw).strip()
    if not text:
        return JsonResponse({"error": "Empty translation result, please retry later."}, status=502)
    TranslationCache.objects.create(segment=segment, lang=lang, text=text)
    return JsonResponse({"segment_id": segment.id, "lang": lang, "text": text, "cached": False})


# --- Peer Play API -----------------------------------------------------------

def _peer_code():
    while True:
        code = secrets.token_urlsafe(6)[:8]
        if not PeerSession.objects.filter(code=code).exists():
            return code


def _session_or_none(code):
    return PeerSession.objects.filter(code=code).first()


def _is_host(request, session):
    return request.COOKIES.get(f"vv_host_{session.code}", "") == session.host_key


def _nickname(request):
    return (request.COOKIES.get("vv_peer_name") or "Guest").strip()[:40] or "Guest"


@require_POST
def api_peer_start(request):
    """POST api/peer/start/ {media_id, name} -> session url + host cookie."""
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Request body is not valid JSON."}, status=400)
    media = MediaItem.objects.filter(pk=data.get("media_id")).first()
    if media is None:
        return JsonResponse({"error": "Media item not found."}, status=404)
    if media.type not in ("video", "audio"):
        return JsonResponse({"error": "Peer Play is only available for video/audio items."}, status=400)
    name = (str(data.get("name") or "Host").strip() or "Host")[:40]

    session = PeerSession.objects.create(
        media=media, code=_peer_code(), host_name=name, host_key=secrets.token_hex(16)
    )
    response = JsonResponse({"code": session.code, "url": f"{API_BASE}/peer/{session.code}/"})
    response.set_cookie(f"vv_host_{session.code}", session.host_key, max_age=60 * 60 * 24)
    return response


@require_GET
def api_peer_state(request, code):
    """GET api/peer/<code>/state/ — host-authoritative playback state."""
    session = _session_or_none(code)
    if session is None:
        return JsonResponse({"error": "Session not found."}, status=404)
    since = timezone.now() - timedelta(seconds=REACTION_WINDOW_SECONDS)
    reactions = [
        {"name": r.display_name, "emoji": r.emoji}
        for r in session.reactions.filter(created_at__gte=since)
    ]
    return JsonResponse(
        {
            "code": session.code,
            "status": session.status,
            "host_name": session.host_name,
            "is_host": _is_host(request, session),
            "playing": session.playing,
            "position": session.position,
            "updated_at": session.updated_at.isoformat(),
            "media": {
                "id": session.media.id,
                "title": session.media.title,
                "type": session.media.type,
                "source_url": session.media.source_url,
            },
            "recent_reactions": reactions,
        }
    )


@require_POST
def api_peer_control(request, code):
    """POST api/peer/<code>/control/ {playing, position} — host only."""
    session = _session_or_none(code)
    if session is None:
        return JsonResponse({"error": "Session not found."}, status=404)
    if session.status == PeerSession.Status.ENDED:
        return JsonResponse({"error": "This session has ended."}, status=400)
    if not _is_host(request, session):
        return JsonResponse({"error": "Only the host can control playback."}, status=403)
    try:
        data = json.loads(request.body or b"{}")
        playing = bool(data.get("playing"))
        position = max(0.0, float(data.get("position", 0.0)))
    except (json.JSONDecodeError, TypeError, ValueError):
        return JsonResponse({"error": "Invalid control payload."}, status=400)
    session.playing = playing
    session.position = position
    session.save()
    return JsonResponse({"ok": True, "playing": playing, "position": position})


@require_POST
def api_peer_end(request, code):
    """POST api/peer/<code>/end/ — host ends the session."""
    session = _session_or_none(code)
    if session is None:
        return JsonResponse({"error": "Session not found."}, status=404)
    if not _is_host(request, session):
        return JsonResponse({"error": "Only the host can end the session."}, status=403)
    session.status = PeerSession.Status.ENDED
    session.save()
    return JsonResponse({"ok": True, "status": session.status})


@require_GET
def api_peer_chat(request, code):
    """GET api/peer/<code>/chat/?after=<id> — messages after the given id."""
    session = _session_or_none(code)
    if session is None:
        return JsonResponse({"error": "Session not found."}, status=404)
    after = request.GET.get("after") or 0
    try:
        after = int(after)
    except ValueError:
        after = 0
    messages = [
        {"id": m.id, "name": m.display_name, "text": m.text}
        for m in session.messages.filter(id__gt=after)
    ]
    return JsonResponse({"messages": messages})


@require_POST
def api_peer_chat_send(request, code):
    """POST api/peer/<code>/chat-send/ {text} — send a chat message."""
    session = _session_or_none(code)
    if session is None:
        return JsonResponse({"error": "Session not found."}, status=404)
    if session.status == PeerSession.Status.ENDED:
        return JsonResponse({"error": "This session has ended."}, status=400)
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Request body is not valid JSON."}, status=400)
    text = str(data.get("text") or "").strip()
    if not text:
        return JsonResponse({"error": "Message must not be empty."}, status=400)
    if len(text) > 500:
        return JsonResponse({"error": "Message too long (500 characters max)."}, status=400)
    message = ChatMessage.objects.create(
        session=session, display_name=_nickname(request), text=text
    )
    return JsonResponse({"ok": True, "id": message.id})


@require_POST
def api_peer_reaction(request, code):
    """POST api/peer/<code>/reaction/ {emoji} — floating reaction."""
    session = _session_or_none(code)
    if session is None:
        return JsonResponse({"error": "Session not found."}, status=404)
    if session.status == PeerSession.Status.ENDED:
        return JsonResponse({"error": "This session has ended."}, status=400)
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Request body is not valid JSON."}, status=400)
    emoji = (str(data.get("emoji") or "").strip())[:8]
    if not emoji:
        return JsonResponse({"error": "Emoji must not be empty."}, status=400)
    Reaction.objects.create(session=session, display_name=_nickname(request), emoji=emoji)
    return JsonResponse({"ok": True})
