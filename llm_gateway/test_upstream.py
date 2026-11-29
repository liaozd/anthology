"""OpenAICompatibleUpstream adapter: passthrough + retry policy (task 6.1/6.2)."""
import json
from unittest import mock

import httpx
from django.test import TestCase, override_settings

from .upstreams import OpenAICompatibleUpstream, UpstreamUnavailable

UPSTREAM_URL = "https://upstream.test/v1"
UPSTREAM_KEY = "upstream-secret-key"


def ok_json():
    return httpx.Response(
        200,
        json={"choices": [{"message": {"content": "hi"}}], "usage": {"prompt_tokens": 3, "completion_tokens": 2}},
    )


class OpenUpstreamTests(TestCase):
    def _upstream(self, handler, attempts=1):
        return OpenAICompatibleUpstream(
            "openai", UPSTREAM_URL, UPSTREAM_KEY,
            transport=httpx.MockTransport(handler),
        )

    def test_successful_call_yields_raw_bytes(self):
        calls = []

        def handler(request):
            calls.append(request)
            return ok_json()

        result = self._upstream(handler).open({"messages": []})
        self.assertIsNone(result.error_body)
        data = b"".join(result.chunks)
        self.assertIn(b'"content":"hi"', data)
        self.assertEqual(len(calls), 1)
        # Auth header carries the upstream key, URL hits /chat/completions.
        self.assertEqual(calls[0].headers["Authorization"], f"Bearer {UPSTREAM_KEY}")
        self.assertTrue(str(calls[0].url).endswith("/chat/completions"))

    def test_upstream_4xx_is_returned_without_retry(self):
        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(
                400,
                json={"error": {"message": "context too long", "type": "invalid_request_error"}},
            )

        with mock.patch("llm_gateway.upstreams.time.sleep") as slept:
            result = self._upstream(handler).open({"messages": []})
        self.assertEqual(result.status_code, 400)
        self.assertIn(b"context too long", result.error_body)
        self.assertEqual(len(calls), 1)  # exactly one call — never retried
        slept.assert_not_called()

    @override_settings(LLM_GATEWAY_RETRY_ATTEMPTS=3, LLM_GATEWAY_RETRY_BACKOFF=0.01)
    def test_5xx_is_retried_until_success(self):
        calls = []

        def handler(request):
            calls.append(request)
            if len(calls) < 3:
                return httpx.Response(503, text="overloaded")
            return ok_json()

        with mock.patch("llm_gateway.upstreams.time.sleep") as slept:
            result = self._upstream(handler).open({"messages": []})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(len(calls), 3)
        self.assertEqual(slept.call_count, 2)  # backoff between attempts
        # exponential backoff: 0.01, 0.02
        self.assertEqual([round(c.args[0], 3) for c in slept.call_args_list], [0.01, 0.02])

    @override_settings(LLM_GATEWAY_RETRY_ATTEMPTS=3, LLM_GATEWAY_RETRY_BACKOFF=0.01)
    def test_persistent_5xx_raises_upstream_unavailable(self):
        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(500, text="boom")

        with mock.patch("llm_gateway.upstreams.time.sleep"):
            with self.assertRaises(UpstreamUnavailable):
                self._upstream(handler).open({"messages": []})
        self.assertEqual(len(calls), 3)

    @override_settings(LLM_GATEWAY_RETRY_ATTEMPTS=2, LLM_GATEWAY_RETRY_BACKOFF=0.01)
    def test_transport_errors_are_retried(self):
        calls = []

        def handler(request):
            calls.append(request)
            raise httpx.ConnectError("down")

        with mock.patch("llm_gateway.upstreams.time.sleep"):
            with self.assertRaises(UpstreamUnavailable):
                self._upstream(handler).open({"messages": []})
        self.assertEqual(len(calls), 2)

    def test_streaming_response_is_not_buffered(self):
        sse = b'data: {"choices":[{"delta":{"content":"A"}}]}\n\ndata: [DONE]\n\n'

        def handler(request):
            return httpx.Response(200, content=sse, headers={"content-type": "text/event-stream"})

        result = self._upstream(handler).open({"messages": [], "stream": True})
        chunks = list(result.chunks)
        self.assertEqual(b"".join(chunks), sse)


class RealSocketStreamTests(TestCase):
    """Streams must survive after open() returns.

    MockTransport buffers everything, which hides fd-lifetime bugs; this
    test uses a real socket to pin the client-stays-open contract.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                payload = b'data: {"choices":[{"delta":{"content":"A"}}]}\n\ndata: [DONE]\n\n'
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        super().tearDownClass()

    def test_chunks_consumable_after_open_returns(self):
        upstream = OpenAICompatibleUpstream("openai", self.base_url, "k")
        result = upstream.open({"messages": [], "stream": True})
        # Consumed AFTER open() returned — a closed client here means the
        # connection was torn down too early.
        data = b"".join(result.chunks)
        self.assertIn(b"delta", data)

    def test_buffered_stream_consumable_after_open_returns(self):
        upstream = OpenAICompatibleUpstream("openai", self.base_url, "k")
        result = upstream.open({"messages": []})  # non-stream path joins chunks later
        data = b"".join(result.chunks)
        self.assertIn(b"delta", data)
