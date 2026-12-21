# showcase-pages Specification

## Purpose

让客户与搜索引擎"看见"每个 demo 的价值:结构化案例叙事页(问题→方案→技术栈→成果)+ 站点级发现层(sitemap/robots/社交卡片元数据)。

## Requirements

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

### Requirement: 站点图标

站点提供品牌 favicon,浏览器标签页与书签可识别。

#### Scenario: favicon 可访问

- **WHEN** GET `/favicon.ico`
- **THEN** 返回 200 图标响应,且全站页面 head 存在指向该图标的 `link rel="icon"` 标签

### Requirement: 分享卡片增强

在 OG 之外提供 Twitter/Slack 等渠道的卡片元数据,与 OG 同源。

#### Scenario: twitter 卡片

- **WHEN** 抓取首页或案例页的 HTML head
- **THEN** 存在 `twitter:card`,且 `twitter:title`/`twitter:description`/`twitter:image` 与对应 OG 标签同源一致

### Requirement: 规范链接

每个公开页面声明 canonical,指向规范 origin 下的自身规范 URL,避免多入口(裸 IP/域名)争抢收录。

#### Scenario: canonical 指向规范 origin

- **WHEN** 配置 env `CANONICAL_ORIGIN=https://anthology.lumiq.top` 后访问任意公开页面
- **THEN** head 的 `link rel="canonical"` 指向该 origin 下的页面路径

#### Scenario: 未配置时回退

- **WHEN** 未设置 `CANONICAL_ORIGIN`
- **THEN** canonical 回退为当前请求 host 下的页面路径

### Requirement: 页面语言标记

全站客户可见内容为英文,页面语言标记与内容一致。

#### Scenario: html lang 修正

- **WHEN** 抓取任意平台页面
- **THEN** `<html lang="en">`;页面中若存在非英文内容块,其元素标注对应的 `lang`

### Requirement: 案例页结构化数据

案例页嵌机器可读的 JSON-LD 结构化数据。

#### Scenario: 结构化数据可解析

- **WHEN** 抓取案例页
- **THEN** 存在可解析的 JSON-LD(`SoftwareApplication` 或 `CreativeWork`),`name`/`description`/`url` 等字段取自该 demo 的案例元数据

### Requirement: ICP 备案号展示

全站 footer 展示 `lumiq.top` 的 ICP 备案号,并链接到工信部备案查询系统。

#### Scenario: footer 展示备案号

- **WHEN** 配置 `ICP_FILING_NUMBER` 后抓取任意平台页面
- **THEN** footer 包含该备案号,以及指向 `https://beian.miit.gov.cn/` 的链接

#### Scenario: 未配置备案号

- **WHEN** 未配置 `ICP_FILING_NUMBER`
- **THEN** footer 不渲染空链接或占位文案
