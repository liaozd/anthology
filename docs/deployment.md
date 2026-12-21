# 部署与运维(腾讯云 ECS,单容器,宝塔 nginx)

← 返回 [README](../README.zh-CN.md)

## 拓扑

```text
Browser -> 宝塔 nginx :443 (TLS) -> 127.0.0.1:7991 -> web container -> Django
                                               |
                                               +-> DATABASE_URL 指向的数据库(SQLite 文件或 PostgreSQL)
```

- 生产机房为腾讯云 ECS,与 `lumiq.top` 的备案接入商一致;阿里云机对域名流量做备案拦截,不能承载本域名。
- 入口 nginx 由宝塔管理:TLS 终止、HTTP→HTTPS 跳转与证书续签都在面板里;反代到应用的那一段用仓库里的 `deploy/nginx/bt-panel-proxy.conf`。非宝塔环境用同目录的 `deploy/nginx/anthology.conf`(完整 server 块)。
- web 容器只监听回环地址 `127.0.0.1:7991`,不直接对外。
- 部署入口只有服务器内的 `./deploy.sh`;本机不再 rsync/scp,也没有 SSH 包装脚本。

## 入口 nginx

两个文件都不含服务器地址与密钥,可随公开仓库分发:

- **宝塔**:在面板建站并签发证书后,把 `deploy/nginx/bt-panel-proxy.conf` 里的 `location` 块粘到站点配置的 `server {}` 内(最后的 `}` 之前),`nginx -t` 后重载。要点:`^~` 前缀让请求绕过面板自带的静态文件正则 location(否则 `/static/*` 会从站点根目录读文件而 404);`proxy_cache off` 覆盖面板全局的 `proxy_cache`;`proxy_buffering off` 与 300s 读超时保证 LLM 网关的 SSE 流式输出不被缓冲或掐断。
- **原生 nginx + certbot**:把 `deploy/nginx/anthology.conf` 放进 `conf.d` / `sites-enabled`,改证书路径与 ACME webroot。
- 应用依赖两个代理头:`Host` 与 `X-Forwarded-Proto`(Django 的 `SECURE_PROXY_SSL_HEADER` 据此生成 https 链接)。

## 首次部署

### 1. Preflight

服务器上确认:

```bash
git --version && docker --version && docker compose version && curl --version
free -h && df -h /
```

构建镜像需要访问 Docker Hub、ghcr.io 与 PyPI;内存紧张的机器在构建前先确认余量。

### 2. 服务器内 clone

```bash
mkdir -p /root/git-repos
git clone https://github.com/liaozd/anthology.git /root/git-repos/anthology
cd /root/git-repos/anthology
```

`deploy.sh` 要求当前目录是真实 git checkout 且当前分支已配置 upstream;否则直接失败。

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
```

- `127.0.0.1` 必须留在 `ALLOWED_HOSTS` 里:`deploy.sh` 的健康探测打的就是它。
- `DEBUG=0` 时 Secure cookie 默认开启,不要再设置 `SESSION_COOKIE_SECURE=0` / `CSRF_COOKIE_SECURE=0`。
- LLM provider key 与 demo token 按实际需要追加。

### 4. 数据库

默认 SQLite(文件经 `./data` bind mount 持久化,零外部依赖)。要换 PostgreSQL 时设置:

```dotenv
DATABASE_URL=postgres://user:password@host:5432/dbname?sslmode=require
```

- 连接地址必须是**容器内可达**的地址:容器里的 `localhost` 不是宿主机,本机数据库请用宿主机的内网或网桥地址。
- 角色需要在该库建表的权限;PostgreSQL 15+ 还需要对 `public` schema 的 `CREATE` 权限(库的所有者天然满足)。
- 走公网连数据库时加上 `?sslmode=require`(query 参数会原样交给 libpq),并预期每次建连多几跳往返 —— PostgreSQL 默认已开启连接复用(`DB_CONN_MAX_AGE`,默认 60 秒)。
- `./deploy.sh` 的全量测试始终跑在内存 SQLite 上,不会碰生产库(不会在 PostgreSQL 上创建 `test_` 库)。

### 5. 首次构建与启动

```bash
./deploy.sh
docker compose exec web python manage.py createsuperuser
```

脚本顺序:

```text
git pull --ff-only
  -> web 运行中则先做一次数据库备份
  -> anthology:latest tag 为 anthology:previous
  -> docker compose build web
  -> 容器内全量测试(内存 SQLite)
  -> docker compose up -d web
  -> http://127.0.0.1:7991/healthz/ 200
```

**测试失败不会执行 up。** `deploy.sh` 不接受任何参数。

### 6. 入口 nginx

按上面"入口 nginx"一节把反代配置交给 nginx,然后:

```bash
nginx -t && nginx -s reload
curl -fsS https://anthology.lumiq.top/healthz/
```

## 路径挂载外部应用与统一登录

把独立部署的应用挂在 `https://anthology.lumiq.top/ext/<slug>/` 下,由平台登录统一把关:访客只有平台账号,应用自身不需要登录。配置在仓库的 `deploy/nginx/bt-panel-ext-app.conf`(不含任何服务器地址),与 `bt-panel-proxy.conf` 一起放进站点 `server {}`(宝塔:站点的扩展目录 `/www/server/panel/vhost/nginx/extension/anthology.lumiq.top/`,面板在 server 块内 include 它;原生 nginx:放进 `anthology.conf` 的 443 server 块)。

```bash
nginx -V 2>&1 | grep -o http_auth_request_module    # 必须有输出
```

要点:

- **整段路径受保护**:location 用 `^~ /ext/<slug>/` 前缀匹配。`^~` 让它优先于面板或其它正则 location 的静态文件规则(否则 `/ext/<slug>/static/*` 会从站点根目录读文件而 404,宝塔管理的站点尤其如此)。
- **鉴权转发**:`auth_request` 对每个请求向应用自身的 `/_anthology_auth/<slug>`(internal,转发到 `127.0.0.1:7991/internal/auth/<slug>/`)发子请求:204 放行、401 → `302 /accounts/login/?next=<原地址>`、403 → 404(不泄露存在性,与全站规则一致)。鉴权端点 `Cache-Control: no-store`,判定实时生效(admin 改授权立即生效)。
- **上游地址不进仓库**:每个应用一个变量,由服务器本地文件设置,例如扩展目录下的 `ext-upstreams.local.conf`:`set $anthology_ext_tankhop "<上游IP>:<端口>";`。上游一侧只放行本机地址(主机防火墙 DOCKER-USER 或应用自己的网关做 allow/deny),不要把上游端口裸露在公网。发往上游的 `Host` 用裸地址时,应用须把该地址列入自己的 `ALLOWED_HOSTS`(域名 Host 在该网络上会被备案拦截)。
- **转发细节**:发往上游的 `Host` 用裸地址(不带域名);`X-Forwarded-Proto` 透传;应用不依赖平台 cookie 时把 `Cookie` 头清空;WebSocket / SSE 应用补 `Upgrade` / `Connection "upgrade"` 头。
- **可选的鉴权短缓存**(高流量应用才需要):http 级 `proxy_cache_path /var/cache/nginx/auth keys_zone=auth:1m;`,鉴权转发 location 里 `proxy_cache auth; proxy_cache_key "$cookie_sessionid$uri"; proxy_cache_valid 204 10s;`,只缓存放行结果约 10 秒 —— 代价是 admin 撤销授权后最多 10 秒才生效。
- 应用须支持子路径部署(相对路径或脚本名设置),见 docs/demo-onboarding.md。

应用侧改完、配置放好后:

```bash
nginx -t && nginx -s reload
curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" https://anthology.lumiq.top/ext/<slug>/     # 未登录:302 到登录页
curl -s -o /dev/null -w "%{http_code}\n" https://anthology.lumiq.top/internal/auth/<slug>/           # 未登录:401(浏览器登录后应为 204)
```

登录后直接访问原地址应回到应用页面;已登录但未被授权的账号得到 404。

## 日常再部署(周频、手动)

```bash
ssh <server>
cd /root/git-repos/anthology
./deploy.sh
```

脚本会先 `git pull --ff-only`,再备份、构建、测试、启动与健康检查。若构建、测试、启动或健康检查失败:

1. 将 `anthology:previous` 重新 tag 为 `anthology:latest`。
2. 执行 `docker compose up -d --no-build web`。
3. 打印本次备份路径与迁移警告。

**回滚只回滚镜像。** 容器入口可能已经执行 `migrate`,数据库不会随镜像自动回滚;是否恢复备份由人工判断。

## 备份与恢复

`scripts/backup_db.sh` 按数据库引擎自适应,输出 `backups/anthology_<时间戳>.*`,保留最近 14 份:

- SQLite:容器内用 sqlite3 backup API 生成一致性快照 → `.sqlite3`。
- PostgreSQL:`manage.py dumpdata`(自然键) → `.json`。连接串不出容器,脚本只读取 scheme 判断。

每日备份:

```bash
# crontab -e:每天 04:00 备份
0 4 * * * cd /root/git-repos/anthology && ./scripts/backup_db.sh >> backups/cron.log 2>&1
```

恢复演练:

```bash
# SQLite
docker compose stop web
docker compose cp backups/anthology_<stamp>.sqlite3 web:/app/data/db.sqlite3
docker compose start web

# PostgreSQL(⚠ flush 会清空全部数据表,仅在恢复时使用)
docker compose exec web python manage.py flush --noinput
docker compose cp backups/anthology_<stamp>.json web:/tmp/restore.json
docker compose exec web python manage.py loaddata /tmp/restore.json
```

SQLite 恢复前确认已停止 web,避免运行中的连接覆盖恢复文件。

## 故障排查

- `docker compose ps` / `docker compose logs -f web` 查看容器状态。
- `curl -fsS http://127.0.0.1:7991/healthz/` 验证容器内服务(该探测不查数据库)。
- 严格 HTTPS 验证:`curl -fsS https://anthology.lumiq.top/healthz/`。
- SQLite 数据文件在宿主机 `./data/db.sqlite3`;403/500 优先查 `.env` 的 `ALLOWED_HOSTS`、nginx 反代与容器日志。
- `.dockerignore` 排除 `data/`、`.env` 与 `backups/`,生产数据和密钥不会进入镜像构建上下文。
- 不要在服务器上启用 compose 的 `smoke` profile(`mock` 服务会把 9000 端口发布到所有网卡)。
