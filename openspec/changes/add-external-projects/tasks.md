# Tasks

## 1. 声明协议与数据模型

- [ ] 1.1 `common/registry.py`:新增 `ExternalProjectMeta`(slug / title / url / summary / tags / repo_url / embed / initial_visibility / case_study);`DemoMeta` 增可选 `repo_url`;`CaseStudy` 增 `screenshots`(`(static_path, caption)` 二元组序列)。验证:`uv run manage.py check` 通过,既有 demo 的 `META` 无需改动。
- [ ] 1.2 `gallery/models.py`:`Kind` choices(`demo` / `external`,英文 label)、`kind`(默认 demo、`editable=False`)、`external_url`、`repo_url`、`embed`(BooleanField,默认 False)、`case_screenshots`(JSONField,默认 list);`url_prefix` 改 `blank=True, default=""`;新增 `entry_url`(demo → `url_prefix`;外部项目嵌入模式 → `/embed/<slug>/`;跳转模式 → `/go/<slug>/`)与 `is_external` / `is_embedded`;生成迁移。验证:`uv run manage.py makemigrations --check` 无遗漏、`migrate` 通过,`gallery/test_sync.py` 既有用例全绿且存量行 `kind=demo`。
- [ ] 1.3 新建声明包 `gallery/external/`:`__init__.py` 提供 `iter_external_metas()`(`pkgutil` 自动发现模块里的 `META`)与 `ProjectMeta` 别名;`sync_projects` 改为遍历 demo + 外部声明 —— slug 跨两类唯一(冲突 → 报错并跳过冲突方)、外部 `url` 必填且为 `http`/`https` 绝对地址或以单个 `/` 开头的站内路径(拒绝 `//`、`/\` 开头)、`repo_url` 同校验(可空)、`embed=True` 时 `url` 必须为 https 绝对地址或站内路径、`case_screenshots` 随声明覆盖、`kind` 随声明翻转。验证:新增 `gallery/test_external.py` 覆盖创建 / 幂等 / admin 字段保留 / kind 翻转 / slug 冲突 / 非法 scheme / 协议相对地址 / 嵌入用 http 地址,全部通过。
- [ ] 1.4 `docs/demo-onboarding.md` 新增"接入外部项目(独立仓库 / 独立部署)"小节:声明文件写法与示例、地址两种形式与校验规则、截图体积约束(每张 ≤ 300KB、每项目 2–4 张)、可选网关 token(admin 为该项目创建 ApiToken,外部项目以 OpenAI 兼容接口接入);同步 `README.md` 与 `README.zh-CN.md` 文档表中该行、AGENTS.md 的 apps 与接入协议两处(中文)。验证:两份 README 改动对齐,按文档示例新增一份声明可复现。

## 2. 启动端点与嵌入宿主页

- [ ] 2.1 `gallery/views.py` 新增 `launch` 与路由 `go/<slug>/`(name `project-launch`):仅 GET / HEAD,经 `ensure_project_access`,external → 302 `external_url`、demo → 302 `url_prefix`、无目标 → 404。验证:`gallery/test_external.py` 可见性矩阵 —— 匿名 public → 302 外部地址;匿名 authenticated / restricted → 302 登录且 `next=/go/<slug>/`;登录无权 restricted → 404 且响应体不含项目标题;授权用户 → 302;停用 / 不存在 → 404;demo → 302 其挂载路径;POST → 405。
- [ ] 2.2 嵌入宿主页:`gallery/views.py` 新增 `embed` 与路由 `embed/<slug>/`(name `project-embed`) —— 仅对外部项目且声明 `embed` 者存在,其余 404,经 `ensure_project_access` 后渲染;新模板 `gallery/embed.html` 为独立精简布局(不继承 `base.html`,引入 `theme.css`):顶栏 = 品牌 / 项目标题 / "Open in new tab ↗"(指向 `/go/<slug>/`,新标签),其下满幅 iframe(`src` 为线上地址,带 `title` 与全屏能力),`<meta name="robots" content="noindex">`;`theme.css` 增加嵌入页样式。验证:`gallery/test_external.py` —— 匿名 public → 200 且 iframe `src` 为声明地址;匿名非公开 → 302 登录且 `next=/embed/<slug>/`;登录无权 → 404 且响应体不含标题;未声明 embed 的外部项目与 demo → 404;页面含 noindex 与 "Open in new tab" 链接。
- [ ] 2.3 `anthology/settings.py` 修正 X-Frame-Options 注释为实际默认(`DENY`)并说明平台只作为嵌入父页;`docs/demo-onboarding.md` 外部项目小节补充:跨源嵌入前提(目标 https、不发 `X-Frame-Options`、CSP `frame-ancestors` 放行 Anthology 域、不带自己的登录)与 nginx 配置示例、本地联调需临时放行本地 origin、保护强度边界(跳转 / 跨源嵌入只保护入口;路径挂载 + 鉴权端点才保护应用本体)。验证:注释与线上实际响应头一致,文档走查。

## 3. 卡片、案例页与 admin

- [ ] 3.1 `templates/gallery/index.html`:标题链接与主 CTA 改用 `project.entry_url`;三种形态 —— demo 与嵌入模式显示 "Open demo →"(站内同标签),跳转模式显示 "Live demo ↗"(新标签);`repo_url` 存在时显示 "Source ↗"(新标签 + `rel="noopener"`);hero 文案与 `base.html` 默认 OG description 改为同时覆盖两类项目(英文)。验证:`gallery/test_gallery.py` 增补三种卡片形态(入口 href、是否新标签、文案、Source 链接有 / 无),`gallery/test_seo*.py` 全绿。
- [ ] 3.2 `templates/gallery/case_study.html`:CTA 同 3.1(嵌入模式 "Open demo →" 指向 `/embed/`,跳转模式 "Live demo ↗";有 `repo_url` 时加 "Source code ↗");新增截图区(首图大图、其余缩略,`alt` 取 caption,图下 caption,`loading="lazy"`);未声明 `og_image` 时回退首图。验证:`gallery/test_case.py` 增补有 / 无截图两种渲染与两种启动模式的 CTA,`gallery/test_seo_polish.py` 全绿。
- [ ] 3.3 `gallery/admin.py`:`list_display` / `list_filter` 增 `kind`;`external_url`、`repo_url`、`embed` 以只读字段展示在 Basics 分组,help_text 写明"跳转 / 跨源嵌入只保护平台入口;应用本体的保护由路径挂载 + 鉴权端点提供"。验证:测试以 staff 账号 GET admin 列表页与 change 页均 200。

## 4. 公开 API 与 sitemap

- [ ] 4.1 `api/serializers.py`:`kind`、`repo_url`(可空)入字段表,`entry_url` 改取模型属性。验证:`api/test_api.py` 增补 —— public external 的 `kind` / `entry_url`(跳转与嵌入两种模式)/ `repo_url`,非公开 external 列表不出现且详情 404;`/api/schema.yaml` 生成无警告。
- [ ] 4.2 `gallery/sitemaps.py`:`ProjectSitemap` 只列 `kind=demo`;外部项目仅经 `CaseStudySitemap` 出现。验证:`gallery/test_seo.py` 增补 —— external 的 `/go/`、`/embed/` 与空 `url_prefix` 均不出现,其 public 案例页出现。

## 5. 同域路径挂载的统一登录

- [ ] 5.1 `common/permissions.py`:把可见性判定抽成共用的底层函数(返回项目与判定结果:放行 / 需登录 / 拒绝),`ensure_project_access` 改为基于它,对外行为不变。验证:`common/test_permissions.py` 与各 demo 的直链测试全绿。
- [ ] 5.2 `gallery/views.py` 新增 `auth_check` 与路由 `internal/auth/<slug:slug>/`(name `project-auth-check`):仅 GET / HEAD,`never_cache`,有权 204 / 未登录 401 / 已登录无权、停用或不存在 403;`common/views.py` 的 robots.txt 增 `Disallow: /internal/`。验证:`gallery/test_external.py` 矩阵 —— 匿名 public → 204;匿名 authenticated / restricted → 401;登录有权 → 204;登录无权 → 403;停用 / 不存在 → 匿名 401、登录后 403;响应头含 `Cache-Control: no-store`;POST → 405;robots 断言更新。
- [ ] 5.3 `docs/deployment.md` 新增"路径挂载外部应用与统一登录":先 `nginx -V` 确认带 `http_auth_request_module`;nginx 完整示例(整段路径 `^~` 前缀 + `auth_request`、`internal` 鉴权转发、401 → 登录回跳、403 → 404)、为什么用 `^~`(面板或其它正则 location 的静态文件规则会抢走子路径下的资源,宝塔管理的站点尤其如此)、配置在宝塔与原生 nginx 下分别放在哪、可选的鉴权短缓存优化(http 级 `proxy_cache_path` + 只缓存放行结果约 10 秒)、应用须支持子路径部署(相对路径)、WebSocket / SSE 需补 Upgrade 头、`nginx -t` 后 reload、验证命令;`docs/demo-onboarding.md` 引用该节。验证:文档走查,示例中的路径与鉴权端点路由一致。

## 6. 首批外部项目

- [ ] 6.1 新建 `gallery/external/daxiao_calls.py`:slug `daxiao-calls`、`url=https://daxiao.lumiq.top/`、`repo_url=https://github.com/liaozd/daxiao-calls`、英文 title / summary / tags 与英文案例(problem / solution / stack / results 只用其 README 可证实的事实,不编造指标);截图取该仓库 `docs/screenshot.png` 与 `docs/agent-trace.png`(经 `api.github.com` 的 raw accept 头下载,该域名在大陆可达),存入 `static/cases/daxiao-calls/` 并压到每张 ≤ 300KB(长边 ≤ 1600,PNG 超预算则转 JPEG),caption 用英文并注明界面为中文;`og_image` 复用首图(比例不适合社交卡片则留空走默认图)。嵌入:先由用户在其 nginx 去掉 `X-Frame-Options` 并加 CSP `frame-ancestors 'self' https://anthology.lumiq.top`,`curl -s -o /dev/null -D - https://daxiao.lumiq.top/` 核对响应头后再声明 `embed=True`;放开前保持默认跳转模式。验证:`sync_projects` 后首页出现卡片、`/cases/daxiao-calls/` 200 且含两张截图、`/go/daxiao-calls/` 302 到目标、`/api/v1/projects/daxiao-calls/` 字段正确;嵌入放开后线上浏览器实测 `/embed/daxiao-calls/` 的 iframe 正常加载。
- [ ] 6.2 TankHop(路径挂载 + 统一登录):apply 时先与用户确认产品定位、技术栈与英文文案。前置的运维步骤 —— 把应用迁到腾讯云机并以相对路径部署在子路径下(阿里云机对域名流量做备案拦截,而只买域名办不了阿里云接入备案,用户也不再购主机)→ 宿主 nginx 按 5.3 增加 `/ext/tankhop/` 路径挂载与 `auth_request` → 撤掉其 nginx Basic Auth → curl 验证(未登录时入口与任意静态资源均 302 到登录页,回跳后可访问;登录但无权的账号 404)。随后新建 `gallery/external/tankhop.py`:`url="/ext/tankhop/"`、`embed=True`、`initial_visibility="restricted"`(admin 可改),`repo_url` 留空直到仓库有代码;前置条件就绪前该声明不落库(可本地验证后暂缓提交)。验证:授权账号经嵌入宿主页可玩、`/go/tankhop/` 302 到 `/ext/tankhop/`;未登录直接访问 `/ext/tankhop/` 得登录回跳;匿名与无权账号在 Gallery 看不到卡片。

## 7. 全量验证

- [ ] 7.1 回归与冒烟:`uv run manage.py check` + `uv run manage.py test` 全绿;compose 栈 `./deploy.sh` 后冒烟 —— 首页三类卡片 → daxiao-calls 案例页(截图加载) → `/go/daxiao-calls/` 跳转 → `/embed/daxiao-calls/` 可见性矩阵与浏览器加载 → 鉴权端点矩阵 → TankHop 路径挂载的登录回跳 / 放行 / 404,并对比挂载前后首屏加载耗时(未就绪时以单测覆盖并注明待办) → API 与 sitemap 抽查。验证:冒烟清单逐项记录结果,耗时数字入档。

## Workflow follow-up

- 归档顺序:本 change 须在 `anthology-mvp-foundation` 与 `portfolio-impact-upgrade` 之后归档 —— 其 delta 改写了 MVP 引入的「iframe 嵌入约定」并补上实现;归档核对时该需求的两个场景以本 change 的测试为验证记录。
- 路径挂载与统一登录对外生效,依赖 portfolio-impact-upgrade 的 6.3.4–6.3.6(腾讯机上的 nginx server block、证书与 DNS 切换)先收尾。
- 仓库外建议:daxiao-calls 补一段英文 README 摘要(客户会点进去);TankHop 代码推送后在声明里补 `repo_url`。
