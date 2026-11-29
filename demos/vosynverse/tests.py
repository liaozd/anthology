"""VosynVerse demo tests, grouped per task (1.x–6.x)."""
import json
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from common.models import User
from gallery.models import Project
from llm_gateway.client import GatewayError

from .models import (
    ChatMessage,
    MediaItem,
    PeerSession,
    PlaybackProgress,
    Reaction,
    TranscriptSegment,
    TranslationCache,
)


def _seeded():
    return call_command("sync_projects", verbosity=0)


class SeedDataTests(TestCase):
    def test_seed_migration_creates_four_types(self):
        types = set(MediaItem.objects.values_list("type", flat=True))
        self.assertEqual(types, {"video", "audio", "text", "image"})

    def test_video_and_audio_have_transcripts(self):
        for media_type in ("video", "audio"):
            media = MediaItem.objects.get(type=media_type)
            self.assertGreaterEqual(
                media.transcript_segments.count(), 4, media_type
            )

    def test_gallery_auto_registers_demo(self):
        _seeded()
        self.assertTrue(Project.objects.filter(slug="vosynverse").exists())


class ApiMediaListTests(TestCase):
    def test_list_returns_seeded_items(self):
        response = self.client.get("/demos/vosynverse/api/media/")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], MediaItem.objects.count())
        self.assertIn("items", payload)
        item = payload["items"][0]
        for field in ("id", "title", "summary", "type", "tags", "url"):
            self.assertIn(field, item)

    def test_search_filters_by_title_and_summary(self):
        hit = self.client.get("/demos/vosynverse/api/media/", {"q": "Sintel"}).json()
        self.assertEqual(hit["count"], 1)
        miss = self.client.get("/demos/vosynverse/api/media/", {"q": "zzz-nothing"}).json()
        self.assertEqual(miss["count"], 0)
        summary_hit = self.client.get(
            "/demos/vosynverse/api/media/", {"q": "image viewer"}
        ).json()
        self.assertEqual(summary_hit["count"], 1)


class LibraryViewTests(TestCase):
    """Task 2.2: library home + typed detail views (public)."""

    def setUp(self):
        _seeded()
        self.video = MediaItem.objects.get(type="video")
        self.text = MediaItem.objects.get(type="text")

    def test_index_shows_seeded_cards(self):
        response = self.client.get("/demos/vosynverse/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sintel Trailer")
        self.assertContains(response, "translation is not enough")

    def test_index_search_filters_and_empty_state(self):
        hit = self.client.get("/demos/vosynverse/", {"q": "Sintel"})
        self.assertContains(hit, "Sintel Trailer")
        self.assertNotContains(hit, "Valley Light")
        miss = self.client.get("/demos/vosynverse/", {"q": "zzz-nothing"})
        self.assertContains(miss, "Nothing matches")

    def test_video_detail_renders_player(self):
        response = self.client.get(f"/demos/vosynverse/media/{self.video.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<video")
        self.assertContains(response, "vvPlayer")

    def test_text_detail_renders_reading_view(self):
        response = self.client.get(f"/demos/vosynverse/media/{self.text.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "vv-reading")
        self.assertContains(response, "localization")

    def test_demo_pages_use_vv_theme_and_platform_pages_do_not(self):
        demo = self.client.get("/demos/vosynverse/")
        self.assertContains(demo, "vv-theme")
        gallery = self.client.get("/")
        self.assertNotContains(gallery, "vv-theme")


class AddMediaTests(TestCase):
    """Task 2.4: URL-based content creation (login required)."""

    def setUp(self):
        _seeded()
        self.user = User.objects.create_user("creator", password="s3cretpw")
        self.url = "/demos/vosynverse/add/"

    def test_anonymous_redirects_to_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_logged_in_can_create_video_item(self):
        self.client.login(username="creator", password="s3cretpw")
        response = self.client.post(
            self.url,
            {
                "type": "video",
                "title": "My Clip",
                "summary": "",
                "source_url": "https://example.com/clip.mp4",
                "text_body": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        item = MediaItem.objects.get(title="My Clip")
        self.assertEqual(item.type, "video")
        self.assertRegex(response["Location"], rf"/media/{item.id}/")

    def test_https_only_scheme(self):
        self.client.login(username="creator", password="s3cretpw")
        response = self.client.post(
            self.url,
            {
                "type": "video",
                "title": "Bad",
                "source_url": "javascript:alert(1)",
                "text_body": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(MediaItem.objects.filter(title="Bad").exists())

    def test_text_item_requires_body(self):
        self.client.login(username="creator", password="s3cretpw")
        response = self.client.post(
            self.url,
            {"type": "text", "title": "Empty", "source_url": "", "text_body": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(MediaItem.objects.filter(title="Empty").exists())

    def test_video_item_requires_url(self):
        self.client.login(username="creator", password="s3cretpw")
        response = self.client.post(
            self.url, {"type": "video", "title": "NoUrl", "source_url": "", "text_body": ""}
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(MediaItem.objects.filter(title="NoUrl").exists())

    def test_transcript_lines_create_segments(self):
        """Reflection round: user-added media can ship its own transcript."""
        self.client.login(username="creator", password="s3cretpw")
        response = self.client.post(
            self.url,
            {
                "type": "video",
                "title": "With Transcript",
                "source_url": "https://example.com/clip.mp4",
                "transcript": "0.0 8.0 First line here.\n8.0 16.0 Second line.\n",
            },
        )
        self.assertEqual(response.status_code, 302)
        item = MediaItem.objects.get(title="With Transcript")
        segments = list(item.transcript_segments.order_by("order"))
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[0].start, 0.0)
        self.assertEqual(segments[1].text, "Second line.")

    def test_transcript_invalid_line_rejected(self):
        self.client.login(username="creator", password="s3cretpw")
        response = self.client.post(
            self.url,
            {
                "type": "video",
                "title": "Bad Transcript",
                "source_url": "https://example.com/clip.mp4",
                "transcript": "0.0 8.0 ok line\nnot-a-number line\n",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Line 2")
        self.assertFalse(MediaItem.objects.filter(title="Bad Transcript").exists())

    def test_transcript_empty_lines_skipped(self):
        self.client.login(username="creator", password="s3cretpw")
        self.client.post(
            self.url,
            {
                "type": "video",
                "title": "Sparse Transcript",
                "source_url": "https://example.com/clip.mp4",
                "transcript": "\n\n1.0 2.0 only one\n\n",
            },
        )
        item = MediaItem.objects.get(title="Sparse Transcript")
        self.assertEqual(item.transcript_segments.count(), 1)


SSE_OK = b'data: {"choices":[{"delta":{"content":"Hola"}}]}\n\ndata: [DONE]\n\n'


class TranscriptPanelTests(TestCase):
    """Task 3.1: transcript panel markup + mm:ss formatting."""

    def setUp(self):
        _seeded()
        self.video = MediaItem.objects.get(type="video")

    def test_video_detail_contains_transcript_panel(self):
        response = self.client.get(f"/demos/vosynverse/media/{self.video.id}/")
        self.assertContains(response, "vv-transcript")
        self.assertContains(response, "vv-segment")
        self.assertContains(response, "data-start=")
        self.assertContains(response, "vv-player")

    def test_segment_times_rendered_as_mmss(self):
        response = self.client.get(f"/demos/vosynverse/media/{self.video.id}/")
        content = response.content.decode()
        self.assertIn("0:08", content)  # 8.0s -> 0:08
        self.assertNotIn(">8.0<", content)

    def test_text_detail_has_tts_script(self):
        text = MediaItem.objects.get(type="text")
        response = self.client.get(f"/demos/vosynverse/media/{text.id}/")
        self.assertContains(response, "vv-tts")
        self.assertContains(response, "vvSpeakAll")


class ProgressApiTests(TestCase):
    """Task 3.2: per-visitor playback progress."""

    def setUp(self):
        _seeded()
        self.video = MediaItem.objects.get(type="video")
        self.url = f"/demos/vosynverse/api/progress/{self.video.id}/"

    def test_initially_no_position(self):
        response = self.client.get(self.url)
        self.assertEqual(response.json(), {"position": None})

    def test_post_then_get_roundtrip(self):
        response = self.client.post(self.url, data=json.dumps({"position": 61.5}), content_type="application/json")
        self.assertEqual(response.json()["ok"], True)
        self.assertEqual(self.client.get(self.url).json()["position"], 61.5)

    def test_negative_position_clamped(self):
        self.client.post(self.url, data=json.dumps({"position": -5}), content_type="application/json")
        self.assertEqual(self.client.get(self.url).json()["position"], 0.0)

    def test_visitors_are_isolated(self):
        self.client.post(self.url, data=json.dumps({"position": 30}), content_type="application/json")
        other = self.client_class()
        self.assertEqual(other.get(self.url).json()["position"], None)

    def test_invalid_body_400(self):
        response = self.client.post(self.url, data=b"{bad", content_type="application/json")
        self.assertEqual(response.status_code, 400)


class TranslateApiTests(TestCase):
    """Task 4.1: gateway-backed segment translation with cache + degrade."""

    def setUp(self):
        _seeded()
        self.video = MediaItem.objects.get(type="video")
        self.segment = self.video.transcript_segments.first()
        self.url = f"/demos/vosynverse/api/transcript/{self.segment.id}/translate/"

    def _call(self, lang="zh"):
        return self.client.post(self.url, data=json.dumps({"lang": lang}), content_type="application/json")

    @override_settings(VOSYNVERSE_GATEWAY_TOKEN="sk-anth-vv-token")
    def test_success_creates_cache(self):
        with mock.patch(
            "llm_gateway.client.stream_chat_completions", return_value=iter([SSE_OK])
        ) as mocked:
            response = self._call()
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["text"], "Hola")
        self.assertFalse(payload["cached"])
        self.assertTrue(TranslationCache.objects.filter(segment=self.segment, lang="zh").exists())
        self.assertEqual(mocked.call_count, 1)

    @override_settings(VOSYNVERSE_GATEWAY_TOKEN="sk-anth-vv-token")
    def test_second_call_hits_cache_without_gateway(self):
        with mock.patch(
            "llm_gateway.client.stream_chat_completions", return_value=iter([SSE_OK])
        ):
            self._call()
        with mock.patch(
            "llm_gateway.client.stream_chat_completions", return_value=iter([SSE_OK])
        ) as mocked:
            response = self._call()
        payload = response.json()
        self.assertTrue(payload["cached"])
        self.assertEqual(payload["text"], "Hola")
        mocked.assert_not_called()

    @override_settings(VOSYNVERSE_GATEWAY_TOKEN="")
    def test_missing_token_degrades_gracefully(self):
        response = self._call()
        self.assertEqual(response.status_code, 503)
        self.assertIn("error", response.json())

    @override_settings(VOSYNVERSE_GATEWAY_TOKEN="sk-anth-vv-token")
    def test_gateway_error_degrades(self):
        with mock.patch(
            "llm_gateway.client.stream_chat_completions",
            side_effect=GatewayError(502, '{"error":{}}'),
        ):
            response = self._call()
        self.assertEqual(response.status_code, 502)

    def test_unsupported_language_400(self):
        response = self._call(lang="klingon")
        self.assertEqual(response.status_code, 400)

    def test_translation_panel_in_page(self):
        """Task 4.2: the panel + language selector ship with the page."""
        response = self.client.get(f"/demos/vosynverse/media/{self.video.id}/")
        self.assertContains(response, "vvTranslate")
        self.assertContains(response, "vvLang")
        self.assertContains(response, "vv-translate")


class PeerPlayApiTests(TestCase):
    """Tasks 5.1–5.4: sessions, host-authoritative sync, chat, reactions."""

    def setUp(self):
        _seeded()
        self.video = MediaItem.objects.get(type="video")
        self.start_url = "/demos/vosynverse/api/peer/start/"

    def _start(self, name="Host"):
        response = self.client.post(
            self.start_url,
            data=json.dumps({"media_id": self.video.id, "name": name}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.code = payload["code"]
        self.session = PeerSession.objects.get(code=self.code)
        # test client persists cookies (incl. host cookie) automatically
        return payload

    def _control(self, playing=True, position=12.0):
        return self.client.post(
            f"/demos/vosynverse/api/peer/{self.code}/control/",
            data=json.dumps({"playing": playing, "position": position}),
            content_type="application/json",
        )

    def test_start_creates_session_with_share_link_and_host_cookie(self):
        payload = self._start(name="Alice")
        self.assertEqual(self.session.host_name, "Alice")
        self.assertIn(f"/peer/{self.code}/", payload["url"])
        self.assertIn(f"vv_host_{self.code}", self.client.cookies)

    def test_start_rejects_text_media(self):
        text = MediaItem.objects.get(type="text")
        response = self.client.post(
            self.start_url, data=json.dumps({"media_id": text.id}), content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)

    def test_state_visible_to_guest_and_host_flagged(self):
        self._start(name="Alice")
        guest = self.client_class()
        state = guest.get(f"/demos/vosynverse/api/peer/{self.code}/state/").json()
        self.assertFalse(state["is_host"])
        self.assertEqual(state["host_name"], "Alice")
        self.assertIn("media", state)

    def test_guest_cannot_control(self):
        self._start()
        other = self.client_class()
        response = other.post(
            f"/demos/vosynverse/api/peer/{self.code}/control/",
            data=json.dumps({"playing": True, "position": 99}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        self.session.refresh_from_db()
        self.assertFalse(self.session.playing)

    def test_host_control_updates_state(self):
        self._start()
        response = self._control(playing=True, position=42.5)
        self.assertEqual(response.status_code, 200)
        self.session.refresh_from_db()
        self.assertTrue(self.session.playing)
        self.assertAlmostEqual(self.session.position, 42.5)
        state = self.client.get(f"/demos/vosynverse/api/peer/{self.code}/state/").json()
        self.assertTrue(state["playing"])
        self.assertEqual(state["position"], 42.5)
        self.assertTrue(state["is_host"])

    def test_chat_roundtrip_and_length_limit(self):
        self._start()
        send_url = f"/demos/vosynverse/api/peer/{self.code}/chat-send/"
        self.client.cookies["vv_peer_name"] = "Tester"
        ok = self.client.post(send_url, data=json.dumps({"text": "Hello there!"}), content_type="application/json")
        self.assertEqual(ok.json()["ok"], True)
        too_long = self.client.post(
            send_url, data=json.dumps({"text": "x" * 501}), content_type="application/json"
        )
        self.assertEqual(too_long.status_code, 400)
        feed = self.client.get(f"/demos/vosynverse/api/peer/{self.code}/chat/").json()
        self.assertEqual(len(feed["messages"]), 1)
        self.assertEqual(feed["messages"][0]["name"], "Tester")
        # after=<id> filtering
        last_id = feed["messages"][0]["id"]
        self.client.post(send_url, data=json.dumps({"text": "Second message"}), content_type="application/json")
        feed2 = self.client.get(f"/demos/vosynverse/api/peer/{self.code}/chat/?after={last_id}").json()
        self.assertEqual([m["text"] for m in feed2["messages"]], ["Second message"])

    def test_reaction_appears_in_state(self):
        self._start()
        self.client.cookies["vv_peer_name"] = "Fan"
        self.client.post(
            f"/demos/vosynverse/api/peer/{self.code}/reaction/",
            data=json.dumps({"emoji": "👍"}),
            content_type="application/json",
        )
        state = self.client.get(f"/demos/vosynverse/api/peer/{self.code}/state/").json()
        self.assertIn({"name": "Fan", "emoji": "👍"}, state["recent_reactions"])

    def test_host_ends_session_and_everyone_is_locked_out(self):
        self._start()
        self.client.post(f"/demos/vosynverse/api/peer/{self.code}/end/")
        state = self.client.get(f"/demos/vosynverse/api/peer/{self.code}/state/").json()
        self.assertEqual(state["status"], "ended")
        self.assertEqual(self._control().status_code, 400)
        send = self.client.post(
            f"/demos/vosynverse/api/peer/{self.code}/chat-send/",
            data=json.dumps({"text": "late"}),
            content_type="application/json",
        )
        self.assertEqual(send.status_code, 400)

    def test_ended_session_page_is_friendly(self):
        self._start()
        self.session.status = PeerSession.Status.ENDED
        self.session.save()
        response = self.client.get(f"/demos/vosynverse/peer/{self.code}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "has ended")

    def test_active_session_page_renders_player(self):
        self._start()
        response = self.client.get(f"/demos/vosynverse/peer/{self.code}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<video")
        self.assertContains(response, "vv-peer")
