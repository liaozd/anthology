# 部署与运维(VPS,单容器 + SQLite)

← 返回 [README](../README.zh-CN.md)

## 拓扑

一个 web 容器(`7991:8000`),SQLite 文件落在宿主机 `./data/db.sqlite3`(bind mount,pull/rebuild 不丢),TLS 之后由 EdgeOne/前置网关终结。

## 首次部署

1. DNS/前置网关指向 VPS 的 7991 端口;VPS 安装 Docker Engine + Compose 插件。
2. clone 仓库,`cp .env.example .env` 并填写:`SECRET_KEY`、`ALLOWED_HOSTS`(含实际访问的 host/IP)、需要的 LLM key 等。
3. `./deploy.sh` —— pull → build → 全量测试 → up → 健康检查(`--skip-tests` 可跳过测试)。
4. `docker compose exec web python manage.py createsuperuser`。
5. 打开 `http://<host>:7991/admin/`,确认 Project 元数据已同步,按需创建 `ApiToken`。
6. 冒烟:首页 Gallery → 登录 → `/demos/hello-llm/` → 对话面板;`/demos/vosynverse/` → 播放/字幕/翻译。

## 日常再部署(周频、手动)

```bash
ssh <vps>
cd anthology && ./deploy.sh    # pull → build → test → up,测试失败自动中止
```

**铁律:测试失败不 up(deploy.sh 已内置)。** 回滚:`git checkout <旧tag>` 后重跑 `./deploy.sh`;SQLite 文件在 `./data/` 卷上,重建容器不动数据。

### 从本机一键部署(rsync 方式)

服务器上不落 git 仓库时,在本机工作区一键同步并部署:

```bash
./deploy_remote.sh               # rsync 工作树 → 远端 build → test → up → 健康检查
```

目标主机从本机 `~/.ssh/config` 别名解析(默认 `anthology`,可用 `ANTHOLOGY_SSH_HOST=<别名|user@host>` 覆盖)——**仓库内不保存任何服务器地址**。服务端 `.env`、`./data/`(SQLite)与 `backups/` 不在同步范围,重复执行安全;`--skip-tests` 透传给远端 `deploy.sh`。

## 备份与恢复

每日备份(手动脚本,cron 行示例见下):

```bash
# crontab -e:每天 04:00 备份,保留最近 14 份
0 4 * * * cd /path/to/anthology && ./scripts/backup_db.sh >> backups/cron.log 2>&1
```

恢复演练(务必上线后做一次):

```bash
docker compose stop web
docker compose cp backups/anthology_<stamp>.sqlite3 web:/app/data/db.sqlite3
docker compose start web
```

## 故障排查

- `docker compose ps` 看栈状态;`docker compose logs -f web`。
- `/healthz/` 返回 `{"status": "ok"}` 即 web 正常。
- 数据文件在宿主机 `./data/db.sqlite3`;容器内 403/500 优先查 `logs web` 与 `.env` 的 `ALLOWED_HOSTS`。
