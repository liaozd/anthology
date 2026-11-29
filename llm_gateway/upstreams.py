"""Upstream adapters for the LLM gateway.

OpenAICompatibleUpstream covers OpenAI / DeepSeek / Qwen / Kimi / GLM and
any other OpenAI-compatible provider. It performs one retried request per
gateway call (network errors and 5xx only — 4xx never retries) and hands
raw response bytes to the view, which passes them through untouched.
"""
import time
from dataclasses import dataclass
from typing import Iterable, Optional, Tuple

import httpx

from django.conf import settings


class UpstreamUnavailable(Exception):
    """All retry attempts exhausted (network error or persistent 5xx)."""


@dataclass
class UpstreamResult:
    status_code: int
    error_body: Optional[bytes]  # upstream 4xx body, returned as-is
    chunks: Optional[Iterable[bytes]]  # 2xx raw byte stream (SSE or JSON)


class OpenAICompatibleUpstream:
    def __init__(
        self,
        provider_name,
        base_url,
        api_key,
        transport=None,
        timeout=None,
    ):
        self.provider_name = provider_name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._transport = transport  # test seam: inject httpx.MockTransport
        self._timeout = timeout if timeout is not None else settings.LLM_GATEWAY_TIMEOUT

    def _client(self):
        return httpx.Client(
            timeout=httpx.Timeout(connect=10.0, read=self._timeout, write=30.0, pool=10.0),
            transport=self._transport,
        )

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _attempts(self):
        return max(1, settings.LLM_GATEWAY_RETRY_ATTEMPTS)

    def _sleep(self, attempt):
        time.sleep(settings.LLM_GATEWAY_RETRY_BACKOFF * (2 ** attempt))

    def open(self, payload) -> UpstreamResult:
        """Send the request upstream with the retry policy applied.

        - network errors / 5xx: retried with exponential backoff;
        - 4xx: returned immediately (error_body set, no retry);
        - 2xx: returned as a raw chunk iterator (nothing is buffered).

        The httpx client stays open until the returned chunk iterator is
        exhausted (it closes the client in its finally), so streaming
        responses outlive this call.
        """
        attempts = self._attempts()
        client = self._client()
        last_error = None
        try:
            for attempt in range(attempts):
                more_attempts = attempt + 1 < attempts
                try:
                    ctx = client.stream(
                        "POST",
                        f"{self.base_url}/chat/completions",
                        headers=self._headers(),
                        json=payload,
                    )
                    response = ctx.__enter__()
                except httpx.TransportError as exc:
                    last_error = exc
                    if more_attempts:
                        self._sleep(attempt)
                    continue
                if response.status_code >= 500:
                    response.read()  # drain before closing
                    ctx.__exit__(None, None, None)
                    last_error = UpstreamUnavailable(
                        f"{self.provider_name} returned {response.status_code}"
                    )
                    if more_attempts:
                        self._sleep(attempt)
                    continue
                if response.status_code >= 400:
                    body = response.read()
                    ctx.__exit__(None, None, None)
                    client.close()
                    return UpstreamResult(response.status_code, body, None)
                return UpstreamResult(
                    response.status_code, None, self._passthrough(ctx, response, client)
                )
            raise UpstreamUnavailable(str(last_error))
        except UpstreamUnavailable:
            client.close()
            raise

    def _passthrough(self, ctx, response, client):
        """Yield raw upstream bytes; close stream + client when done."""

        def generator():
            try:
                yield from response.iter_bytes()
            finally:
                ctx.__exit__(None, None, None)
                client.close()

        return generator()
