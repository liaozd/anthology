# Spec Delta — showcase-pages

## Purpose

让客户与搜索引擎"看见"每个 demo 的价值:结构化案例叙事页(问题→方案→技术栈→成果)+ 站点级发现层(sitemap/robots/社交卡片元数据)。

## ADDED Requirements

### Requirement: 案例页

每个声明了案例内容的 demo 在 `/cases/<slug>/` 提供案例页,包含问题、方案、技术栈、成果(截图或指标)与 demo 入口链接。

#### Scenario: 公开案例页匿名可访问
- **WHEN** 对应项目可见性为 public
- **THEN** 匿名 GET 返回 200,案例内容完整渲染

#### Scenario: 可见性约束与未声明
- **WHEN** 项目为 `authenticated`/`restricted`(未登录 → 重定向登录页、无权 → 404),或项目未声明案例内容
- **THEN** 按平台可见性规则响应;未声明案例内容的项目其 `/cases/<slug>/` 返回 404

### Requirement: sitemap

`/sitemap.xml` 列出全部对外可发现的公开页面:首页、public 案例页、public demo 页。

#### Scenario: 非公开页面不出现在 sitemap
- **WHEN** 项目可见性非 public(或已停用)
- **THEN** 其案例页与 demo URL 不出现在 sitemap 中(不泄露存在性)

### Requirement: robots.txt

`/robots.txt` 允许抓取公开页面,禁止抓取管理面与内部 API,并声明 sitemap 位置。

#### Scenario: robots 内容
- **WHEN** GET `/robots.txt`
- **THEN** Disallow 覆盖 `/admin/`、`/accounts/` 与网关 API 前缀,且包含指向 `/sitemap.xml` 的 `Sitemap:` 行

### Requirement: 社交卡片元数据

首页与案例页携带完整的页面级 meta 与 Open Graph 标签(标题、描述、预览图)。

#### Scenario: 分享预览可渲染
- **WHEN** 抓取案例页或首页的 HTML head
- **THEN** 存在 `og:title`/`og:description`/`og:image` 与 `title`/`description`,内容取自该 demo 的案例元数据(而非占位文案)
