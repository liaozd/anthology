"""Minimal OpenAI-compatible mock upstream for local compose smoke tests.

Usage (see docker-compose.yml `mock` service, profile "smoke"):
    python mock_upstream.py   # listens on 0.0.0.0:9000

Serves non-streaming JSON and SSE streaming chat completions with fixed
content, so the gateway can be exercised end-to-end without real keys.
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) or b"{}"
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = {}
        model = body.get("model", "mock-model")

        if body.get("stream"):
            payload = (
                'data: {"choices":[{"delta":{"content":"He"}}]}\n\n'
                'data: {"choices":[{"delta":{"content":"llo!"}}]}\n\n'
                "data: [DONE]\n\n"
            ).encode("utf-8")
            content_type = "text/event-stream"
        else:
            payload = json.dumps(
                {
                    "choices": [{"message": {"content": "Hello!"}}],
                    "usage": {"prompt_tokens": 5, "completion_tokens": 2},
                    "model": model,
                }
            ).encode("utf-8")
            content_type = "application/json"

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 9000), Handler).serve_forever()
