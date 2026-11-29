from common.registry import DemoMeta

META = DemoMeta(
    slug="vosynverse",
    title="VosynVerse Demo",
    summary=(
        "Multilingual media platform concept demo: media library, playback, "
        "transcripts, LLM translation, TTS and Peer Play watch parties — a "
        "minimal but working take on the VosynVerse product brief."
    ),
    tags=("django", "media", "llm-gateway", "peer-play"),
    url_prefix="/demos/vosynverse/",
    initial_visibility="public",
)
