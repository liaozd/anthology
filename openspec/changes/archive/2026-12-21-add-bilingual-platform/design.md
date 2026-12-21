# Design

## Context

当前站点没有 `LocaleMiddleware`,模板文案硬编码英文,`<html lang>` 固定为 `en`;项目展示内容来自 `DemoMeta` / `ExternalProjectMeta`,由 `sync_projects` 写入单语言的 `gallery.Project`;公开 API serializer 显式读取英文字段。现有项目声明为 `hello_llm`、`vosynverse`、外部 `tankhop` 与 `daxiao_calls`。`portfolio-impact-upgrade` D7 曾拒绝全站 i18n;本 change 只反转其中“平台外壳 + Gallery/Case 展示内容”的语言边界,不接管其部署/SEO/ICP 收尾任务。动机见 proposal.md — Why,行为契约见 `specs/platform-localization/spec.md`。

## Goals / Non-Goals

**Goals:**

- 用 Django 内建 i18n 实现英文/简体中文双语,不新增 Python 依赖。
- 语言选择可预测:显式偏好优先,浏览器语言只做首次猜测。
- 中文项目内容继续“代码声明、sync 入库”,不进入 admin 运营编辑路径。
- Gallery/Case 缺中文时逐字段回退英文,不出现空白或机器翻译。
- 保持公开 API、canonical、sitemap、OG/JSON-LD 的英文单 URL 边界。

**Non-Goals:**

- 不做 `/zh/` URL、hreflang、中文 sitemap 或中文 SEO 收录矩阵。
- 不翻译 demo 内部业务页面、外部挂载应用本体、admin 自定义运营界面。
- 不引入机器翻译、翻译平台或运行时自动翻译。
- 不在 `User` 模型保存语言偏好;本期语言偏好是浏览器 cookie 级别的展示状态。
- 不给 `/api/v1/` 增加 `lang` 参数或中文字段。

## Decisions

### D1:语言状态 = Django `LocaleMiddleware` + cookie + 显式 POST 切换

- `LANGUAGE_CODE` 改为 `en`,`LANGUAGES` 仅 `en` 与 `zh-hans`;`LOCALE_PATHS` 指向仓库 `locale/`。
- cookie 名使用项目前缀(如 `anthology_lang`),`SameSite=Lax`,生产 HTTPS 下跟随 Secure cookie 策略。
- `LocaleMiddleware` 放在 `SessionMiddleware` 之后、`CommonMiddleware` 之前;无 cookie 时按 `Accept-Language` 猜测,有 cookie 时 cookie 优先。
- 语言切换使用 Django 内建 `set_language` 的 POST 语义:navbar 放 `EN / 中文` 小表单,CSRF 保护,`next` 只接受站内安全路径,站外 `next` 回退平台默认页。
- 动态 HTML 响应补 `Vary: Accept-Language`,避免未来任何缓存层把首次浏览器猜测结果串给其他用户;当前宝塔反代已 `proxy_cache off`,这只是正确性兜底。
- 替代方案:`/zh/` URL 前缀(中文 SEO 未成为目标,且会改 URL/canonical/sitemap/测试,否决);纯前端 JS 翻译(不可靠、不可测、对爬虫不友好,否决);把语言存进 `User`(账号由 admin 发放,语言是展示偏好而非授权属性,cookie 已足够,否决)。

### D2:中文项目内容 = `Project` 显式 `_zh` 字段

- 新增可空/空字符串字段:`title_zh`、`summary_zh`、`tags_zh`(JSON list)、`case_problem_zh`、`case_solution_zh`、`case_stack_zh`、`case_results_zh`、`case_screenshots_zh`(JSON list)。
- `case_og_image`、截图 static path、slug、URL、visibility、授权与 `is_active` 不分语言。
- 所有 `_zh` 字段沿用现有“代码声明字段”语义:`editable=False`,由 `sync_projects` 写入,admin 不编辑。
- 展示层通过统一 helper/property 做逐字段回退:中文非空用中文,否则用英文;tags/screenshots 按列表整体回退,避免中英混排成半截列表。
- 替代方案:单个 `translations` JSON 字段(灵活但校验、查询、admin 展示与测试都更绕,否决);独立 Translation 模型(项目数量小、字段固定,过度设计,否决)。

### D3:声明协议 = 可选中文字段,不用嵌套第二套对象

- `DemoMeta` / `ExternalProjectMeta` 增加可选 `title_zh`、`summary_zh`、`tags_zh`。
- `CaseStudy` 增加可选 `problem_zh`、`solution_zh`、`stack_zh`、`results_zh`、`screenshots_zh`。
- `screenshots_zh` 如声明,必须与英文 `screenshots` 同长度、同顺序,只替换 caption;不一致视为声明无效,`sync_projects` 跳过该声明并输出原因,避免图片与说明错位。
- 中文字段全部可选:没有中文声明的项目保持纯英文展示,不阻塞发布。
- `sync_projects` 的 `_defaults` 同时写英文与中文字段;重复运行幂等,删除中文声明后下一次 sync 清空对应 `_zh` 字段,保持“代码管是什么”。
- 替代方案:每个项目声明两个 `CaseStudy` 对象(重复结构、易漏字段,否决);机器翻译生成中文(质量不可控且违背人工叙事定位,否决)。

### D4:模板与翻译边界

- 平台外壳固定文案接入 `{% translate %}` / `{% blocktranslate %}`:navbar、登录页、Gallery 空状态、卡片动作、Case 小节标题、embed bar、通用 chat panel 控件。
- 项目动态内容不使用 gettext,而使用 `Project` 的本地化展示 helper,因为它们是数据库/代码声明内容,不是模板常量。
- `<html lang>` 改为读取当前激活语言:英文 `en`,中文 `zh-hans`。
- embed 宿主页的平台栏可本地化,但 iframe 内外部应用不被平台翻译。
- `/admin/` 强制英文:admin 是运营工具且项目约定 admin 标签英文,即使访客 cookie 为中文也不跟随 Django 内建中文翻译,避免运营界面语言漂移。
- demo 内部页面不纳入本期翻译;`common/chat_panel.html` 属于平台复用外壳,因此它的 `Send` / placeholder 等控件可翻译,但 demo 传入的业务默认文案仍由各 demo 自己决定。

### D5:翻译产物与 Docker 构建

- 仓库提交 `locale/zh_Hans/LC_MESSAGES/django.po`,不手工维护 `.mo`。
- Docker builder 阶段安装 `gettext`,运行 `compilemessages`,runtime 阶段只需要编译后的 `.mo`,不把 gettext 工具留在最终运行镜像。
- 本地开发用 `uv run manage.py compilemessages`;CI 等价跑 `manage.py check` 与测试,测试可直接使用已编译产物或在测试前编译。
- 不引用任何外部翻译 CDN,符合现有本地 vendor/static 约束。

### D6:公开 API 与 SEO 保持英文单入口

- `/api/v1/projects/` serializer 继续显式暴露 `title`、`summary`、`tags` 等英文字段,不读取 `_zh` 字段,也不根据 `Accept-Language` 切换。
- canonical 仍是 `CANONICAL_ORIGIN + request.path`,中文请求不追加语言路径/查询参数。
- sitemap 仍只列现有英文规范 URL,不生成中文 URL。
- OG、Twitter、JSON-LD 保持英文,避免同一 URL 对爬虫/分享平台呈现不稳定语言版本;页面可见正文可以中文。
- 如未来要中文 SEO,需要另开 change 引入 `/zh/`、hreflang、中文 sitemap 与规范化策略。

### D7:迁移、部署与回滚

- migration 为 additive:新增 `_zh` 字段,默认空字符串/空列表,不改既有英文数据。
- 正常 `./deploy.sh` 部署;容器入口执行 `migrate` 与 `sync_projects`,中文声明随代码发布自动入库。
- 镜像回滚到旧代码时,旧模型忽略新增列,SQLite 不自动降级;这与既有部署回滚边界一致,数据库是否恢复由人工判断。
- 中文内容缺失不是部署失败条件;测试只要求回退行为正确。

## Risks / Trade-offs

- [半翻译体验] → 中文字段逐字段回退英文;任务要求现有 4 个项目声明补齐 Gallery/Case 中文,不把“可选”变成长期空洞。
- [同一 URL 按语言返回不同内容] → 显式 cookie 优先、`Vary: Accept-Language`、canonical/OG/sitemap 固定英文,降低缓存与爬虫不确定性。
- [Docker 缺少 gettext 导致 `.mo` 未编译] → 构建阶段显式 `compilemessages`,并加部署前测试/健康检查;runtime 不依赖 gettext 工具。
- [admin 被浏览器语言影响] → `/admin/` 强制英文,运营界面保持稳定。
- [项目声明中英文双份维护成本] → 只覆盖 Gallery/Case 展示层,不翻译 demo 内部;中文声明可选,缺失回退英文。
- [公开 API 调用方误以为支持中文] → spec 与 OpenAPI 行为保持英文;如未来需要中文 API,另开显式参数设计。

## Open Questions

无。中文 SEO、demo 内部页面翻译、API 中文参数与用户级语言偏好都已明确留到后续独立 change。
