"""Datong "Shuidao" bid demo: two self-contained static pages (a desktop
pitch with an in-frame phone, and a mobile-only page) served straight from
/static/ via whitenoise. No backend, no sign-in — the jump entry only
protects the gallery card, exactly like any redirect-mode external project
(see docs/demo-onboarding.md, "Static-page demos")."""
from common.registry import ExternalProjectMeta as ProjectMeta

META = ProjectMeta(
    slug="datong-shuidao",
    title="Shuidao · Datong — AI City Companion (static demo)",
    url="/static/demos/datong-shuidao/index.html",
    initial_visibility="public",
    summary=(
        "A pure front-end travel companion for Datong: hand-picked food, "
        "sights, souvenirs and stays, one scripted itinerary planner, "
        "claimable demo coupons and a city-wall message board — shown on "
        "desktop as a pitch beside a phone frame."
    ),
    tags=("static", "mobile-web", "travel", "frontend-only"),
    # The pitch page is responsive; the mobile page is the clean phone-only
    # entry to send to clients.
    links=(("Mobile demo", "/static/demos/datong-shuidao/mobile.html"),),
    links_zh=(("手机版演示", "/static/demos/datong-shuidao/mobile.html"),),
    title_zh="水到 · 大同 — AI 城市伴游(静态演示)",
    summary_zh=(
        "大同旅游纯前端演示:必吃 / 必玩 / 必购 / 必住精选,一张替你想好的行程单,"
        "可领的演示券与「留一言」城墙留言板;桌面端以说明栏 + 手机框呈现介绍页。"
    ),
    tags_zh=("纯静态", "移动端网页", "文旅", "无后端"),
)
