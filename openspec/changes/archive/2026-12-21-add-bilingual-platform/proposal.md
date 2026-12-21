# Proposal

## Why

平台当前面向 Upwork 英语客户,站点与项目内容全部英文;中文访客、招聘者或合作方只能读 README,无法自然理解 Gallery 卡片与案例页的核心价值。此前 `portfolio-impact-upgrade` D7 明确推迟 i18n,但现在范围已经收敛为“平台外壳 + Gallery/Case 展示内容”的双语能力,而不是逐个 demo 内部全面本地化,因此值得单独开一个 change。

## What Changes

- **语言偏好**:默认英文;首次访问可根据浏览器 `Accept-Language` 猜测,但页面提供显式 `EN / 中文` 切换,选择写入 cookie 后优先于浏览器猜测。
- **平台 UI 外壳双语**:导航、登录/退出、Gallery 空状态、卡片动作、案例页小节标题、聊天面板等固定平台文案接入 Django gettext。
- **项目展示内容双语**:`DemoMeta` / `ExternalProjectMeta` / `CaseStudy` 增加可选中文声明(title、summary、tags、案例 problem/solution/stack/results、截图 caption);`sync_projects` upsert 进 `Project`,重复运行幂等。
- **Gallery / Case 渲染**:按当前语言展示中文内容;任一中文字段缺失时回退对应英文字段,不显示空白、占位或半成品文案。
- **HTML 与 SEO 边界**:`<html lang>` 随当前语言变化;本期不引入 `/zh/` URL、hreflang 或中文 sitemap 收录矩阵,英文 URL 仍是唯一规范入口。
- **公开 API 边界**:`/api/v1/` 本期继续默认返回英文,不根据浏览器 header 改变响应,也不新增中文 API 字段;如未来需要中文 API,另开显式 `lang` 参数设计。
- **不翻译范围**:demo 内部业务页面、外部挂载应用本体(如 TankHop)、admin 运营界面、代码注释与默认 API 文案不在本期范围。
- **约定更新**:仓库语言约定从“站点纯英文”调整为“平台展示层可双语;代码注释、API 默认响应与源声明仍以英文为主,中文为可选展示字段”。

## Capabilities

### New Capabilities

- `platform-localization`: 平台语言选择与偏好持久化、UI 外壳翻译、Gallery/Case 展示内容双语、英文回退,以及“API 默认英文、demo 内部不翻译”的边界。

### Modified Capabilities

无。当前 `openspec/specs/` 尚未有已同步的主 specs;`portfolio-impact-upgrade` 里的 `showcase-pages` / `public-api` 仍是未归档 delta。本 change 用新的 `platform-localization` capability 表达新增行为,并在 design.md 说明与未归档 delta 的关系。

## Impact

- **代码**:`anthology/settings.py`(语言配置与 LocaleMiddleware)、`common/registry.py`、`gallery/models.py` 与 migration、`gallery/management/commands/sync_projects.py`、平台模板、语言切换视图/路由、`common/context_processors.py`、相关测试。
- **内容声明**:`demos/*/anthology_meta.py` 与 `gallery/external/*.py` 可选增加中文字段;缺省不阻塞发布。
- **构建/依赖**:不新增 Python 依赖,使用 Django 内建 i18n;Docker 构建需要能编译/携带 `.mo` 文件,运行时镜像需要 gettext 支持或预编译产物。
- **API**:`/api/v1/projects/` 字段与行为本期不变;OpenAPI schema 不新增中文内容字段。
- **SEO**:既有 `<html lang="en">`、canonical、OG、JSON-LD 测试需要改为按当前语言断言;不新增中文 URL。
- **文档**:`AGENTS.md` 的语言约定、README/README.zh-CN 索引、`docs/demo-onboarding.md` 的中文案例声明步骤需要更新。
- **与在途 change 的关系**:`portfolio-impact-upgrade` 仍负责域名/部署/ICP/SEO 收尾;本 change 只覆盖语言层,不接管其生产部署任务。
