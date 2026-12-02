# 部署与运维(腾讯云 ECS,单容器 + SQLite)

← 返回 [README](../README.zh-CN.md)

## 拓扑

```text
Browser -> nginx :443 (certbot) -> 127.0.0.1:7991 -> web container -> Django
                                              |
                                              +-> ./data/db.sqlite3
```

- 生产机房使用腾讯云 ECS,与 `lumiq.top` 的备案接入商一致。
- 宿主 nginx 负责 TLS 终止;web 容器只监听回环地址 `127.0.0.1:7991`。
- SQLite 文件通过 `./data:/app/data` bind mount 持久化,pull/rebuild 不丢。
- 部署入口只有服务器内的 `./deploy.sh`;本机不再 rsync/scp,也没有 SSH 包装脚本。

## 首次部署

### 1. Preflight

在腾讯云 ECS 上确认:

```bash
git --version
docker --version
docker compose version
nginx -v
certbot --version
free -h
df -h
```

确认宿主已有 nginx/certbot,并保留现有站点配置。新增 Anthology 时只增加独立 server block,不要覆盖其他 `lumiq.top` 子域名。

### 2. 服务器内 clone

```bash
sudo mkdir -p /opt/anthology
sudo chown "$USER":"$USER" /opt/anthology
git clone <repository-url> /opt/anthology
cd /opt/anthology
mkdir -p data backups
```

`deploy.sh` 要求当前目录是真实 git checkout,且当前分支已配置 upstream;否则会直接失败,避免把非 git 工作树误当部署源。

### 3. 配置环境变量

```bash
cp .env.example .env
chmod 600 .env
```

生产环境至少配置:

```dotenv
DEBUG=0
SECRET_KEY=<long-random-string>
ALLOWED_HOSTS=anthology.lumiq.top,127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS=https://anthology.lumiq.top
CANONICAL_ORIGIN=https://anthology.lumiq.top
ICP_FILING_NUMBER=<lumiq.top 的 ICP 备案号>
```

`DEBUG=0` 时 Secure cookie 默认开启,不要再设置 `SESSION_COOKIE_SECURE=0` / `CSRF_COOKIE_SECURE=0`。LLM provider key 与 demo token 按实际需要追加。

### 4. 首次构建与启动

```bash
./deploy.sh
docker compose exec web python manage.py createsuperuser
```

脚本顺序:

```text
git pull --ff-only
  -> web 运行时 SQLite backup API 快照
  -> anthology:latest tag 为 anthology:previous
  -> docker compose build web
  -> 容器内全量测试
  -> docker compose up -d web
  -> http://127.0.0.1:7991/healthz/ 200
```

**测试失败不会执行 up。** `deploy.sh` 不接受 `--skip-tests`。

### 5. nginx + certbot

为 `anthology.lumiq.top` 增加独立 nginx server block,反代到 `http://127.0.0.1:7991`,并透传 `Host` 与 `X-Forwarded-Proto`。证书由 certbot 签发;修改后必须执行:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

不要修改现有站点的 server block 或证书。DNS 切换前先确认新服务器上的严格 HTTPS 健康检查通过。

## 日常再部署(周频、手动)

```bash
ssh <tencent-host>
cd /opt/anthology
./deploy.sh
```

脚本会先 `git pull --ff-only`,再备份、构建、测试、启动与健康检查。若构建、测试、启动或健康检查失败:

1. 将 `anthology:previous` 重新 tag 为 `anthology:latest`。
2. 执行 `docker compose up -d --no-build web`。
3. 打印本次 SQLite 备份路径与迁移警告。

**回滚只回滚镜像。** 容器入口可能已经执行 `migrate`,SQLite 不会随镜像自动回滚;是否恢复备份由人工判断。

## 备份与恢复

每日备份(保留最近 14 份):

```bash
# crontab -e:每天 04:00 备份
0 4 * * * cd /opt/anthology && ./scripts/backup_db.sh >> backups/cron.log 2>&1
```

恢复演练:

```bash
docker compose stop web
docker compose cp backups/anthology_<stamp>.sqlite3 web:/app/data/db.sqlite3
docker compose start web
```

恢复前确认已停止 web,避免运行中的 SQLite 连接覆盖恢复文件。

## 故障排查

- `docker compose ps` / `docker compose logs -f web` 查看容器状态。
- `curl -fsS http://127.0.0.1:7991/healthz/` 验证容器内服务。
- 严格 HTTPS 验证:`curl -fsS https://anthology.lumiq.top/healthz/`。
- 数据文件在宿主机 `./data/db.sqlite3`;403/500 优先查 `.env` 的 `ALLOWED_HOSTS`、nginx 反代与容器日志。
- `.dockerignore` 排除 `data/`、`.env` 与 `backups/`,生产 SQLite 和密钥不会进入镜像构建上下文。
