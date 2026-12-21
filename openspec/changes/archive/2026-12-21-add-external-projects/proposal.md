# Proposal

## Why

作品集目前只能收录"本仓库内的 Django app"(`demos/<name>` + `anthology_meta.py`)。手上真正拿得出手的项目大多是松散的:独立仓库、独立部署、甚至只有一个线上地址 —— 如 daxiao-calls 部署在腾讯云机 `daxiao.lumiq.top`,TankHop 只有阿里云机上的一个裸地址且挡在 nginx Basic Auth 后。它们进不了 Gallery,也吃不到平台的可见性/授权/案例页,投标时只能贴裸链接。需要一条与 demo 同样"小时级"的外部项目接入路径,让所有作品共享一个入口、一套登录、一套英文叙事。

## What Changes

- **外部项目(external project)成为一等 Project**:`Project` 新增 `kind`(`demo` / `external`)。外部项目用一份声明文件登记(`gallery/external/<slug>.py`,`ExternalProjectMeta`:slug / title / summary / tags / 线上地址 `url` / 可选源码地址 `repo_url` / 嵌入开关 `embed` / 可选案例内容),`sync_projects` 一并 upsert —— 沿用"代码管是什么,admin 管谁能看"。
- **启动方式两档 —— 跳转(默认)或页内嵌入**:默认经跳转启动端点 `/go/<slug>/`(平台同一套可见性判定后 302 到线上地址,新标签打开)。声明 `embed=True` 的项目改由平台**嵌入宿主页** `/embed/<slug>/` 承载:先过同一套可见性判定,再以满幅 iframe 加载其线上地址,顶栏提供 "Open in new tab" 与返回 Gallery。嵌入项目要求 https 或站内路径。
- **同域路径挂载 + 统一登录**:外部应用经宿主 nginx 以路径前缀挂在 Anthology 域名下后与平台同源;nginx `auth_request` 把鉴权委托给平台新增的鉴权端点 `/internal/auth/<slug>/`(有权 2xx / 未登录 401 / 无权 403),由 nginx 转成"登录回跳 / 404"。应用自身的登录(如 TankHop 的 Basic Auth)即可撤掉,发号、有效期、三档可见性、授权全部由 Anthology admin 统一管理。
- **补上 MVP 一直缺失的嵌入宿主页**:`demo-integration` 的「iframe 嵌入约定」自 MVP 起从未实现;本 change 落地它,并把需求改写为明确边界 —— 宿主页强制执行平台可见性;应用本体的保护由"路径挂载 + 鉴权端点"提供,跳转 / 跨源嵌入的外部项目则只保护入口。
- **源码链接**:demo 与外部项目均可选声明 `repo_url`,卡片/案例页显示 "Source"。
- **案例页截图**:案例内容新增 `screenshots`(仓库内 static 路径 + 英文说明),案例页渲染截图区;外部项目与 demo 共用同一案例页。
- **首批接入**:daxiao-calls(跨源嵌入 —— 其 nginx 需先放开嵌入,用户可控);TankHop(路径挂载 `/ext/tankhop/` + 统一登录,撤掉 Basic Auth;文案在 apply 时确认;GitHub 仓库目前为空,暂不挂源码链接;须先迁到腾讯云机)。
- **文档**:`docs/demo-onboarding.md` 增加"接入外部项目"小节;`docs/deployment.md` 增加"路径挂载外部应用与统一登录"(nginx 配置示例);README 双语与 AGENTS.md 同步指引。

> 假设说明(用户未逐项确认,按推荐默认落地,审阅时可裁剪):外部项目声明放代码而非 admin;页内嵌入为可选开关、默认跳转;截图作为仓库 static 资产而非外链;daxiao-calls 初始 public、TankHop 初始 restricted(admin 可随时改)。用户已确认两个项目均由其控制、可改 nginx 与响应头,并希望页内整合与统一登录。

## Capabilities

### New Capabilities

- `external-projects`: 外部项目(独立仓库 / 独立部署)接入规范 —— 声明文件登记、`sync_projects` 的 slug 唯一性与地址校验、跳转启动端点、嵌入宿主页、反向代理鉴权端点、源码链接、发现层(sitemap / noindex / robots)边界。

### Modified Capabilities

- `project-gallery`: 卡片入口链接规则 —— 由"一律指向挂载前缀"改为"内嵌 demo 指向挂载前缀、外部项目按启动模式指向跳转端点或嵌入宿主页"。
- `showcase-pages`: 案例页适用范围扩至外部项目(入口按启动模式),并新增截图区块。
- `public-api`: 项目序列化新增 `kind` 与 `repo_url`;`entry_url` 对外部项目为其平台入口路径(向后兼容的增量字段)。
- `demo-integration`: 「iframe 嵌入约定」需求改写 —— 保留嵌入宿主页与"同一套可见性规则",明确宿主页只约束入口、应用本体的保护依赖同域路径挂载 + 平台鉴权。

## Impact

- **代码**:`gallery`(模型迁移、`gallery/external/` 声明包、`sync_projects`、launch / embed / 鉴权端点视图及路由、`embed.html` 模板、卡片/案例页模板、admin、sitemap)、`common/registry.py`(`ExternalProjectMeta`、`DemoMeta.repo_url`、`CaseStudy.screenshots`)、`common/permissions.py`(抽出共用的底层判定函数,行为不变)、`api/serializers.py`、`theme.css` 嵌入页样式、首页 hero 文案、`robots.txt`、`settings.py` 一处误导性注释。`llm_gateway` 与各 demo app 不动。
- **依赖**:零新增。
- **数据**:一次迁移(`kind` 默认 `demo`,存量行不受影响);`sync_projects` 在容器入口自动执行。
- **对外接口**:新增 `GET /go/<slug>/`(302)、`GET /embed/<slug>/`、`GET /internal/auth/<slug>/`(2xx / 401 / 403);`/api/v1/projects/` 响应新增 `kind`、`repo_url`(纯增量,无破坏性变更)。
- **资产**:外部项目截图入库 `static/cases/<slug>/`(建议每张 ≤ 300KB),经 whitenoise 同源提供,不引用外部图床。
- **运维(非代码,用户侧)**:
  - daxiao-calls 的 nginx:去掉 `X-Frame-Options`,改为 CSP `frame-ancestors` 白名单 Anthology 域。
  - TankHop:迁到腾讯云机(阿里云机对域名流量做备案拦截,而只买域名办不了阿里云接入备案);宿主 nginx 增加 `/ext/tankhop/` 路径挂载 + `auth_request`,撤掉其 Basic Auth;应用须能以相对路径部署在子路径下。
  - 一切对外生效的前提是 Anthology 域名可达 —— 2026-12-20 实测 `anthology.lumiq.top` 在大陆仍被阿里云备案拦截(403 Beaver),腾讯机尚无 anthology server block(portfolio-impact-upgrade 的 6.3.4–6.3.6 未收尾)。
- **后续(非本期,仅记录)**:启动点击统计;GitHub 元数据自动导入;daxiao-calls 仓库补英文 README。
