# 新增投标 demo 接入 checklist

← 返回 [README](../README.zh-CN.md)

1. 在 `demos/` 下新建 app(复制 `demos/hello_llm/` 作为模板),`apps.py` 的 `name` 用 `demos.<slug_下划线>`。
2. 写 `anthology_meta.py`:`DemoMeta(slug, title, summary, tags, url_prefix="/demos/<slug>/", initial_visibility)`。
3. (推荐)案例内容:同一文件里声明 `case_study=CaseStudy(problem, solution, stack, results, og_image)`(英文文案;`stack`/`results` 换行分隔;`og_image` 为 static 路径可省略)——声明后自动获得 `/cases/<slug>/` 案例页、Gallery 卡片 "Case study" 入口与 sitemap 收录;不声明则这些都不存在。参考 `demos/hello_llm/anthology_meta.py`。
4. `demos.<app>.urls` 定义路由,在 `anthology/urls.py` 加一行 `path("demos/<slug>/", include(...))`。
5. 页面继承 `base.html` 即得平台主题;聊天面板 `{% include "common/chat_panel.html" with endpoint="..." %}` + `chat.js` 直接复用。
6. 权限:视图加 `@project_access_required("<slug>")`(三档判定统一在 `common/permissions.py`,不要在 demo 里自己写权限)。
7. LLM 调用:一律经 `llm_gateway.client.stream_chat_completions`(demo 禁止直接调上游;demo 之间禁止互相 import)。
8. 部署后:admin 里 `sync_projects` 已 upsert 项目 → 按需改可见性/授权 → 创建 `ApiToken`(明文只显示一次)→ 把明文写入 `.env` 的 `<DEMO>_GATEWAY_TOKEN`(如 `HELLO_LLM_GATEWAY_TOKEN`)→ `docker compose up -d`。
9. 给客户发放:admin 建用户(按需填 `valid_until` 有效期)→ 勾进受限项目的授权用户 → 把链接 + 账号发给客户。
