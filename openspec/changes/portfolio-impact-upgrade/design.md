# Design

## Context

平台已是完整的可部署单体(124 测试,单容器 SQLite,`deploy.sh`/`deploy_remote.sh` 双部署路径),可见性判定收敛在 `common/permissions.py`,demo 元数据经 `anthology_meta.py` 声明、`sync_projects` upsert 进 `gallery.Project`。当前仅有的 API 是 LLM 网关 `/api/llm/v1/*`;页面全部模板直出;无 CI;线上裸 `IP:7991` 纯 http(SESSION_COOKIE_SECURE=0)。动机与范围见 proposal.md — Why。

## Goals / Non-Goals

**Goals:**

- 公开 API 成为平台正式对外接口:契约自动生成、行为与契约一致、可见性语义与站点完全同源。
- 案例内容沿用"代码声明"哲学,随 demo app 一起版本化,零 admin 配置成本。
- SEO/发现层零新依赖,复用 Django 内建能力。
- CI 只做质量门(不碰部署),徽章双语言 README 可见。

**Non-Goals:**

- 认证/写路径 API(公开 API 只读;鉴权写接口等真实需求出现再议)。
- EdgeOne SPA demo 的前端实现(记入开放式问题,本期只把对接面 API 备好)。
- Postgres/Redis 迁移、magic link、计费报表、小程序、Anthropic adapter(维持 MVP proposal 既定后续清单)。
- 多语言页面内容(i18n 框架本期不引入)。

## Decisions

### D1:API 路线 = DRF + drf-spectacular,新建轻量 `api` app

- 新依赖仅 `djangorestframework` + `drf-spectacular` 两个。理由:(a) 求职/投标受众对 DRF 语境(serializer、versioning、viewset)一眼识别,自研 JSON 层无此信号;(b) schema 由代码生成,杜绝手维护 OpenAPI 与实现漂移;(c) 只读接口不需要认证/权限类扩展依赖,不引 SimpleJWT、django-filter 等。
- 放置:新建 `api` app 挂 `/api/v1/`;只依赖 `gallery`/`common` 的模型与注册表,**不 import 任何 demos**(遵守 demo 隔离铁律,demos 对 API 不可见即天然合规)。
- 渲染器仅 JSONRenderer(禁 browsable API——交互体验由 `/api/docs/` Swagger UI 承担,收敛攻击面与模板渲染面)。
- 替代方案:手写 JSON 视图 + 手维护 YAML(零依赖叙事更硬,但契约漂移风险与弱求职信号被否决);FastAPI 独立服务(破坏单体部署叙事,否决)。

### D2:公开 API 的可见性语义 = 与站点同源,单一事实源

- API 输出仅 `visibility=public 且 is_active` 的项目;详情对非公开 slug 一律 404 不区分原因,复用平台"不泄露存在性"约定,不在 API 层重写权限逻辑。
- 数据来源:`gallery.Project`(代码声明字段)+ 案例元数据(见 D3);API 不直接读 demo app。
- 版本化用 URL 版本(`/api/v1/`):可链接、可缓存、面向集成方直白;破坏性变更走 `/api/v2/` 并保留 v1 过渡期。

### D3:案例内容 = `anthology_meta.py` 声明协议扩展

- `DemoMeta` 增加可选 `case_study` 结构(problem / solution / stack / results / og_image 可选字段);`sync_projects` upsert 时随代码声明写入 Project(与 title/summary/tags 同语义:**代码管"是什么"**);未声明 → 无案例页、无卡片入口。
- 案例内容是代码资产,admin 不提供编辑入口(DB 不加运营字段);截图/预览图作为 demo app 的 static 资产,meta 声明其路径。
- 替代方案:DB 模型存案例(admin 可运营,但案例叙事是开发者写作,放 DB 双处维护且无版本化价值)。

### D4:SEO/发现层 = Django 内建,零新依赖

- sitemap 用 `django.contrib.sitemaps`;robots.txt 用模板视图;meta/OG 走 `base.html` 新增 `{% block meta %}` + 各页覆写。
- og_image 缺省回退站点级默认图,避免每个 demo 被截图资产卡住。

### D5:CI = GitHub Actions 单 workflow,纯质量门

- `ubuntu-latest` + astral-sh/setup-uv + `uv sync --frozen` + `manage.py check` + `manage.py test`;SQLite 测试运行器,无任何外部服务;badge 加进两份 README。
- 重启"暂缓 CI/CD"的理由:原暂缓针对的是部署自动化(CD)与脚手架;本 change 的 CI 是纯质量门,零部署环节、零成本、且是求职信号的核心件。CD 仍暂缓。
- 触发:push 到 main + 全部 PR;失败即红即阻塞合并信号。

### D6:HTTPS 为运维 checklist,不新增代码能力

- 推荐路径:EdgeOne 前置(域名已在生态内)→ 回源 VPS:7991;备选服务器 Caddy 容器。DNS 解析 + 证书自动签发。
- 配套 env 调整(已有开关,无需改代码):`CSRF_TRUSTED_ORIGINS=https://anthology.lumiq.top`、**删除 `SESSION_COOKIE_SECURE=0`**(恢复 Secure cookie)、`ALLOWED_HOSTS` 已含域名、CORS 白名单按需加外部前端域。
- 纳入 tasks 作为运维 checklist,完成以 `https://anthology.lumiq.top/healthz/` 200 为验收。

### D7:SEO 打磨与语言边界(2026-11-30 探索确认)

- 修复组(标签级,零新依赖):favicon(实体图标 + `/favicon.ico` 路由 + 全站 head link)、`twitter:card`(与 OG 同源数据)、canonical(新增 `CANONICAL_ORIGIN` env 指向规范 origin,缺省回退当前请求 host;HTTPS 域名落地后设为 `https://anthology.lumiq.top`,避免裸 IP 与域名双 URL 抢收录)、`<html lang>` 修正为 `en`(全站文案已是英文)、案例页嵌 JSON-LD(`SoftwareApplication`,字段取自案例元数据)。
- **语言边界(解决原开放问题)**:双语止于仓库最外层 README(`README.md` / `README.zh-CN.md`,已对齐);站点与全部项目内容(demo 页、案例页)纯英文——不做 per-project 双语、不引入 Django i18n、无 hreflang 矩阵。中文受众场景出现时再议(轻量方案:首页 hero 加 `lang="zh-hans"` 中文简介块,不动 URL 结构)。
- 替代方案:site 级 `/zh/` URL + hreflang(为 4 页站点引入整套 i18n 机制,否决);中文内容对爬虫不可见的取舍已被接受(单语言单 URL)。

## Risks / Trade-offs

- [DRF 引入攻击面与体积] → 只读 + 显式 405 + JSON-only renderer + 关闭 browsable;依赖锁定在 uv.lock,无传递性重型扩展。
- [案例页/sitemap 对非公开项目泄露存在性] → 可见性矩阵进测试(匿名/登录无权/登录有权 × public/authenticated/restricted × 案例页/sitemap/API 列表/API 详情),沿用 MVP 的 404 约定。
- [OG 截图资产没人维护] → og_image 可选 + 站点默认图回退;案例页不因缺图不可发布。
- [CI 依赖 GitHub 免费额度] → public 仓库免费且充裕;workflow 控制在 10 分钟内,失败信号直达 PR。
- [HTTPS 迁移瞬间登录态失效] → Secure cookie 开关注销导致旧会话失效,属一次性可接受;checklist 安排在低峰执行。

## Open Questions

- EdgeOne 侧首个 SPA 前端(调用 `/api/v1/` + 网关)是否作为下一个独立 change——待首个有真实前端的投标确定后启动。
- ~~案例页是否需要多语言~~ → 已解决:见 D7 语言边界(2026-11-30)——双语止于 README,项目内容纯英文。
- `api` app 与 `gallery` 的边界(直接读模型 vs 经 serializer 解耦)在实现时按 DRF 惯例落地,不构成行为差异。
