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
    # Template case study — new demos copy this shape. English is the required
    # copy; the *_zh fields below are optional display-only alternatives.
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
            "224-test suite gating every deploy\n"
            "New demo onboarding in under an hour\n"
            "One command from code to a live, health-checked site"
        ),
        og_image="",
        # Display-only Chinese content; the image list stays shared with English.
        problem_zh=(
            "投标需要一个能跑的 demo,但过去每加一个 demo 都要另起一套站点:自己的登录、"
            "自己的 LLM 接入、自己的部署——在见到客户之前先耗掉几小时样板代码。"
        ),
        solution_zh=(
            "一个 Django 单体承载所有 demo 应用,统一 Gallery 入口:admin 发放账号 + "
            "三档可见性,再加一个 OpenAI 兼容网关,支持按项目签发 token、限流与用量记录。"
            "接入新 demo 只需新增一个 app 加一份元数据声明。"
        ),
        stack_zh=(
            "Django 5 模板\n"
            "统一 LLM 网关(httpx,SSE 流式)\n"
            "Token 鉴权 + DB 计数窗限流\n"
            "Bootstrap 5.3(本地 vendor,无 CDN)\n"
            "Docker Compose 单容器部署"
        ),
        results_zh=(
            "224 条测试成为每次部署的准入门禁\n"
            "新 demo 一小时内接入上线\n"
            "一条命令从代码到健康检查通过的线上站点"
        ),
    ),
    title_zh="Hello LLM 示例",
    summary_zh=(
        "最小端到端样例:demo 接入协议 + 经统一网关的流式对话,"
        "同时作为新投标 demo 的接入模板。"
    ),
    tags_zh=("django", "LLM 网关", "流式输出"),
)
