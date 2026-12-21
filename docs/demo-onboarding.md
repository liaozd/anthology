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

## 接入外部项目(独立仓库 / 独立部署)

不在本仓库里的项目(自己的仓库、自己的部署)同样进 Gallery、共用三档权限与账号体系,代码零侵入。

1. 新建声明文件 `gallery/external/<slug_下划线>.py`(参考 `gallery/external/tankhop.py`、`daxiao_calls.py`),声明 `META = ProjectMeta(...)`(`ProjectMeta` 即 `ExternalProjectMeta`):

   ```python
   from common.registry import CaseStudy, ExternalProjectMeta as ProjectMeta

   META = ProjectMeta(
       slug="my-app",
       title="My App — one-line pitch",
       url="/ext/my-app/",            # 或 "https://my-app.example.com/"
       repo_url="https://github.com/you/my-app",   # 可省略
       embed=True,                    # 省略 = 跳转模式
       initial_visibility="restricted",   # 首次 sync 生效,之后归 admin
       summary="Two sentences a client can judge in ten seconds.",
       tags=("django", "maps"),
       case_study=CaseStudy(
           problem="...", solution="...", stack="A\nB", results="A\nB",
           screenshots=(("cases/my-app/main.png", "The main screen"),),
       ),
   )
   ```

   `sync_projects` 自动发现该包下的模块;规则与 demo 相同 —— title/summary/tags/地址/案例内容以代码为准,visibility/授权/is_active 以 admin 为准;slug 跨 demo 与外部声明必须唯一,冲突时双方都跳过并在命令输出里报错。
2. **地址的两种形式**(校验失败的声明会被跳过并说明原因):
   - `https://` 绝对地址:跳转模式(新标签打开,卡片按钮 "Live demo ↗")或跨源嵌入(需 `embed=True` 且目标 https)。
   - 站内路径(以单个 `/` 开头,如 `/ext/my-app/`):应用挂在平台入口 nginx 的子路径下,走统一登录(见下)。`//host`、`/\host`、`http://` 嵌入一律拒绝。
3. **案例截图**:存 `static/cases/<slug>/`,每张 ≤ 300KB、每个项目 2–4 张,长边 ≤ 1600(PNG 超预算就转 JPEG);caption 用英文,界面是中文时在 caption 里注明。
4. **可见性与账号**:和 demo 完全一样 —— admin 改 visibility、勾授权用户/组、发账号(`valid_until` 到期即失效)。
5. (可选)**LLM 网关**:admin 为该项目创建 `ApiToken`,外部项目以 OpenAI 兼容接口 `/api/llm/v1/chat/completions` 接入,token 明文只显示一次。
6. 部署后:`sync_projects` → 首页出现卡片 → 案例页 `/cases/<slug>/` → `/go/<slug>/` 或 `/embed/<slug>/`。

### 三种接入形态与保护强度

| 形态 | 声明 | 保护什么 |
| --- | --- | --- |
| 跳转 | `url=https://...` | **只保护入口**:知道外部地址的人可以绕过平台直接访问应用 |
| 跨源嵌入 | `url=https://...` + `embed=True` | 同上,只保护入口 |
| 路径挂载 + 鉴权端点 | `url="/ext/<slug>/"` + `embed=True` | **应用本体**:每个请求都先经平台登录判定 |

跨源嵌入的前提(跳转模式不需要):目标为 https、不发 `X-Frame-Options`、CSP `frame-ancestors` 放行 Anthology 域、不带自己的登录;其 nginx 示例:

```nginx
add_header X-Frame-Options "" always;   # 或直接删掉该头
add_header Content-Security-Policy "frame-ancestors 'self' https://anthology.lumiq.top" always;
```

本地联调嵌入页时需临时把本地 origin(如 `http://127.0.0.1:8000`)加进 `frame-ancestors`。核对命令:`curl -s -o /dev/null -D - https://<app>/ | grep -i -E "x-frame|content-security"`。平台页面自身始终保持 `X-Frame-Options: DENY`,平台只作为嵌入父页。

### 路径挂载 + 统一登录(推荐给需要保护本体的应用)

应用须支持子路径部署(相对路径,或 `FORCE_SCRIPT_NAME` 一类的脚本名设置),入口 nginx 按 [docs/deployment.md](deployment.md)「路径挂载外部应用与统一登录」配置。应用侧不再需要独立密码:把上游地址加入应用的 `ALLOWED_HOSTS`(入口 nginx 以裸地址作 Host —— 该网络上域名 Host 会被运营商的备案拦截挡下),并在上游侧只放行平台入口机的地址(主机防火墙的 DOCKER-USER 链:须按连接的原始端口匹配 `conntrack --ctorigdstport` 且只限请求方向 `--ctdir ORIGINAL`,因为 DNAT 之后的包端口已变、回程包共享原始元组;或用应用自己的网关做 allow/deny)。
