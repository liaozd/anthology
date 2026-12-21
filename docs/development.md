# 本地开发

← 返回 [README](../README.zh-CN.md)

依赖用 [uv](https://docs.astral.sh/uv/) 管理(`pyproject.toml` + `uv.lock`,安装:`brew install uv` 或 `pip install uv`):

```bash
uv sync                                      # 依据 uv.lock 创建/同步 .venv
uv run manage.py migrate                     # 默认 SQLite
uv run manage.py compilemessages             # 编译中文目录(需系统 gettext:brew install gettext)
uv run manage.py createsuperuser
uv run manage.py sync_projects               # 把 demo 声明 upsert 进 gallery
uv run manage.py runserver
```

常用命令:

| 命令 | 用途 |
|---|---|
| `uv run manage.py test` | 全量测试 |
| `uv run manage.py sync_projects` | demo 声明 → `gallery.Project`(重复运行幂等) |
| `uv run manage.py compilemessages` | `locale/**/*.po` → `.mo`(`.mo` 不入库,Docker 构建期自动编译) |
| `uv run manage.py check` | 部署前自检 |
| `uv add <pkg>` / `uv lock --upgrade` | 增删/升级依赖(改 pyproject 后提交 uv.lock) |

新增中文界面文案:模板里写英文 `{% translate "..." %}`,再把中文补进 `locale/zh_Hans/LC_MESSAGES/django.po`(约定见 AGENTS.md「语言约定」);项目卡片/案例的中文内容改声明里的 `*_zh` 字段,见 [demo-onboarding.md](demo-onboarding.md)「双语声明」。
