# Anthology

投标演示聚合平台([anthology.lumiq.top](https://anthology.lumiq.top)):Gallery 卡片展示各投标 demo + 统一 OpenAI 兼容 LLM 网关。Django 单体 + templates,无前端构建链,单 VPS Docker Compose 部署。

架构决策与设计细节见 `openspec/changes/anthology-mvp-foundation/design.md`(D1–D8)。

## 本地开发

依赖用 [uv](https://docs.astral.sh/uv/) 管理(`pyproject.toml` + `uv.lock`,安装:`brew install uv` 或 `pip install uv`):

```bash
uv sync                                      # 依据 uv.lock 创建/同步 .venv
uv run manage.py migrate                     # 默认 SQLite
uv run manage.py createsuperuser
uv run manage.py sync_projects               # 把 demo 声明 upsert 进 gallery
uv run manage.py runserver
```

常用命令:

| 命令 | 用途 |
|---|---|
| `uv run manage.py test` | 全量测试 |
| `uv run manage.py sync_projects` | demo 声明 → `gallery.Project`(重复运行幂等) |
| `uv run manage.py check` | 部署前自检 |
| `uv add <pkg>` / `uv lock --upgrade` | 增删/升级依赖(改 pyproject 后提交 uv.lock) |

## 首次部署(VPS)

1. DNS `anthology.lumiq.top` → VPS IP;VPS 安装 Docker Engine + Compose 插件。
2. clone 仓库,`cp .env.example .env` 并填写:`SECRET_KEY`、`POSTGRES_PASSWORD`、`ALLOWED_HOSTS`、需要的 LLM key 等。
3. `docker compose up -d --build`(web 容器自动执行 migrate + collectstatic)。
4. `docker compose exec web python manage.py createsuperuser`。
5. 打开 `https://anthology.lumiq.top/admin/`(Caddy 自动签发 HTTPS 证书),确认 Project 元数据已同步,按需创建 `ApiToken`。
6. 冒烟:首页 Gallery → 登录 → `/demos/hello-llm/` → 对话面板;`/demos/vosynverse/` → 播放/字幕/翻译。

## 日常再部署(周频、手动)

```bash
ssh <vps>
cd anthology && git pull
docker compose build
docker compose run --rm web python manage.py test    # 全量测试,失败则停止!
docker compose up -d                                 # 只替换 web 容器
```

**铁律:测试失败不 `up`。** 回滚 = 上一镜像 tag:`docker compose images` → `docker tag` / 重新 `up` 旧构建;Postgres 数据卷独立于 web 容器,升级不动卷。

## 新增投标 demo 接入 checklist

1. 在 `demos/` 下新建 app(复制 `demos/hello_llm/` 作为模板),`apps.py` 的 `name` 用 `demos.<slug_下划线>`。
2. 写 `anthology_meta.py`:`DemoMeta(slug, title, summary, tags, url_prefix="/demos/<slug>/", initial_visibility)`。
3. `demos.<app>.urls` 定义路由,在 `anthology/urls.py` 加一行 `path("demos/<slug>/", include(...))`。
4. 页面继承 `base.html` 即得平台主题;聊天面板 `{% include "common/chat_panel.html" with endpoint="..." %}` + `chat.js` 直接复用。
5. 权限:视图加 `@project_access_required("<slug>")`(三档判定统一在 `common/permissions.py`,不要在 demo 里自己写权限)。
6. LLM 调用:一律经 `llm_gateway.client.stream_chat_completions`(demo 禁止直接调上游;demo 之间禁止互相 import)。
7. 部署后:admin 里 `sync_projects` 已 upsert 项目 → 按需改可见性/授权 → 创建 `ApiToken`(明文只显示一次)→ 把明文写入 `.env` 的 `<DEMO>_GATEWAY_TOKEN`(如 `HELLO_LLM_GATEWAY_TOKEN`)→ `docker compose up -d`。
8. 给客户发放:admin 建用户(按需填 `valid_until` 有效期)→ 勾进受限项目的授权用户 → 把链接 + 账号发给客户。

## 限流 / token / 用量

- Token:`sk-anth-` 前缀,DB 只存 SHA-256 hash;支持 RPM 限额、有效期、吊销。
- 限流:每 token × 每分钟计数窗,超限 429(OpenAI 错误格式),不触上游。
- 用量:每次调用落一条记录,admin → Usage records 可查,`/admin/llm_gateway/usagerecord/by-project/` 按项目聚合。
- 上游 provider:env 配 `LLM_<NAME>_API_KEY` 即启用;项目 ↔ provider/model 绑定在 admin 的 Project LLM configs 中配置。上游 key 永不出现在响应里。

## 备份与恢复

每日备份(手动脚本,cron 行示例见下):

```bash
# crontab -e:每天 04:00 备份,保留最近 14 份
0 4 * * * cd /path/to/anthology && POSTGRES_USER=anthology POSTGRES_DB=anthology ./scripts/backup_db.sh >> backups/cron.log 2>&1
```

恢复演练(务必上线后做一次):

```bash
docker compose exec -T db psql -U anthology -d anthology < backups/anthology_<stamp>.sql
```

## 故障排查

- `docker compose ps` 看栈状态;`docker compose logs -f web`。
- `/healthz/` 返回 `{"status": "ok"}` 即 web 正常。
- Caddy 证书失败常见于 80/443 未开放或 DNS 未生效,`docker compose logs caddy`。
