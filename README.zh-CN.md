# Anthology

[![CI](https://github.com/liaozd/anthology/actions/workflows/ci.yml/badge.svg)](https://github.com/liaozd/anthology/actions/workflows/ci.yml)

> **本项目主要是我的 Demo 作品集**:接投标 / 外包项目时,每个项目的可运行演示都会作为一个独立 Django app 接入这里(`demos/`),由 Gallery 首页统一展示,客户凭发放的账号在线体验。仓库其余部分(Gallery / 访问控制 / LLM 网关 / 部署链路)是为快速承载新 demo 搭的可复用底座。

**线上地址**:[anthology.lumiq.top](https://anthology.lumiq.top) · [English](README.md)

## 已收录 demos

| Demo | 说明 |
|---|---|
| [VosynVerse](https://anthology.lumiq.top/demos/vosynverse/) | 多语言媒体平台 MVP(投标 demo) |
| [hello-llm](https://anthology.lumiq.top/demos/hello-llm/) | 平台接入模板:权限 + 网关聊天示例 |

## 平台形态

- Django 单体 + templates,无前端构建链,单 VPS Docker Compose 部署
- 统一 OpenAI 兼容 LLM 网关:按项目 token、限流、用量记录、上游路由
- 项目三档可见性(`public` / `authenticated` / `restricted`),账号由 admin 发放
- 展示层双语(English / 简体中文):平台外壳 + 项目卡片与案例内容,cookie 记忆 + 显式切换;同一页面单一 URL,SEO 元数据与 API 保持英文

## 文档(渐进式披露)

| 主题 | 文档 |
|---|---|
| 本地开发(uv) | [docs/development.md](docs/development.md) |
| 部署与运维(首次部署 / 日常再部署 / 备份恢复 / 路径挂载外部应用 / 故障排查) | [docs/deployment.md](docs/deployment.md) |
| 新增投标 demo / 外部项目(独立仓库与部署、路径挂载 + 统一登录)接入 | [docs/demo-onboarding.md](docs/demo-onboarding.md) |
| LLM 网关(token / 限流 / 用量) | [docs/gateway.md](docs/gateway.md) |

架构决策与设计细节:`openspec/changes/anthology-mvp-foundation/design.md`(D1–D8)。
