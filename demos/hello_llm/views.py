import json

from django.conf import settings
from django.http import HttpResponse, JsonResponse, StreamingHttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from common.permissions import project_access_required
from llm_gateway import client as llm_client

SYSTEM_PROMPT = "You are the demo assistant on the Anthology platform. Keep answers short and friendly."


@project_access_required("hello-llm")
def index(request):
    """Demo landing page — inherits the platform base template and theme."""
    return render(request, "hello_llm/index.html")


@project_access_required("hello-llm")
@require_POST
def chat(request):
    """Proxy chat messages through the unified gateway (single LLM entry)."""
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": {"message": "Request body is not valid JSON."}}, status=400)
    message = str(data.get("message") or "").strip()
    if not message:
        return JsonResponse({"error": {"message": "Message must not be empty."}}, status=400)

    token = getattr(settings, "HELLO_LLM_GATEWAY_TOKEN", "")
    if not token:
        return JsonResponse(
            {"error": {"message": "Demo gateway token is not configured; set HELLO_LLM_GATEWAY_TOKEN in the env."}},
            status=503,
        )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message},
    ]
    try:
        source = llm_client.stream_chat_completions(token, messages)
        first = next(source)
    except StopIteration:
        return JsonResponse({"error": {"message": "The gateway returned an empty response."}}, status=502)
    except llm_client.GatewayError as exc:
        return HttpResponse(exc.body, status=exc.status_code, content_type="application/json")

    def chained():
        yield first
        yield from source

    return StreamingHttpResponse(chained(), content_type="text/event-stream")
