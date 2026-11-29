"""Server-side client demo apps use to reach the gateway.

Demos must go through this module (AGENTS.md isolation rule) so every
LLM call — wherever it originates — flows through the single gateway
entry point with token auth, rate limiting and usage accounting.
"""
import json
from typing import List, Optional

import httpx

from django.conf import settings


class GatewayError(Exception):
    """The gateway rejected the call (4xx/5xx) or was unreachable.

    Body carries the OpenAI-format error for 4xx/5xx responses; for
    transport failures (gateway down/unreachable) a 502 is synthesized so
    callers can handle every failure through one code path.
    """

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

    Raises GatewayError as soon as the gateway rejects the call or cannot
    be reached (the error surfaces on the first iteration).
    """
    base = settings.ANTHOLOGY_GATEWAY_URL.rstrip("/")
    payload = {"messages": messages, "stream": True}
    if model:
        payload["model"] = model
    timeout = timeout if timeout is not None else settings.LLM_GATEWAY_TIMEOUT
    headers = {"Authorization": f"Bearer {token}"}

    def _unreachable(exc: Exception) -> GatewayError:
        return GatewayError(
            502,
            json.dumps(
                {
                    "error": {
                        "message": "The gateway is temporarily unreachable, "
                        "please retry later.",
                        "type": "api_error",
                        "code": "gateway_unreachable",
                    }
                }
            ),
        )

    with httpx.Client(
        timeout=httpx.Timeout(connect=10.0, read=timeout, write=30.0, pool=10.0),
        transport=transport,
    ) as client:
        try:
            with client.stream(
                "POST", f"{base}/chat/completions", headers=headers, json=payload
            ) as response:
                if response.status_code >= 400:
                    body = response.read().decode(errors="replace")
                    raise GatewayError(response.status_code, body)
                yield from response.iter_bytes()
        except httpx.TransportError as exc:
            raise _unreachable(exc) from exc
