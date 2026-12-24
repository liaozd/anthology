# 新增投标 demo 接入 checklist

← 返回 [README](../README.zh-CN.md)

1. 在 `demos/` 下新建 app(复制 `demos/hello_llm/` 作为模板),`apps.py` 的 `name` 用 `demos.<slug_下划线>`。
2. 写 `anthology_meta.py`:`DemoMeta(slug, title, summary, tags, url_prefix="/demos/<slug>/", initial_visibility)`。
3. (推荐)案例内容:同一文件里声明 `case_study=CaseStudy(problem, solution, stack, results, og_image)`(英文文案;`stack`/`results` 换行分隔;`og_image` 为 static 路径可省略)——声明后自动获得 `/cases/<slug>/` 案例页、Gallery 卡片 "Case study" 入口与 sitemap 收录;不声明则这些都不存在。参考 `demos/hello_llm/anthology_meta.py`。
4. (可选)中文展示内容:同一份声明里补 `title_zh` / `summary_zh` / `tags_zh`,以及 `CaseStudy(problem_zh, solution_zh, stack_zh, results_zh, screenshots_zh)`——**逐字段回退英文**,不声明中文不会影响英文站点;`screenshots_zh` 只在 `screenshots` 基础上替换 caption,图片路径与顺序必须完全一致,否则整条声明被 `sync_projects` 跳过。详见下节「双语声明」。
5. `demos.<app>.urls` 定义路由,在 `anthology/urls.py` 加一行 `path("demos/<slug>/", include(...))`。
6. 页面继承 `base.html` 即得平台主题;聊天面板 `{% include "common/chat_panel.html" with endpoint="..." %}` + `chat.js` 直接复用。
7. 权限:视图加 `@project_access_required("<slug>")`(三档判定统一在 `common/permissions.py`,不要在 demo 里自己写权限)。
8. LLM 调用:一律经 `llm_gateway.client.stream_chat_completions`(demo 禁止直接调上游;demo 之间禁止互相 import)。
9. 部署后:admin 里 `sync_projects` 已 upsert 项目 → 按需改可见性/授权 → 创建 `ApiToken`(明文只显示一次)→ 把明文写入 `.env` 的 `<DEMO>_GATEWAY_TOKEN`(如 `HELLO_LLM_GATEWAY_TOKEN`)→ `docker compose up -d`。
10. 给客户发放:admin 建用户(按需填 `valid_until` 有效期)→ 勾进受限项目的授权用户 → 把链接 + 账号发给客户。

## 双语声明

平台外壳(导航、登录、卡片框架、案例小节标题)走 Django gettext,中文在 `locale/zh_Hans/LC_MESSAGES/django.po`;项目内容来自代码声明与 DB,gettext 管不到,因此用显式的 `_zh` 字段。

- 判定顺序:cookie `anthology_lang`(导航栏 `EN / 中文` 显式切换)→ 浏览器 `Accept-Language` → 默认英文。URL 不变,**没有 `/zh/` 前缀**,canonical / sitemap / OG / JSON-LD / 公开 API 一律英文单 URL。
- 声明的字段(`anthology_meta.py`、`gallery/external/*.py`):`title_zh`、`summary_zh`、`tags_zh`、`CaseStudy.problem_zh` / `solution_zh` / `stack_zh` / `results_zh` / `screenshots_zh`。全部可选。
- 回退是**逐字段**的:某项没写中文就显示英文;`tags` 与 `screenshots` 按整个列表回退(不混排),所以 `screenshots_zh` 必须与英文同长度、同顺序、只换 caption。
- `sync_projects` 把 `_zh` 与英文字段一起 upsert(代码管内容,admin 管可见性);删除声明里的中文会在下次 sync 清空 DB 字段,重复 sync 幂等。
- demo 内部业务页面与路径挂载的外部应用本体**不在平台翻译范围**——它们自己的界面自己负责。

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
       # 中文展示内容全部可选,逐字段回退英文(见「双语声明」)。
       title_zh="我的应用",
       summary_zh="……",
       tags_zh=("地图",),
       case_study=CaseStudy(
           problem="...", solution="...", stack="A\nB", results="A\nB",
           screenshots=(("cases/my-app/main.png", "The main screen"),),
           problem_zh="……", solution_zh="……", stack_zh="A\nB", results_zh="A\nB",
           screenshots_zh=(("cases/my-app/main.png", "主界面"),),
       ),
   )
   ```

   `sync_projects` 自动发现该包下的模块;规则与 demo 相同 —— title/summary/tags/地址/案例内容以代码为准,visibility/授权/is_active 以 admin 为准;slug 跨 demo 与外部声明必须唯一,冲突时双方都跳过并在命令输出里报错。
2. **地址的两种形式**(校验失败的声明会被跳过并说明原因):
   - `https://` 绝对地址:跳转模式(新标签打开,卡片按钮 "Live demo ↗")或跨源嵌入(需 `embed=True` 且目标 https)。
   - 站内路径(以单个 `/` 开头,如 `/ext/my-app/`):应用挂在平台入口 nginx 的子路径下,走统一登录(见下)。`//host`、`/\host`、`http://` 嵌入一律拒绝。
3. **案例截图**:存 `static/cases/<slug>/`,每张 ≤ 300KB、每个项目 2–4 张,长边 ≤ 1600(PNG 超预算就转 JPEG);caption 用英文,界面是中文时在 caption 里注明;需要中文说明时按「双语声明」补 `screenshots_zh`(同图同序,只换 caption)。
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

### 静态页 demo(最快接入)

零后端的纯静态页面(单文件 HTML、内联 CSS/JS、无构建链)不必写成 Django app,也不必单独部署:整包放进 `static/demos/<slug>/`,配一份外部项目声明即可,`./deploy.sh` 一次上线 —— 构建时 collectstatic 收走文件,容器入口自动 `sync_projects` 出卡片。不动路由、不动 nginx(入口 nginx 已把 `/static/` 一并转给容器内 whitenoise)。

1. 页面放入 `static/demos/<slug>/`(入口文件建议命名 `index.html`;HTML 引用自身目录内资源用相对路径)。
2. 声明 `gallery/external/<slug_下划线>.py`,`url` 指向入口 HTML 的站内路径(如 `/static/demos/<slug>/index.html`),`initial_visibility="public"`。多入口(如手机版专页)用 `links=(("Mobile demo", "/static/demos/<slug>/mobile.html"),)` 加可选 `links_zh`(条数须与 `links` 一致,整组回退)。
3. `./deploy.sh` → 卡片出现,入口经 `/go/<slug>/` 302 到页面;直链即 `https://anthology.lumiq.top/static/demos/<slug>/<page>.html`。

边界(参考 `gallery/external/datong_shuidao.py`):

- **只有 public 可选**:admin 改可见性只会藏卡片与跳转入口,`/static/` 文件地址本身恒公开。需要非公开的页面请走常规 demo app(`project_access_required`)。
- 不进 sitemap(外部项目本就不进);URL 带 `/static/demos/` 前缀,介意则日后迁移到带权限的静态页视图。
- 服务器上不上传任何文件,页面随仓库走;下线 = 删目录 + 删声明。
