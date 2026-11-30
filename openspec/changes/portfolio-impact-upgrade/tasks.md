# Tasks

## 1. 依赖与 API 骨架

- [x] 1.1 `uv add djangorestframework drf-spectacular`;INSTALLED_APPS 注册 + DRF 全局配置(JSON-only renderer、分页容量、schema 标题/描述);验证:`uv run manage.py check` 通过、`uv.lock` 更新入库
- [x] 1.2 新建 `api` app(`/api/v1/` 挂载、统一 JSON 异常处理:404/405 结构化错误体,生产模式不泄露内部细节);验证:check 通过且 405/404 返回 JSON 格式

## 2. 公开 API 端点

- [x] 2.1 项目列表端点 `GET /api/v1/projects/`(仅 public+is_active、分页、字段 slug/title/summary/tags/案例链接/入口链接);测试:匿名仅见 public,authenticated/restricted 不出现
- [x] 2.2 项目详情端点 `GET /api/v1/projects/<slug>/`;测试:public 返回 200 且字段与列表一致;authenticated/restricted/停用/不存在 → 一律 404 且响应体不区分原因
- [x] 2.3 只读边界测试:POST/PUT/PATCH/DELETE → 405 且无数据变更;测试通过
- [x] 2.4 `/api/schema.yaml` 自动生成 + `/api/docs/` Swagger UI;测试:schema 覆盖全部 `/api/v1/` 端点、生成无未处置警告

## 3. 案例内容协议与案例页

- [x] 3.1 `DemoMeta` 扩展可选 `case_study` 结构(problem/solution/stack/results/og_image);`sync_projects` 随声明 upsert 进 Project,重复运行幂等;为 hello_llm 编写英文示例案例内容作为接入模板;验证:测试通过
- [x] 3.2 案例页视图与模板 `/cases/<slug>/`(经 `project_access_required`,未声明案例内容 → 404),页面含问题/方案/技术栈/成果/入口链接,继承 base.html;验证:测试通过且页面渲染正常
- [x] 3.3 可见性矩阵测试:匿名/登录无权/登录有权 × public/authenticated/restricted × 案例页(非公开不泄露存在性);验证:测试通过
- [x] 3.4 Gallery 卡片 "Case study" 入口(有案例才显示);测试:有/无案例两种卡片形态,无案例 demo 卡片与现状一致

## 4. SEO 发现层

- [x] 4.1 `base.html` 增加 meta/OG block,首页与案例页覆写;og_image 缺省回退站点默认图;测试:head 含 og:title/og:description/og:image 且取自案例元数据
- [x] 4.2 `/sitemap.xml`(首页 + public 案例页 + public demo 页);测试:非 public/停用项目 URL 不出现
- [x] 4.3 `/robots.txt`(Disallow `/admin/`、`/accounts/`、网关 API 前缀 + `Sitemap:` 行);测试:内容断言通过

## 5. CI 质量门

- [x] 5.1 `.github/workflows/ci.yml`:push main + 全部 PR 触发 → setup-uv → `uv sync --frozen` → `manage.py check` → `manage.py test`(SQLite,无外部服务);验证:本地等价命令全绿
- [ ] 5.2 中英文 README 加 workflow 徽章;验证:推送后首跑通过、徽章显示绿

## 6. 部署与运维

- [x] 6.1 更新 `docs/demo-onboarding.md`(案例内容声明步骤)与中英 README 索引链接一致性;验证:文档走查
- [x] 6.2 `./deploy_remote.sh` 部署到 VPS;线上冒烟:`/api/v1/projects/`、`/api/docs/`、`/sitemap.xml`、`/robots.txt`、`/cases/hello-llm/` 全部符合预期
- [ ] 6.3 域名 HTTPS 接入(运维 checklist):DNS 解析 → EdgeOne/Caddy 前置 → env 调整(`CSRF_TRUSTED_ORIGINS=https://anthology.lumiq.top`、删除 `SESSION_COOKIE_SECURE=0`)→ 验收 `https://anthology.lumiq.top/healthz/` 200,登录/案例页/API 复验,裸 IP 访问策略确认(保留或重定向)
- [ ] 6.4 确认后推送 GitHub(启用 Actions 必需);验证:CI 首跑绿、badge 生效

## 7. 收尾

- [ ] 7.1 归档前核对:public-api / showcase-pages / ci-pipeline / project-gallery 增量全部场景均有测试或人工验证记录;连同此前两个已完成未归档的 change(anthology-mvp-foundation、add-vosynverse-demo)确认归档顺序后一并归档

## Workflow follow-up

- 若首个 EdgeOne SPA 前端启动,另开 change 打通 CORS + 真实前端调用 `/api/v1/`(design.md Open Questions)。

## 8. SEO 打磨(语言边界已确认,见 design D7)

- [x] 8.1 favicon:生成品牌图标,`/favicon.ico` 路由 + 全站 head `link rel="icon"`;测试:`/favicon.ico` 200 且 head 含 icon link
- [x] 8.2 `twitter:card`(与 OG 同源)+ canonical(`CANONICAL_ORIGIN` env,缺省回退请求 host);测试:首页与案例页 head 断言
- [x] 8.3 `<html lang="en">` 修正;测试:平台页面 lang 断言
- [x] 8.4 案例页 JSON-LD(`SoftwareApplication`,字段取自案例元数据);测试:JSON 可解析且字段与元数据一致
