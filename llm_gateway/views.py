import hashlib
import json
import time

from django.conf import settings
from django.http import HttpResponse, StreamingHttpResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .errors import error_response
from .models import ApiToken, UsageRecord
from .ratelimit import consume_rate_limit
from .upstreams import OpenAICompatibleUpstream, UpstreamUnavailable


def known_provider_names():
    """Provider keys currently configured via env (admin hint + validation)."""
    return list(settings.LLM_PROVIDERS.keys())


def authenticate_token(request):
    """Bearer-token auth. Returns the ApiToken or None.

    Missing/invalid/revoked/expired are all the same 401 — no distinction
    is leaked to the caller.
    """
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    raw = header[len("Bearer "):].strip()
    if not raw:
        return None
    digest = hashlib.sha256(raw.encode()).hexdigest()
    token = ApiToken.objects.filter(token_hash=digest, is_active=True).first()
    if token is None:
        return None
    if token.valid_until is not None and timezone.now() > token.valid_until:
        return None
    return token


def build_upstream(provider_name, provider_config):
    return OpenAICompatibleUpstream(
        provider_name, provider_config["base_url"], provider_config["api_key"]
    )


def _record(token, status, *, model="", stream=False, prompt_tokens=None,
            completion_tokens=None, duration_ms=0, status_code=None):
    UsageRecord.objects.create(
        project=token.project,
        token=token,
        model=model,
        stream=stream,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        duration_ms=duration_ms,
        status=status,
        status_code=status_code,
    )


@csrf_exempt
@require_POST
def chat_completions(request):
    """OpenAI-compatible chat completions endpoint (streaming + buffered)."""
    token = authenticate_token(request)
    if token is None:
        return error_response(401, "Invalid or missing API token.", code="invalid_api_key")

    try:
        payload = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        _record(token, UsageRecord.Status.CLIENT_ERROR, status_code=400)
        return error_response(400, "Request body is not valid JSON.", code="invalid_body")

    if not isinstance(payload.get("messages"), list):
        _record(token, UsageRecord.Status.CLIENT_ERROR, status_code=400)
        return error_response(400, "The messages field is required and must be a list.", code="invalid_messages")

    if not consume_rate_limit(token):
        _record(token, UsageRecord.Status.RATE_LIMITED, status_code=429)
        return error_response(
            429, "Rate limit exceeded, please retry later.", err_type="requests", code="rate_limit_exceeded"
        )

    config = getattr(token.project, "llm_config", None)
    if config is None or not config.is_enabled:
        _record(token, UsageRecord.Status.CLIENT_ERROR, status_code=400)
        return error_response(
            400, "No upstream provider is configured for this project. Contact the administrator.",
            code="project_not_configured",
        )

    provider = settings.LLM_PROVIDERS.get(config.provider)
    if provider is None:
        _record(token, UsageRecord.Status.CLIENT_ERROR, status_code=400)
        return error_response(
            400, "The configured upstream provider is unavailable. Contact the administrator.",
            code="provider_not_configured",
        )

    stream = bool(payload.get("stream"))
    model = payload.get("model") or config.model
    payload = {**payload, "model": model}

    upstream = build_upstream(config.provider, provider)
    started = time.monotonic()
    try:
        result = upstream.open(payload)
    except UpstreamUnavailable:
        duration_ms = int((time.monotonic() - started) * 1000)
        _record(
            token, UsageRecord.Status.UPSTREAM_ERROR, model=model, stream=stream,
            duration_ms=duration_ms, status_code=502,
        )
        return error_response(
            502, "Upstream service is temporarily unavailable, please retry later.", err_type="api_error", code="upstream_error"
        )

    if result.error_body is not None:
        # Upstream 4xx: no retry happened; pass the OpenAI-format body through.
        duration_ms = int((time.monotonic() - started) * 1000)
        _record(
            token, UsageRecord.Status.CLIENT_ERROR, model=model, stream=stream,
            duration_ms=duration_ms, status_code=result.status_code,
        )
        return HttpResponse(
            result.error_body, status=result.status_code,
            content_type="application/json",
        )

    if stream:
        # SSE passthrough — no server-side aggregation buffer.
        _record(token, UsageRecord.Status.OK, model=model, stream=True)
        return StreamingHttpResponse(
            result.chunks, status=result.status_code, content_type="text/event-stream"
        )

    data = b"".join(result.chunks)
    duration_ms = int((time.monotonic() - started) * 1000)
    prompt_tokens = completion_tokens = None
    try:
        usage = json.loads(data).get("usage") or {}
        prompt_tokens = usage.get("prompt_tokens")
        completion_tokens = usage.get("completion_tokens")
    except (json.JSONDecodeError, AttributeError):
        pass
    _record(
        token, UsageRecord.Status.OK, model=model, stream=False,
        prompt_tokens=prompt_tokens, completion_tokens=completion_tokens,
        duration_ms=duration_ms,
    )
    return HttpResponse(data, status=result.status_code, content_type="application/json")
