from common.registry import DemoMeta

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
)
