# Anthology

[![CI](https://github.com/liaozd/anthology/actions/workflows/ci.yml/badge.svg)](https://github.com/liaozd/anthology/actions/workflows/ci.yml)

> **This repository is primarily my demo portfolio.** Every client bid / freelance project ships with a runnable demo, integrated here as an independent Django app under `demos/` and showcased on the Gallery page. The rest of the codebase — gallery, access control, LLM gateway, deployment — is a reusable foundation for hosting new demos quickly.

**Live:** [anthology.lumiq.top](https://anthology.lumiq.top) · [中文说明](README.zh-CN.md)

## Demos

| Demo | Description |
|---|---|
| [VosynVerse](https://anthology.lumiq.top/demos/vosynverse/) | Multilingual media platform MVP (bid demo) |
| [hello-llm](https://anthology.lumiq.top/demos/hello-llm/) | Platform integration template: access control + gateway-backed chat |

## What's inside

- Django monolith with templates (no frontend build chain), single-VPS Docker Compose deployment
- OpenAI-compatible LLM gateway: per-project tokens, rate limiting, usage records, upstream routing
- Three-tier project visibility (`public` / `authenticated` / `restricted`) with admin-issued accounts
- Bilingual display layer (English / 简体中文) for the platform shell and case content, cookie-selected with an explicit switcher — one URL per page, English SEO metadata and API

## Documentation

| Topic | Doc |
|---|---|
| Local development (uv) | [docs/development.md](docs/development.md) |
| Deployment & ops runbook (first deploy, redeploys, backup/restore, path-mounting external apps, troubleshooting) | [docs/deployment.md](docs/deployment.md) |
| Adding a demo or an external project (own repo/deployment, path-mounted behind the platform login) | [docs/demo-onboarding.md](docs/demo-onboarding.md) |
| LLM gateway (tokens, rate limiting, usage) | [docs/gateway.md](docs/gateway.md) |

Architecture decisions & design notes: `openspec/changes/anthology-mvp-foundation/design.md` (D1–D8).
