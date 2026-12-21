# Proposal

## Why

平台作为投标/求职作品集,当前状态是"能跑、能看",但对外信号不足:除 LLM 网关外没有任何公开 API(EdgeOne 外部前端无对接面,API 工程能力不可见),demo 没有案例叙事(客户看到的只是一个能点的页面),仓库没有 CI 徽章(工程严谨性不可见),线上还是裸 `IP:7991` 纯 http(信任感弱)。补齐这四件事,把"可运行的 demo"升级为"可评估的工程作品",直接服务投标转化与求职评估两个场景。

> 范围说明(用户未答复范围问卷,按"尽可能多提升成功率"采用推荐组合):REST API 走 **DRF + drf-spectacular** 路线;域名 HTTPS 以运维 checklist 纳入;全站 ICP 备案号展示作为合规 requirement 新增。可在审阅时裁剪。

## What Changes

- **公开 REST API**:版本化只读接口 `/api/v1/`(项目列表/详情、demo 公开数据),DRF 实现,drf-spectacular 自动生成 OpenAPI schema,`/api/schema.yaml` + Swagger UI 文档页;为 EdgeOne 外部前端与小程序提供正式对接面。
- **案例页(case study)**:每个 demo 一页结构化案例叙事(问题 → 方案 → 技术栈 → 成果/截图),Gallery 卡片对有案例页的 demo 增加入口链接。
- **SEO 与发现层**:`sitemap.xml`、`robots.txt`、页面级 meta/OG 卡片(标题/描述/预览图),首屏观感与搜索引擎可发现性;SEO 打磨组——favicon、`twitter:card`、canonical(`CANONICAL_ORIGIN`)、`html lang` 修正、案例页 JSON-LD。语言边界确认(2026-11-30):双语止于仓库 README,站点与项目内容纯英文,不做 i18n。
- **CI**:GitHub Actions 在 push/PR 上跑 `manage.py check` + 全量测试(uv 工作流),README 加绿色徽章;重启此前"暂缓 CI/CD"的决定并记录理由。
- **域名 HTTPS 与部署脚本(运维)**:腾讯云 ECS + 宿主 nginx/certbot + DNS + `CSRF_TRUSTED_ORIGINS`/cookie 安全开关调整;部署脚本从本机 rsync 改为服务器 git clone 后手动执行 `deploy.sh`,删除 `deploy_remote.sh`。全站 footer 展示 ICP 备案号并链接 MIIT。

## Capabilities

### New Capabilities

- `public-api`: 版本化只读公开 API —— `/api/v1/` 端点族、分页/序列化、只读权限、OpenAPI schema 与交互式文档页、错误格式约定。
- `showcase-pages`: 对外展示与发现层 —— demo 案例页、sitemap/robots、meta/OG 卡片、全站 ICP 备案号展示。
- `ci-pipeline`: CI 质量门 —— push/PR 触发的 check+test 工作流、徽章与失败信号。

### Modified Capabilities

- `project-gallery`: Gallery 卡片行为变化 —— 有案例页的 demo 卡片新增 "Case study" 入口链接(无案例页的 demo 行为不变)。

## Impact

- **代码**:新增 `api` app(或 `gallery/api.py` 归位,design 定);案例页模板与 `Project.case_study` 结构化字段(meta 声明扩展);`sitemap.py`/`robots.txt`;全站 footer 的 ICP 备案号展示;`.github/workflows/ci.yml`;README 两份语言版加徽章。部署脚本调整见运维项。`llm_gateway` 不动。
- **依赖**:新增 `djangorestframework`、`drf-spectacular`(design.md 给出理由与裁剪边界——仅依赖这两个,不引 SimpleJWT 等)。
- **对外接口**:新增 `/api/v1/*`(只读)、`/api/schema.yaml`、`/api/docs/`、`/sitemap.xml`、`/robots.txt`、`/cases/<slug>/`;既有 `/api/llm/v1/*` 行为不变。
- **运维**:腾讯云 ECS 宿主 nginx + certbot 接入 checklist(DNS + env 调整);服务器保留 git 仓库,手动执行 `deploy.sh`(pull → backup → build → test → up → health),删除 rsync 版 `deploy_remote.sh`;CI 需仓库 Actions 权限开启。
- **后续/开放式问题**(本期不做,仅记录):EdgeOne SPA demo(真实外部前端打通 CORS 链路)、Anthropic 原生 adapter、Postgres/Redis 迁移、magic link、按项目计费/统计报表、小程序对接。
