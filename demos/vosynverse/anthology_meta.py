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
    title_zh="VosynVerse 演示",
    summary_zh=(
        "多语言媒体平台概念演示:媒体库、播放、字幕转写、LLM 翻译、TTS 与 "
        "Peer Play 一起看——按 VosynVerse 产品需求做的最小可用版本。"
    ),
    tags_zh=("django", "媒体", "LLM 网关", "一起看"),
)
