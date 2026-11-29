from common.registry import CaseStudy, DemoMeta

META = DemoMeta(
    slug="hello-llm",
    title="Hello LLM",
    summary=(
        "Minimal end-to-end sample: the demo integration protocol plus a streaming "
        "chat powered by the unified gateway. Also the template for new bid demos."
    ),
    tags=("django", "llm-gateway", "streaming"),
    url_prefix="/demos/hello-llm/",
    initial_visibility="public",
    # Template case study — new demos copy this shape (English copy per the
    # repo language convention).
    case_study=CaseStudy(
        problem=(
            "Client bids need a runnable demo fast, but every new demo used to mean "
            "a separate site with its own auth, LLM integration, and deployment — "
            "hours of boilerplate before any client-visible work."
        ),
        solution=(
            "One Django monolith hosts every demo app behind a single gallery: "
            "admin-issued accounts with three-tier visibility, and an OpenAI-compatible "
            "gateway with per-project tokens, rate limiting, and usage records. A new "
            "demo is one app plus a metadata declaration."
        ),
        stack=(
            "Django 5 templates\n"
            "Unified LLM gateway (httpx, SSE streaming)\n"
            "Token auth + DB counting-window rate limiting\n"
            "Bootstrap 5.3 (vendored, no CDN)\n"
            "Docker Compose single-container deploy"
        ),
        results=(
            "124-test suite gating every deploy\n"
            "New demo onboarding in under an hour\n"
            "One command from code to a live, health-checked site"
        ),
        og_image="",
    ),
)
