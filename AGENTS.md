# AGENTS.md

Anthology —— 投标演示聚合平台(域名 `anthology.lumiq.top`):Gallery 卡片展示各投标 demo + 统一 LLM/agent 网关。单人开发、单机部署、成本敏感;核心指标是新 demo 接入成本为小时级。

## 当前状态(先读这里)

MVP 已实现(OpenSpec 变更 `anthology-mvp-foundation`,全量测试通过;架构决策 D1–D8 在其 design.md)。后续改动仍走 OpenSpec 工作流(apply / sync / archive),新增能力先开 change。

- 每周一个 demo、手动部署:**单容器 + SQLite**(`./deploy.sh` = pull → build → 容器内跑测试 → up → :7991 健康检查,测试失败不 up;SQLite 文件在宿主机 `./data/` bind mount 持久化,对外端口 7991);缓存用进程内 LocMem(CACHE_BACKEND 可换,Redis/Postgres 后续再议,postgres+caddy 旧栈在 git 历史可找回);CI/CD 与 startdemo 脚手架已明确暂缓,重启信号记录在 proposal.md「后续(非本期)」。
- Demo 接入规范与新投标 checklist 见 **docs/demo-onboarding.md**(新增 demo 时照做,不要另起炉灶);部署/备份/排障 runbook 在 docs/deployment.md。

## 目标架构(必须遵守)

- Django 单体,主站用 Django templates,不做前后端分离。apps:
  - `common` —— 权限工具(`project_access_required`)、demo meta 注册(`common.registry`)、`User`(含 `valid_until`)、可复用聊天面板(`common/templates/common/chat_panel.html` + `common/static/common/js/chat.js`)
  - `gallery` —— 首页 + `Project` 模型 + `sync_projects`;`gallery/external/<slug>.py` 声明仓库外的项目(跳转 / 跨源嵌入 / 路径挂载 + 统一登录,见 docs/demo-onboarding.md)
  - `llm_gateway` —— LLM 网关(models/views/upstreams/ratelimit/client)
  - `demos/<name>` —— 每个投标 demo 一个独立 app(`demos/hello_llm` 接入模板;`demos/vosynverse` = VosynVerse 投标 demo,带调性主题层 `vv-theme.css` 与 Peer Play 轮询同步)
- **demo 隔离铁律**:demo app 只允许依赖 `common` 与 `llm_gateway` 的 client,禁止 demo 之间互相 import。
- demo 接入协议:app 内声明 `anthology_meta.py`(slug/title/summary/tags/URL 前缀);仓库外项目在 `gallery/external/` 声明(地址为 https 绝对地址或站内路径 `/ext/<slug>/`,后者经入口 nginx 路径挂载走统一登录)。`manage.py sync_projects` upsert 进 `gallery.Project`(slug 跨两类唯一);重复运行不得产生重复行。title/summary/tags 以代码声明为准,visibility/授权/is_active 以 DB(admin)为准——代码管"是什么",admin 管"谁能看"。
- 权限三档 `public` / `authenticated` / `restricted`,统一经 `project_access_required(slug)`(或 `ensure_project_access`;路径挂载的外部应用由入口 nginx `auth_request` 调 `/internal/auth/<slug>/`),不在各处重复实现权限逻辑。未登录 → 302 登录页并回跳;登录但无权限(含 restricted 直链)→ **404 不泄露存在性**。全站无注册,账号由 admin 发放;`User.valid_until` / `ApiToken.valid_until` 到期即失效(会话由 `common.middleware.ValidUntilMiddleware` 落回匿名)。
- 视觉主题:Bootstrap 5.3 dark 本地 vendor(`static/vendor/`)+ `static/theme/css/theme.css`(渐变强调色/卡片 hover/等宽点缀);**不引用任何外部 CDN**;demo 继承 `base.html` 即得统一观感,聊天面板一律复用 chat_panel include。
- **语言约定(2026-11-29 起,2026-12-21 双语修订)**:**代码层一律英文**——代码注释、JS 字符串、公开 API 响应与错误消息、admin 文案、模型 verbose_name/choices、demo 内部业务页面文案,新增内容勿引入中文(唯一例外:`LANGUAGES` 里 `简体中文` 是该语言的自名写法)。**展示层双语(en / zh-hans)**:平台外壳模板文案走 gettext(`locale/zh_Hans/LC_MESSAGES/django.po`,构建期编译,见 Dockerfile),项目卡片/案例内容靠声明里的可选 `*_zh` 字段逐字段回退英文(见 docs/demo-onboarding.md「双语声明」)。语言判定 = cookie `anthology_lang`(导航栏显式切换)> `Accept-Language` > 默认英文;**无 `/zh/` URL 前缀**,canonical/sitemap/OG/Twitter/JSON-LD 与 `/api/v1/` 恒为英文,`/admin/` 恒为英文(`AnthologyLocaleMiddleware`);HTML 响应带 `Vary: Accept-Language, Cookie`。README 双语:**默认英文**(README.md),中文镜像在 README.zh-CN.md(两份内容对齐,改动需同步);docs/ 目录下的技术/运维文档、OpenSpec artifacts、AGENTS.md 仍用中文。

## LLM 网关约定

- OpenAI 兼容入口 `/api/llm/v1/chat/completions`(非流式 JSON + 流式 SSE 透传,不做服务端聚合缓冲);Django 页面、EdgeOne 外部前端、小程序共用同一入口。demo 内部调用一律走 `llm_gateway.client.stream_chat_completions`。
- Token 前缀 `sk-anth-`,DB 只存 SHA-256 hash,明文仅创建时显示一次;绑定 Project、可配 RPM 限额、可吊销、可设有效期。鉴权失败返回 OpenAI 错误格式的 401。
- 限流用 DB 计数窗(每 token × 分钟窗口原子自增,不引 Redis);超限 429 且不触上游。重试在 httpx 层手写小循环(网络错误/5xx 才重试,4xx 不重试),不引 tenacity。上游 provider:env 设 `LLM_<NAME>_API_KEY` 即启用,项目 ↔ provider/model 绑定在 admin 配置。
- 上游 provider 的 API key 只从 env 注入;任何响应不得包含上游 key。Anthropic 原生 adapter 已裁剪,首个需要它的投标出现时开独立变更。

## 技术选型(勿随意替换)

- **依赖管理用 uv(2026-11-29 起)**:`pyproject.toml` + `uv.lock` + `.python-version`(3.12 对齐生产),本地一律 `uv run manage.py ...`;增删依赖用 `uv add/remove`,升级用 `uv lock --upgrade`,提交时带上 `uv.lock`;Docker 构建走 `uv sync --frozen`(builder 阶段)。不要再生成 requirements.txt 或裸 pip 安装。
- 数据库:**SQLite 先行**(单容器部署,文件在 `./data/` bind mount;`DATABASE_URL=sqlite:////app/data/db.sqlite3`,并发写靠 20s lock timeout 扛)。Postgres + Redis 迁移后续再议(git 历史保留 postgres+caddy 栈);迁移时 DATABASE_URL 换 postgres:// 即可,代码无需改动。
- 缓存:进程内 LocMem(`CACHES` 已配置,`CACHE_BACKEND` env 可换);不引 Redis,直到真的需要跨进程缓存。
- whitenoise 静态文件;django-unfold(admin 主题);django-cors-headers(env 白名单,放行 `Authorization`);gunicorn(gthread,2 workers × 4 threads)直出 **7991** 端口,TLS 由 EdgeOne/前置网关终结;部署 = 单容器 Docker Compose(`restart: always`)。
- 依赖面刻意收窄:不引 LiteLLM、tenacity、Redis、前端构建链;新依赖需有 design.md 级别的理由。

## 验证命令

- `uv run manage.py check`、`uv run manage.py migrate`(开发 SQLite)、`uv run manage.py test`
- 部署:`./deploy.sh`(pull → build → test → up → :7991 健康检查);`docker compose config` 校验;`curl http://localhost:7991/healthz/` 应 200
- 日常再部署即 `./deploy.sh`(**测试失败不 up**,脚本内置)
- SQLite 每日备份 `scripts/backup_db.sh`(sqlite3 backup API 一致性快照,cron 行见 docs/deployment.md);上线后做一次恢复演练
- 涉及并发写(DB 是单写者)的行为变化必须用 compose 栈端到端冒烟,不只依赖 SQLite 开发测试。

## OpenSpec 约定

- `openspec/config.yaml` schema: `spec-driven`;主 specs 在 `openspec/specs/`,活动变更在 `openspec/changes/`,已完成归档在 `openspec/changes/archive/`。
- OpenSpec artifacts 用中文撰写(与现有 artifacts 一致)。
- 归档前需确认 4 个 capability(project-gallery、project-access、demo-integration、llm-gateway)的全部场景均有测试或人工验证记录。
