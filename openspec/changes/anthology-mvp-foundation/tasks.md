# Tasks

## 1. 项目骨架

- [x] 1.1 初始化 Django 项目 `anthology`(settings 按 env 读取:DEBUG/SECRET_KEY/DATABASE_URL/ALLOWED_HOSTS/CORS 白名单),新增 `requirements.txt`(Django、gunicorn、whitenoise、psycopg、httpx、django-cors-headers);验证:`python manage.py check` 通过且 `manage.py migrate`(SQLite 开发库)成功
- [x] 1.2 创建 apps:`common`(权限工具与 meta 注册)、`gallery`、`llm_gateway`、`demos/hello_llm`,加入 INSTALLED_APPS;验证:`manage.py check` 通过且各 app 的 migrations 可生成
- [x] 1.3 基础模板 `base.html` + 视觉主题:Bootstrap 5.3(dark)本地 vendor 进 `static/vendor/` + 自定义 `theme.css`(深色科技感:渐变强调色/卡片 hover/等宽点缀;导航 + 登录状态 + 响应式);验证:首页返回 200,手机宽度视口布局正常,页面源码无外部 CDN 引用
- [x] 1.4 健康检查端点 `/healthz/`;验证:curl 该端点返回 200
- [x] 1.5 admin 现代主题 django-unfold 接入(可裁剪任务:若与当前 Django 版本冲突或干扰既有 admin 配置则裁剪并标注原因,退回默认 admin);验证:admin 以新主题渲染,Project/用户管理功能正常

## 2. Project 模型与 demo 接入机制

- [x] 2.1 `gallery.Project` 模型(slug、title、summary、tags、visibility 三档 choice、restricted users/groups M2M、is_active)并在 admin 注册(visibility 与授权可编辑);验证:admin 后台可创建/修改 Project
- [x] 2.2 demo 元数据声明协议:约定 app 内 `anthology_meta.py`,实现 `sync_projects` 管理命令将声明 upsert 进 Project(title/summary/tags 以代码为准,visibility/授权保留 DB 已有值);验证:为 hello_llm 声明 meta 后运行命令,Project 出现;重复运行不产生重复行
- [x] 2.3 权限工具 `project_access_required(slug)`(public 放行;authenticated 未登录重定向登录页且回跳;restricted 授权判定,无权 404),附权限矩阵单元测试(匿名/登录无权/登录有权 × 三档);验证:测试全部通过
- [x] 2.4 Gallery 首页视图 + 模板(按可见性过滤的卡片:标题/简介/tags/入口链接,含空状态;卡片遵循平台主题并含 hover 反馈,移动端单列自适应);测试:匿名仅见 public、登录无权者不见 restricted;验证:测试通过且首页渲染正常

## 3. 认证与访问控制

- [x] 3.1 登录页(Django auth LoginView + 自定义模板,支持 next 回跳)与退出登录;测试:有效凭据登录成功、无效凭据提示且不区分用户名/密码错误、全站无注册入口;验证:测试通过
- [x] 3.2 直链强制执行集成测试:匿名访问 authenticated/restricted demo URL → 302 登录页,登录后回到原目标;已登录无权访问 restricted → 404;验证:测试通过
- [x] 3.3 账号有效期:`User` 可空 `valid_until`(admin 可编辑)+ 登录校验与请求期会话校验(过期账号无法登录、既有会话按匿名处理);验证:测试覆盖过期账号登录被拒、过期会话访问受限项目被重定向、有效期内正常

## 4. 示例 demo(hello_llm 页面部分)

- [x] 4.1 按接入规范实现 `demos/hello_llm`:meta 声明、URL 挂载 `/demos/hello-llm/`、经权限工具的模板页;其聊天面板做成 `common` 里的可复用 include(原生 fetch 流式渲染 + 加载态/错误态/429 提示,无构建链)——它是后续所有 demo 的质量地板;验证:该页按可见性规则响应,Gallery 自动出现其卡片(不改动 Gallery 代码),流式对话渲染正常
- [x] 4.2 demo 隔离测试:构造一个抛异常的 demo 视图,断言平台首页与其它 demo 页面仍 200;验证:测试通过

## 5. LLM 网关:token 鉴权

- [x] 5.1 `llm_gateway.ApiToken` 模型(仅存 SHA-256 hash、`sk-anth-` 前缀生成、绑定 Project、RPM 限额、active 可吊销)+ admin(明文仅创建时显示一次);验证:admin 可创建并吊销 token,数据库中不存在明文
- [x] 5.2 `/api/llm/v1/chat/completions` 端点骨架 + Bearer 鉴权(缺失/无效/已吊销 → 401,OpenAI 错误格式);验证:测试覆盖三种拒绝路径与有效 token 进入处理逻辑
- [x] 5.3 `ApiToken` 可空 `valid_until`(过期等同吊销,admin 可编辑);验证:测试(过期 token 调用返回 401 且不触上游、有效期内正常)

## 6. LLM 网关:转发、重试与流式

- [x] 6.1 上游 provider 配置(settings/env 注入 base_url/api_key/模型清单)+ `OpenAICompatibleUpstream` adapter(httpx);验证:MockTransport 单测下成功返回上游响应
- [x] 6.2 重试逻辑:网络错误/上游 5xx 按可配置次数指数退避重试,4xx 不重试;验证:MockTransport 单测(先 5xx 后成功、持续失败返回错误、4xx 仅调用一次)
- [x] 6.3 非流式 JSON 透传与流式 SSE 透传(OpenAI 格式);验证:MockTransport 单测两种模式
- [x] 6.4 项目 ↔ 上游 provider/模型绑定(DB 配置 + admin 编辑),按 token 所属项目路由上游;断言任何响应不含上游 API key;验证:测试(两项目配不同上游各自成功)
- [x] 6.5 Anthropic 原生协议 adapter(已裁剪 2026-11-28:当前无投标 demo 需要 Anthropic 原生协议,OpenAI 兼容 adapter 已覆盖 OpenAI/DeepSeek/Qwen/Kimi/GLM 等主流上游;首个需要 Anthropic 的投标出现时以独立变更补齐)

## 7. 限流与用量

- [x] 7.1 DB 计数窗限流(每 token×分钟窗口原子自增,RPM 按 token 配置,超限返回 429 OpenAI 错误格式且不触发上游调用);验证:测试(超限 429、另一未超限 token 不受影响)
- [x] 7.2 用量记录(每次调用落一条:token/项目/模型/token 消耗/耗时/结果状态)+ admin 列表与按项目聚合视图;验证:测试(成功与失败调用均产生记录)且 admin 页面可见

## 8. CORS 与外部前端

- [x] 8.1 django-cors-headers 接入:env 白名单来源、放行 Authorization 头;验证:测试(白名单来源响应携带 CORS 头,未配置来源不携带)

## 9. 部署与文档

- [x] 9.1 Dockerfile(多阶段 + gunicorn + collectstatic/whitenoise)、docker-compose.yml(web + postgres + caddy,各服务 `restart: always`)、Caddyfile(anthology.lumiq.top 自动 HTTPS)、.env.example;验证:`docker compose config` 校验通过,本地起栈后 `/healthz/` 返回 200
- [x] 9.2 README:本地开发流程、首次部署步骤(对应 design 的 Migration Plan)、日常再部署流程(ssh → pull → build → 容器内跑全量测试 → up -d,测试失败则不 up)、新增投标 demo 的接入 checklist(meta 声明 → 挂载 → admin 调权限 → 发放账号/token,发放时按需填有效期);验证:按 README 从零 clone 到起栈完整走一遍可复现
- [x] 9.3 Postgres 每日备份:pg_dump 备份脚本与 cron(或 compose 内备份服务),保留策略写入 README;验证:手动执行备份产出 dump 文件,并在本地验证可恢复(restore 冒烟)

## 10. 端到端冒烟

- [x] 10.1 在 compose 栈完成全链路冒烟:Gallery 卡片 → 登录 → hello_llm 页面 → OpenAI SDK 指向网关完成非流式与流式调用 → 触发限流得 429 → admin 查看用量记录;验证:冒烟清单逐项通过并记录结果

## Workflow follow-up

- 归档前核对 4 个 capability spec 的全部场景均有对应测试或人工验证记录。
- 上线后接入首个 EdgeOne 前端时,将其域名加入 CORS 白名单(运维动作,非代码任务)。
- 实施时同步更新 AGENTS.md(有效期、视觉主题、再部署流程相关段落)。
