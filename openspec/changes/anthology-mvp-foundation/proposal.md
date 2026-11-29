# Proposal

## Why

在 Upwork/电鸭 等平台投标时,需要一个能快速给客户展示"我做过什么"的站点(anthology.lumiq.top):以 Gallery 方式汇总各投标演示项目,并沉淀一个可复用的统一 LLM/agent 网关,使每个新 demo 的接入与启动成本降到最低。当前仓库为空,需要一次性搭起这个可持续复用的 MVP 骨架。

## What Changes

- 新建 Django 项目(Django templates 为主,单体应用),域名 `anthology.lumiq.top`。
- **Gallery 首页**:卡片式展示所有已接入的演示项目(名称、简介、标签、入口链接)。
- **账号与访问控制**:前期不做注册,账号由 Django admin 创建后发放;项目可见性分三档——`public`(匿名可访问)、`authenticated`(登录可见)、`restricted`(仅授权用户可见);受限项目在 Gallery 中对无权限用户完全隐藏,直链访问同样强制执行;可见性全部通过 Django admin 配置;账号支持设置有效期,到期自动失效。
- **统一视觉主题**:全站(登录页/Gallery/演示项目宿主页)统一的深色科技感视觉主题;静态资源本地 vendor、无前端构建链、不依赖外部 CDN;移动端优先适配,演示项目默认继承平台主题。
- **演示项目接入规范**:每个投标 demo 对应一个独立 Django app,按 URL 前缀挂载;声明元数据后自动出现在 Gallery;外部前端(EdgeOne 部署的 React/Vue)与小程序通过网关 API 调用,特殊技术栈可用 iframe 嵌入。
- **统一 LLM 网关**:OpenAI 兼容的 `/api/llm/v1/*` 入口;按项目发放 API token;内置限流、重试、上游 provider(OpenAI/DeepSeek/Anthropic 等)可切换、用量记录;作为近期热门的 agent 网关能力的公用抽象。
- **部署**:单 VPS + Docker Compose(Django + 数据库 + Caddy 自动 HTTPS),最简部署流程;README 覆盖首次上线与日常再部署(再部署前先跑测试);数据库每日备份与容器自动重启兜底;EdgeOne 侧前端跨域调用网关需 CORS 支持。
- 一个最小示例 demo app,端到端验证"接入 → Gallery 展示 → 权限 → LLM 网关调用"整条链路。

## Capabilities

### New Capabilities

- `project-gallery`: Gallery 首页的展示行为——按可见性过滤的演示项目卡片列表、项目元数据展示、入口链接。
- `project-access`: 登录与访问控制——登录(无注册)、账号发放流程、项目可见性模型与 admin 配置、Gallery 过滤与直链强制执行。
- `demo-integration`: 演示项目接入平台的规范——Django app 划分、URL 前缀挂载、元数据注册进 Gallery、外部前端 API 调用与 iframe 嵌入约定。
- `llm-gateway`: 统一 LLM/agent 网关——OpenAI 兼容入口、按项目 token 鉴权、限流、重试、上游 provider 路由、用量记录。

### Modified Capabilities

(无——全新项目,不存在既有 specs。)

## Impact

- **代码**:全新代码库。新增 Django project 及 apps:`gallery`、`llm_gateway`、示例 demo app;每个后续投标 demo 各为一个 app。
- **依赖**:Django、httpx(上游 LLM 调用,含重试)、gunicorn、Docker/Caddy;CSS 本地 vendor(Bootstrap 5.3 dark + 自定义主题层,无构建链);admin 主题 django-unfold(可裁剪);数据库选型(Postgres 或 SQLite)在设计文档确定。
- **对外接口**:`/api/llm/v1/*`(OpenAI 兼容,按项目 token 鉴权);各 demo 的 URL 前缀路由;管理后台 `/admin/`。
- **运维**:`anthology.lumiq.top` DNS 解析至 VPS;EdgeOne 前端跨域调用网关需 CORS 配置;上游 LLM provider 的 API key 以环境变量注入。
- **后续(非本期)**:小程序对接、magic link 登录、按项目计费/统计报表、多实例扩容、CI/CD 自动化与 demo 脚手架命令(周频手动部署节奏下暂缓;重启信号:单次手动部署超过 15 分钟,或新 demo 复制开始成为体力活)。
