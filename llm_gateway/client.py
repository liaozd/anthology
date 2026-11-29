"""Server-side client demo apps use to reach the gateway.

Demos must go through this module (AGENTS.md isolation rule) so every
LLM call — wherever it originates — flows through the single gateway
entry point with token auth, rate limiting and usage accounting.
"""
from typing import List, Optional

import httpx

from django.conf import settings


class GatewayError(Exception):
    """The gateway rejected the call (4xx/5xx). Body carries the OpenAI error."""

    def __init__(self, status_code, body):
        self.status_code = status_code
        self.body = body
        super().__init__(f"gateway {status_code}: {body[:200]}")


def stream_chat_completions(
    token: str,
    messages: List[dict],
    model: Optional[str] = None,
    transport=None,
    timeout: Optional[float] = None,
):
    """Yield raw SSE bytes streamed from the gateway.

    Raises GatewayError as soon as the gateway rejects the call (the error
    surfaces on the first iteration).
    """
    base = settings.ANTHOLOGY_GATEWAY_URL.rstrip("/")
    payload = {"messages": messages, "stream": True}
    if model:
        payload["model"] = model
    timeout = timeout if timeout is not None else settings.LLM_GATEWAY_TIMEOUT
    headers = {"Authorization": f"Bearer {token}"}
    with httpx.Client(
        timeout=httpx.Timeout(connect=10.0, read=timeout, write=30.0, pool=10.0),
        transport=transport,
    ) as client:
        with client.stream(
            "POST", f"{base}/chat/completions", headers=headers, json=payload
        ) as response:
            if response.status_code >= 400:
                body = response.read().decode(errors="replace")
                raise GatewayError(response.status_code, body)
            yield from response.iter_bytes()
