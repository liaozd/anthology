# Design

## Context

全新仓库,无既有代码。平台目标域名 `anthology.lumiq.top`;核心诉求是"快速开发和启动":投标期间新 demo 的接入成本必须是小时级。前端主体走 Django templates,但存在三类调用方:Django 内模板页面、EdgeOne 部署的独立 React/Vue 前端、未来的小程序——它们共享同一套认证与 LLM 网关。约束为单人开发、单机部署、成本敏感。

## Goals / Non-Goals

**Goals:**

- 单个 Django 单体覆盖全部能力:模板页面 + API + admin 配置,一个容器可部署。
- 新增一个投标 demo 的动作标准化:建一个 app、写元数据、挂 URL、(可选)admin 调权限。
- LLM 网关成为可复用资产:任何调用方(同源页面、EdgeOne 前端、小程序)以 OpenAI 兼容协议 + 项目 token 调用,上游 key 不出平台。
- 部署链路一条命令可复现(Docker Compose + Caddy 自动 HTTPS)。
- 全站统一深色科技感视觉主题,移动端优先(客户常在手机上点开投标消息里的链接)。

**Non-Goals:**

- 用户注册、magic link、OAuth(本期仅 admin 发号)。
- 小程序原生对接实现(本期只保证 API 侧兼容,不做小程序端代码)。
- 多实例扩容、独立计费/报表系统(用量记录先做最小可用)。
- Agent harness(工具编排、prompt 模板管理)——本期网关只承担"代理转发 + 防护",编排层留作后续变更;网关接口设计预留该扩展位。

## Decisions

### D1:Django 单体 + 每个投标 demo 一个 app(放 `demos/` 包)

- 平台代码:`gallery`(首页 + Project 模型)、`llm_gateway`、`demos/` 下各 demo app(首个为 `demos/hello_llm` 示例)。
- 为什么不用前后端分离主站:模板开发最快、SEO/首屏简单、单人维护成本最低;React/Vue demo 通过 API + iframe 接入,不改变主体架构。
- 替代方案:Next.js 等同构框架(构建链重、非必要)、多服务拆分(运维成本翻倍,投标节奏下不值得)。

### D2:元数据"代码声明 + DB 覆盖"

- 每个 demo app 提供 `anthology_meta.py`(slug、标题、简介、tags、url 前缀);`gallery` 在启动时/`manage.py sync_projects` 时将声明 upsert 进 `Project` 表。
- `Project` 表持有 admin 可运营的字段:visibility(`public`/`authenticated`/`restricted`)、restricted 授权 users/groups、is_active。title/summary/tags 以代码声明为准,visibility/授权以 DB 为准——代码管"是什么",admin 管"谁能看"。
- 替代方案:纯 DB 配置(admin 建项目,需与 app 双处维护 slug,易错)、纯代码配置(客户授权无法运营化)。

### D3:认证与权限执行

- Django 内置 `django.contrib.auth` + 会话;登录页为 auth views + 自定义模板;不注册。
- 可见性判定收敛为一个工具函数/decorator(`project_access_required(slug)`):`public` 放行;`authenticated` 要求登录;`restricted` 要求登录且在授权 users/groups 中。demo 的页面与数据 API 一律经过它,不重复造权限逻辑。
- 无权限的拒绝:未登录 → `login_required` 式重定向(登录后回跳);已登录无权限 → 404(不泄露存在性)。
- 账号有效期:`User` 增加可空 `valid_until`,admin 发放时按需填(如 14–30 天);登录校验与请求期会话校验均检查,过期账号无法登录、既有会话按匿名处理——把"记得吊销"从人的纪律变成系统默认。

### D4:数据库用 Postgres(开发可用 SQLite 切换)

- 网关的限流计数与用量记录需要并发写;SQLite 写锁在并发下会抖动。Docker Compose 反正要起服务栈,Postgres 一个容器的增量成本可接受。
- 限流不引入 Redis:按"每 token × 时间窗"的 DB 计数行(upsert 原子自增)实现,单机量级足够;未来多实例时再迁 Redis。
- 替代方案:全 SQLite(最省,但限流并发是隐患)、DB + Redis(多一个组件,MVP 不需要)。

### D5:LLM 网关为 Django 内自建 app,入站统一 OpenAI 兼容协议

- `llm_gateway` 暴露 `/api/llm/v1/chat/completions`(流式/非流式),标准 OpenAI SDK 指过来即可用;同源页面、EdgeOne 前端、小程序走同一入口。
- 出站按 adapter 抽象:`OpenAICompatibleUpstream` 覆盖 OpenAI/DeepSeek/Qwen/Kimi/GLM 等绝大多数上游;Anthropic 原生协议作为第二个 adapter(独立任务,视首个投标 demo 需求决定做或不做)。
- 为什么不用 LiteLLM 独立进程:多一个部署组件、token/限流要与 Django 用户体系打通(胶水代码),而自建核心转发逻辑量级很小(httpx 流式透传);替代方案"仅内部 SDK"则 EdgeOne/小程序无法用,与目标冲突。
- 上游 provider(`base_url`、key 来源)在 settings/env 配置;项目 ↔ provider/model 的绑定关系在 DB(admin 可改)。

### D6:token 与限流、重试

- `ApiToken`:前缀 `sk-anth-` + 随机串,DB 只存 SHA-256 hash(创建时明文仅显示一次);绑定 Project、可配置 RPM 限额、可吊销、可空 `valid_until`(到期等同吊销)。
- 鉴权:`Authorization: Bearer` → hash 查找 → 绑定项目。
- 限流:DB 计数窗(见 D4),超限返回 429(OpenAI 错误格式),不触上游。
- 重试:在 httpx 调用层手写小循环(可配置次数 + 指数退避),仅对网络错误/5xx 重试,4xx 不重试;不引入 tenacity 等额外依赖。
- 用量:每次调用落一条记录(project/token、model、prompt/completion tokens、耗时、状态),admin 列表 + 按项目聚合。

### D7:静态文件与部署

- 静态文件用 whitenoise(不引入单独静态服务);模板即页面。
- `Dockerfile`(python-slim 多阶段)+ `docker-compose.yml`(web + postgres + caddy)+ `Caddyfile`:`anthology.lumiq.top` 自动 HTTPS 反代 gunicorn。
- CORS:仅对配置在环境变量中的外部来源(EdgeOne 前端域名)放行 `Authorization` 头;用 django-cors-headers(成熟且几行配置)。
- 生产安全默认:`DEBUG=False`、`ALLOWED_HOSTS`、CSRF/HTTPS 由 Caddy 终结、上游 key 全部 env 注入、`X-Frame-Options` 允许同源 iframe(嵌入宿主页在平台自身域内)。

### D8:视觉主题——深色科技感,本地 vendor,无构建链

- 基座 Bootstrap 5.3(内置 dark 主题)本地 vendor 进 `static/vendor/`,叠加自定义 `theme.css`(CSS 变量覆盖:渐变强调色、卡片 hover 反馈、等宽字体点缀)做出科技感;全部静态资源同源,运行时不依赖外部 CDN(国内访问与可用性);移动端优先适配。
- 为什么不是 Tailwind:Play CDN 不适合生产,CLI/构建版违背"无前端构建链"约束;为什么不是手写全套:单人设计产量低,Bootstrap 的表单/导航/响应式栅格打底更稳。
- demo 默认继承 `base.html` 即得统一观感,零自有 CSS 也可用;特殊视觉的 demo(iframe 外部应用)可自带样式。
- hello_llm 的聊天面板做成 `common` 的可复用 include(原生 fetch 流式渲染,含加载/错误/限流提示,无构建链):同时充当端到端验证床、接入模板与后续 demo 的质量地板——精选投标节奏下每个 demo 都是给客户看的作品,值得统一的质感下限。
- admin 采用 django-unfold 现代主题(可裁剪任务):admin 是日常运营面(发号/权限/token/用量),一个 pip 依赖、无构建;备选 jazzmin,若与当前 Django 版本冲突则退回默认 admin。

## Risks / Trade-offs

- [DB 计数限流在突发高并发下的行竞争] → 单机投标演示量级足够;限流表按"token×窗口"一行一更新,冲突面小;迁 Redis 已列为演进路径而非本期任务。
- [LLM 上游响应慢/长流式] → gunicorn/Caddy 超时按 LLM 场景调大;流式透传不做服务端聚合缓冲。
- [demo app 之间隐式耦合] → 强制约定:demo 只允许依赖平台提供的 `common`(权限工具、meta 注册)与 `llm_gateway` client,禁止互相 import;`hello_llm` 示例即模板。
- [token 泄露] → hash 存储、吊销能力、RPM 限流兜底、用量记录可发现异常。
- [SQLite 开发环境与 Postgres 生产行为差异] → CI/上线前用 compose 栈做一次端到端验证,不只依赖 SQLite 开发测试。
- [外部 CDN 不可用导致全站裸样式] → 样式与脚本全部本地 vendor,同源加载(见 D8)。
- [新 demo 上线弄挂既有 demo(共享单进程)] → 部署流程强制先跑全量测试(README 固化),demo 隔离测试兜底;回滚 = 上一镜像 tag。
- [VPS 数据丢失] → Postgres 数据卷独立于 web 容器,每日 pg_dump cron 备份,compose 各服务 `restart: always`。

## Migration Plan

全新项目,无数据迁移负担。首次上线步骤(写入 tasks 并最终沉淀为 README):

1. VPS 装 Docker → clone 仓库 → 配置 `.env`(SECRET_KEY、上游 provider keys、CORS 来源)→ `docker compose up -d` → `createsuperuser`。
2. admin 中验证 `Project` 元数据已同步、创建首个 `ApiToken`。
3. DNS `anthology.lumiq.top` → VPS IP,Caddy 自动签发证书;冒烟:Gallery 首页、登录、hello_llm 经网关调用。
4. 回滚:`docker compose down` + 恢复上一镜像 tag;数据卷(Postgres)独立于 web 容器,升级不动卷。

日常再部署(周频、手动):ssh → git pull → `docker compose build` → 容器内 `manage.py test` 全量通过 → `docker compose up -d`(仅替换 web 容器);测试失败则不 up,线上不受影响。

## Open Questions

- EdgeOne 侧首个前端项目的具体域名与跳转方式——接入时在 env 的 CORS 白名单里加一行即可,不影响本期设计与任务。
- Anthropic 原生 adapter 是否进入本期实现范围——取决于首个投标 demo 的上游选择;任务表中作为独立可裁剪任务列出。
