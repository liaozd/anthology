# Design

## Context

动机与范围见 proposal.md — Why。本节只列决定方案走向的现状(2026-12-20 实测):

- Gallery 只认"本仓库内的 demo app":`Project.url_prefix` 必填,卡片、案例页、sitemap、公开 API 全部以它为入口;元数据只能来自 `demos/<name>/anthology_meta.py`(`iter_demo_metas` 扫描已安装 app)。
- 待接入的两个项目都在仓库之外,但**均由用户控制**(可改 nginx 与响应头),用户希望尽量页内整合、并由 Anthology 统一管理登录:
  - **daxiao-calls**(`liaozd/daxiao-calls`,MIT):Django + 模板单体(Postgres + Redis + ECharts + Tailwind 独立构建),部署在腾讯云机 `daxiao.lumiq.top`(HTTPS + HSTS),所有页面带 `X-Frame-Options: DENY`(无 CSP);README 与产品界面为中文。域名稳定、主流程匿名可用(登录仅用于演示账号)。
  - **TankHop**(`liaozd/TankHop`):**GitHub 仓库为空**(2026-12-19 创建、0 提交);线上只有阿里云机上的一个裸 `IP:端口` HTTP 地址,由 nginx 挡着 HTTP Basic Auth(`401`,realm "TankHop Restricted Access");该机与 Anthology 现用的阿里云机是同一台。
- 生产拓扑迁移未收尾:`anthology.lumiq.top` 仍解析到阿里云机,HTTP 被 `403`(Server: Beaver,备案拦截)、TLS 连接被重置;腾讯云机对 anthology 域名尚无 server block(HTTP 404、自签证书)。即 portfolio-impact-upgrade 的 6.3.4–6.3.6 未完成。
- 备案与机房约束:`lumiq.top` 的域名注册在阿里云、备案接入商是腾讯云(本身合规,无需改动);阿里云的接入备案要求名下合规的大陆服务器(包年包月 ≥ 3 个月并取得备案服务码),用户在该处只有域名、不打算再购主机,手头别人账号的主机也不受控 —— 阿里云机不能合法承载 `lumiq.top` 的域名流量,这一约束绕不过去。
- 仓库约定(公开仓库):文档与代码中不出现服务器 IP / 端口 / 密钥 —— 外部项目的线上地址一律写域名或站内路径,不写裸 `IP:端口`。
- `demo-integration` 的「iframe 嵌入约定」需求自 MVP 起从未落地:代码中没有嵌入宿主页,MVP tasks 也没有对应任务;`anthology/settings.py` 的注释称 X-Frame-Options 默认 `SAMEORIGIN`,实际 Django 默认为 `DENY`。

## Goals / Non-Goals

**Goals:**

- 外部项目(独立仓库 / 独立部署 / 只有线上地址)用**一份声明文件**进 Gallery,接入成本与 demo 同级。
- 可见性、授权、停用、案例页、公开 API 对两类项目完全同源 —— 客户只面对一个入口、一套登录。
- 平台成为外部项目的**稳定入口**:外部地址(机房、域名)变化只改声明。
- 目标应用可控时,可一键切到页内嵌入,客户不离开作品集。
- 与平台同机部署的应用可挂到平台域名下,接入平台统一登录 —— 应用自身的登录可以撤掉。
- 零新依赖、零新运维组件。

**Non-Goals:**

- 由 Django 反代目标应用的流量(代理与鉴权委托都在宿主 nginx 完成)。
- 为跨源(不在平台域名下)的外部应用提供本体保护 —— 平台只把关其入口。
- 截图后台上传 / 媒体存储(截图作为仓库 static 资产)。
- GitHub 元数据自动导入(stars / topics 拉取)、启动点击统计、多语言内容。

## Decisions

### D1:外部项目 = 一等 Project + 代码声明文件(不放 admin)

- `Project` 增加 `kind`(`demo` / `external`,默认 `demo`,存量行零影响)、`external_url`、`repo_url`、`embed`、`case_screenshots`;`url_prefix` 语义收窄为"内嵌 demo 的站内挂载路径",外部项目为空。模型新增 `entry_url`(demo → `url_prefix`;外部项目嵌入模式 → `/embed/<slug>/`;外部项目跳转模式 → `/go/<slug>/`),模板与 API 只认它。
- 声明位置:`gallery/external/<slug>.py`,内容为 `META = ExternalProjectMeta(...)`(字段与 `DemoMeta` 对齐:`url_prefix` 换成 `url`,多 `repo_url` 与 `embed`)。`gallery/external/__init__.py` 用 `pkgutil` 自动发现模块,`sync_projects` 一并 upsert;admin 仍只管可见性 / 授权 / 停用,地址字段只读展示。
- 线上地址 `url` 接受两种形式:`http`/`https` 绝对地址(部署在别处的应用),或以单个 `/` 开头的站内路径(经宿主 nginx 路径挂载到平台域名下的应用,如 `/ext/tankhop/`)。站内路径不绑定环境与域名,且天然满足"仓库不写服务器 IP"。
- 为什么不是 admin 手工建行:与平台铁律一致("代码管是什么,admin 管谁能看");英文文案与截图路径进 git,可评审、可回溯;与 demo 接入是同一个心智模型("一个项目 = 一份声明")。
- 为什么不是 `demos/` 下建空 app:外部项目没有可挂载的代码,app 化只剩模板成本。
- 代价:外部地址变更需改声明并走一次 `./deploy.sh`(周频流程内可接受)。绝对地址只接受域名而非裸 IP —— 既遵守仓库零 IP 约定,也让地址不随机房迁移失效(见 Risks)。

### D2:启动方式 = 跳转(默认)+ 可选页内嵌入(嵌入宿主页)

- **跳转端点**:`GET /go/<slug>/` 先过 `ensure_project_access`(与所有 demo 页同一个判定函数:匿名访问非公开 → 登录回跳;无权 / 停用 / 不存在 → 404),再 302 到 `external_url`;内嵌 demo 经同一端点 302 到其 `url_prefix`。
- **嵌入宿主页**:声明 `embed=True` 的外部项目在 `/embed/<slug>/` 获得宿主页 —— 同样先过 `ensure_project_access`,通过后渲染一个精简模板:顶栏(品牌 / 项目标题 / "Open in new tab" → `/go/<slug>/` / 返回 Gallery)+ 满幅 iframe(`src` 为线上地址)。模板不继承 `base.html`(避免双层导航与容器内边距),只引入 `theme.css` 保持观感一致;页面声明 `noindex`。
- **为什么经平台端点 / 宿主页而不是模板里直接写外链**:(a) 外部地址只在声明里出现一次;(b) `/go/<slug>/`、`/embed/<slug>/` 是平台自有、可分享且受权限保护的稳定地址,投标信里引用即可,外部应用搬家不影响;(c) 给将来的点击统计留一个天然挂点(本期不做)。
- **嵌入前提**(目标应用可控后,哪些障碍消除、哪些没有):

  | 前提 | daxiao-calls | TankHop(现状) |
  | --- | --- | --- |
  | HTTPS | ✓ 已是 | ✗ 裸地址 + HTTP |
  | 目标允许被 Anthology 域嵌入 | 需在其 nginx 去掉 `X-Frame-Options`、加 CSP `frame-ancestors`(用户可控) | 路径挂载后为同源,不需要 |
  | 目标不再要求第二套登录 | ✓ 主流程匿名可用 | ✗ nginx Basic Auth —— 路径挂载后由平台统一登录取代(见 D3) |
  | 地址稳定 | ✓ | ✗ |

  - daxiao-calls:改一处 nginx 即可跨源嵌入。`X-Frame-Options` 只能表达"禁止 / 同源",无法放行 Anthology 这个跨子域来源,必须换成 CSP `frame-ancestors 'self' https://anthology.lumiq.top`。
  - TankHop:卡在 HTTPS 与域名 —— Anthology 以 HTTPS 提供后,页面里的 HTTP iframe 会被浏览器当混合内容拦截;而阿里云机对域名流量做备案拦截且无法补接入备案(见 Context)。因此必须迁到腾讯云机(与 Anthology 目标机同机),走路径挂载:`anthology.lumiq.top/ext/tankhop/`,同源、免新域名 / 证书 / DNS,iframe 零配置,并直接获得 D3 的统一登录。
- **为什么是"宿主页 + 浏览器直连目标的 iframe",而不是 Django 反代目标流量**:iframe 由浏览器直接加载目标,Anthology 零流量、不碰 WebSocket / 流式转发、零新依赖。
- **同步校验**:`embed=True` 要求 `url` 为 `https` 绝对地址或站内路径,否则该声明被跳过并报告错误 —— 避免"HTTPS 的 Anthology 嵌 HTTP 目标"这种上线后才见的空白 iframe。
- **与 MVP「iframe 嵌入约定」的关系**:本 change 补上从未实现的嵌入宿主页;需求改写为明确边界(见 `specs/demo-integration`)。

### D3:统一登录 = 同域路径挂载 + 反向代理鉴权(本期提供)

- **机制**:外部应用经宿主 nginx 以路径前缀(约定 `/ext/<slug>/`)挂到 Anthology 域名下 → 与平台同源,浏览器对它的请求都带上 Anthology 的会话 cookie。nginx `auth_request` 把鉴权委托给 Anthology 的 `GET /internal/auth/<slug>/`:有权 204、未登录 401、已登录无权(或停用 / 不存在)403;nginx 把 401 转成登录跳转(`next` 为原地址),403 转成 404 —— 与平台"未登录 → 登录回跳、无权 → 404 不泄露"的既有规则逐条对应。
- **效果**:TankHop 撤掉自己的 nginx Basic Auth 后,访问控制完全由 Anthology 掌握 —— 发号、有效期、三档可见性、授权用户 / 组、退出登录,全部是 admin 里已有的能力,不再有第二套账号。
- **代码侧**:只多一个只读端点。可见性判定从 `ensure_project_access` 中抽出共用的底层函数(返回"放行 / 需登录 / 拒绝"),页面级判定与鉴权端点共用一份规则,不在两处重复实现权限逻辑。端点本身不敏感:结果只取决于请求者自己的会话,信息量不超过访问 `/go/<slug>/`;`never_cache` 防止 CDN 缓存鉴权结果,robots.txt 禁止抓取该路径。
- **nginx 侧**(完整示例写入 `docs/deployment.md`):

  ```nginx
  # 整段路径都经 Anthology 鉴权;^~ 让面板或其它正则 location 不再抢匹配
  location ^~ /ext/tankhop/ {
      auth_request /_anthology_auth;
      error_page 401 = @anthology_login;    # 未登录 → 登录回跳
      error_page 403 = @anthology_denied;   # 无权 → 404
      proxy_pass http://127.0.0.1:<应用端口>/;
      proxy_set_header X-Forwarded-Proto $scheme;
  }

  location = /_anthology_auth {
      internal;
      proxy_pass http://127.0.0.1:7991/internal/auth/tankhop/;
      proxy_pass_request_body off;
      proxy_set_header Content-Length "";
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  location @anthology_login { return 302 /accounts/login/?next=$request_uri; }
  location @anthology_denied { return 404; }
  ```

  - 默认整段路径都鉴权:配置最简单,语义最干净(路径下的任何东西都要登录),对宝塔这类面板管理的站点配置也稳健 —— 面板默认的静态文件正则 location 会抢走子路径下的 js / 图片,`^~` 前缀可以避免。鉴权子请求固定为 GET。
  - 速率代价:每个资源请求多一次鉴权子请求(同机回环,单次毫秒级);资源较多的应用冷加载会有可感知的额外延迟。可选优化:给鉴权子请求配短时 `proxy_cache`(按 cookie 键、只缓存放行结果、约 10 秒),一个会话在窗口内只鉴权一次 —— `proxy_cache_path` 需写在 http 级配置里。只鉴权入口文档的做法配置更绕且静态资源对所有人可下载,不作为默认。
  - 应用侧前提:能以相对路径部署在子路径下;如有 WebSocket / SSE,该 location 需补 Upgrade 头。
- **保护强度**:路径挂载 + `auth_request` 使应用本体也受平台登录保护;跳转 / 跨源嵌入的外部项目则只保护入口(应用本体是否公开由其自身部署决定)。

### D4:截图 = 仓库 static 资产,案例内容协议扩展

- `CaseStudy` 新增 `screenshots`(`(static_path, caption)` 二元组序列);`sync_projects` 写入 `case_screenshots`(JSON 数组);案例页在标题下方渲染截图区(首图大图、其余一行缩略,`alt` 取 caption),demo 与外部项目共用。
- 为什么不用外链图床:违反"不引用外部 CDN"铁律;`raw.githubusercontent.com` 在大陆不可达;对方仓库一改图链接即失效。
- 体积约束:每张建议 ≤ 300KB(长边 ≤ 1600 的 PNG / JPEG),每项目 2–4 张;`og_image` 可直接复用首图。截图可选,不阻塞接入。
- 截图属英文叙事的一部分:caption 用英文;产品界面为中文时(如 daxiao-calls)在 caption 里注明,避免客户困惑。

### D5:公开 API 与 sitemap 的边界

- API 增量字段:`kind`、`repo_url`;`entry_url` 对外部项目为其平台入口路径(跳转 → `/go/<slug>/`,嵌入 → `/embed/<slug>/`)。只出现 public + active 项目,与站点同源;非公开外部项目一律 404,不泄露存在性。
- sitemap:`ProjectSitemap` 只列内嵌 demo 的 `/demos/<slug>/`;外部项目只经 `CaseStudySitemap` 的案例页出现,`/go/`、`/embed/` 永不进 sitemap(重定向地址与框架页不应被收录),嵌入宿主页自带 `noindex`。robots.txt 增加 `Disallow: /internal/`(鉴权端点),其余不变。

## Risks / Trade-offs

- [跨源嵌入 / 跳转的外部项目只保护入口] → onboarding 文档与 admin 字段帮助文案写明边界;需要保护应用本体时改走路径挂载。
- [跨源嵌入的体验由目标决定(双层导航、移动端偏挤)] → 宿主页顶栏极简并始终提供 "Open in new tab";每个项目可独立选择跳转或嵌入,改一行声明即可切换。
- [目标改配置导致空白 iframe(重新发了 `X-Frame-Options: DENY`)] → 接入时用 curl 核对响应头,前提写进 onboarding 文档;`embed` 改回 `False` 只需改声明并重新部署。
- [鉴权委托使平台与被挂载应用同生共死] → Anthology 不可用时鉴权子请求失败、应用随之 5xx;两者本就同机同域同命运,可接受。
- [每个受保护请求多一次鉴权子请求] → 同机回环、单次毫秒级;资源较多的应用冷加载会有可感知延迟,需要时给鉴权子请求配约 10 秒的短缓存(只缓存放行结果),冒烟时对比挂载前后的首屏耗时。
- [路径挂载要求应用支持子路径部署] → TankHop 为用户自有项目,构建时用相对路径;不满足时退回独立子域名的跨源方案。
- [外部地址失效(机房迁移、域名变更)] → 绝对地址只接受域名(仓库零 IP 约定);平台入口地址稳定,换地址也只需改声明并重新部署。TankHop 在迁移完成前不落声明。
- [截图撑大仓库与镜像] → 体积约束写进 onboarding 文档;截图可选,不因缺图阻塞接入。
- [Anthology 域名当前不可达] → 属 portfolio-impact-upgrade 6.3.4–6.3.6 的收尾工作,不在本 change 范围;在那之前外部入口只能靠裸 IP + 端口自测。
- [TankHop 仓库为空] → `repo_url` 可省略,代码推送后再补;空仓库不外链,避免客户点进去看到空项目。

## Migration Plan

1. 合并后 `./deploy.sh`:容器入口依次 `migrate` → `sync_projects`(自动发现 `gallery/external/`)→ daxiao-calls 以 public 创建;TankHop 待其迁移完成、声明落库后以 restricted 创建。随后在 admin 按需调整可见性与授权。
2. daxiao-calls 的嵌入顺序:先在其 nginx 放开嵌入并 curl 核对,再把声明切到 `embed=True`;放开前以默认跳转模式上线,不出现空白 iframe。
3. TankHop 的上线顺序:迁应用到腾讯云机 → 宿主 nginx 增加 `/ext/tankhop/` 路径挂载(先不挂鉴权,确认子路径下可用)→ 加 `auth_request` → 撤掉其 Basic Auth → curl 验证(未登录 302 到登录页、登录后 200、无权账号 404)→ 声明落库(`url="/ext/tankhop/"`、`embed=True`),可见性在 admin 设定。
4. 回滚:镜像回退到 `anthology:previous` 后,旧代码忽略新增列,SQLite 无需降级,鉴权端点随旧镜像消失(此时需在 nginx 暂时去掉 `auth_request` 或恢复应用自身的访问限制);旧版 Gallery 会把外部项目渲染成无入口的卡片,回滚期间在 admin 停用这些项目即可。需要彻底回退时用部署前的 SQLite 备份恢复。

## Open Questions

- TankHop 的可见性设为 `authenticated`(登录即可玩)还是 `restricted`(仅指定客户)—— admin 里的运营决定,不影响本 change 的 specs 与任务。
- 是否为 daxiao-calls 等外部项目签发 Anthology 网关 token(其 LLM 配置本就是 OpenAI 兼容接口,可统一走平台的限流与用量记录)—— 纯运维动作,无需代码。
- 是否记录启动点击(投标转化信号)—— 需要时另开小 change,端点已留好挂点。
