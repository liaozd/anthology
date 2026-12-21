# Tasks

## 1. 语言基础设施

- [x] 1.1 配置 Django i18n:`LANGUAGE_CODE="en"`、`LANGUAGES` 仅含 `en` 与 `zh-hans`、`LOCALE_PATHS`、项目前缀语言 cookie(如 `anthology_lang`)与生产 Secure/SameSite 策略,并加入 `LocaleMiddleware`;验证:`manage.py check` 通过,测试覆盖 cookie 优先于 `Accept-Language`、首次中文 `Accept-Language` 激活 `zh-hans`、不支持语言回退 `en`
- [x] 1.2 接入 Django `set_language` POST 路由与 navbar `EN / 中文` 切换控件;验证:测试覆盖切换到 `zh-hans` / `en` 后 cookie、原页面回跳,以及站外 `next` 被拒绝并回退安全默认页
- [x] 1.3 动态 HTML 响应补 `Vary: Accept-Language`,并让 `/admin/` 强制英文;验证:测试断言平台页面带 `Vary`,中文 cookie 下 admin 仍为英文
- [x] 1.4 创建 `locale/zh_Hans/LC_MESSAGES/django.po` 基础翻译并支持本地编译;验证:`uv run manage.py compilemessages` 成功,测试能加载 `zh-hans` 翻译

## 2. 平台外壳翻译

- [x] 2.1 将 `base.html`、`gallery/index.html`、`gallery/case_study.html`、`registration/login.html`、`gallery/embed.html`、`common/chat_panel.html` 中平台固定文案接入 gettext,并补齐中文 `.po`;验证:中英文测试断言导航、登录/退出、Gallery 空状态、Open demo/Live demo、Case study、案例小节标题、Send 等文案
- [x] 2.2 `<html lang>` 改为当前激活语言;验证:中文请求断言 `lang="zh-hans"`,英文请求断言 `lang="en"`,并更新既有 SEO lang 测试
- [x] 2.3 canonical、sitemap、OG、Twitter 与 JSON-LD 保持英文单 URL 边界;验证:中文 cookie / `Accept-Language` 请求下 canonical 不变、sitemap 不新增中文 URL、OG/Twitter/JSON-LD 仍为英文

## 3. 项目中文内容协议

- [x] 3.1 扩展 `common/registry.py`:`DemoMeta`、`ExternalProjectMeta`、`CaseStudy` 增加可选 `title_zh`、`summary_zh`、`tags_zh`、`problem_zh`、`solution_zh`、`stack_zh`、`results_zh`、`screenshots_zh`;验证:dataclass 默认值测试通过,既有英文声明无需改动即可构造
- [x] 3.2 `gallery.Project` 增加对应 `_zh` 字段与 migration,字段保持 `editable=False`;验证:`manage.py migrate` 成功,新字段默认空,admin 不提供中文内容编辑入口
- [x] 3.3 扩展 `sync_projects` 写入中文字段,并校验 `screenshots_zh` 与英文 `screenshots` 同长度、同顺序;验证:测试覆盖完整中文声明、重复同步幂等、未声明中文时字段为空、`screenshots_zh` mismatch 时声明被跳过并输出原因
- [x] 3.4 增加项目内容本地化回退 helper / display properties,按字段回退英文,tags 与 screenshots 按列表整体回退;验证:测试覆盖完整中文、部分中文、无中文三种情况,不出现空白或占位符
- [x] 3.5 更新 `docs/demo-onboarding.md`,说明中英文声明字段、可选性、截图 caption 对应关系与 sync 行为;验证:文档示例字段与 `common/registry.py` 一致,走查通过

## 4. Gallery / Case 双语渲染

- [x] 4.1 Gallery 首页卡片改用本地化 title、summary、tags;验证:中文活跃语言下卡片显示中文,英文活跃语言下显示英文,部分中文字段缺失时逐字段回退
- [x] 4.2 Case 页改用本地化 summary、problem、solution、stack、results 与 screenshots caption;验证:中英文案例页测试通过,partial fallback 不留空
- [x] 4.3 embed 宿主页平台栏本地化,但 iframe `src` 与外部应用本体不变;验证:中文请求下 embed bar 文案中文、iframe src 与英文请求一致

## 5. API 与翻译边界

- [x] 5.1 公开 API 继续返回英文字段且不随 `Accept-Language` 切换;验证:`Accept-Language: zh-Hans` 请求 `/api/v1/projects/` 与详情时 title/summary/tags 仍英文,`/api/schema.yaml` 不新增语言参数或中文字段
- [x] 5.2 保持 demo 内部业务页面与外部挂载应用本体不在本期翻译范围;验证:现有 demo 测试全绿,且 `demos/*/templates` 中除复用平台 chat panel 外未新增 gettext 翻译标记

## 6. 当前项目中文内容

- [x] 6.1 为 `demos/hello_llm/anthology_meta.py` 增加中文 title、summary、tags 与案例内容;验证:`sync_projects` 后中文首页卡片与 `/cases/hello-llm/` 显示中文,英文请求不受影响
- [x] 6.2 为 `demos/vosynverse/anthology_meta.py` 增加中文 title、summary、tags 与案例内容;验证:`sync_projects` 后中文首页卡片与 `/cases/vosynverse/` 显示中文,英文请求不受影响
- [x] 6.3 为 `gallery/external/tankhop.py` 增加中文 title、summary、tags 与案例内容;验证:`sync_projects` 后中文首页卡片与 `/cases/tankhop/` 显示中文,入口 URL 与 embed 行为不变
- [x] 6.4 为 `gallery/external/daxiao_calls.py` 增加中文 title、summary、tags、案例内容与中文截图 caption;验证:`sync_projects` 后中文案例页显示中文 caption,图片路径与英文声明一致

## 7. 构建、约定与集成验证

- [ ] 7.1 Docker builder 安装 gettext 并编译 `.po`,runtime 镜像使用编译后的 `.mo`;验证:`docker compose build web` 成功,容器内中文页面可渲染且最终运行镜像不依赖手工 compilemessages
- [x] 7.2 更新 `AGENTS.md` 与双语 README 的语言约定:平台展示层可中英双语,代码注释、公开 API 默认响应、admin 与 demo 内部业务文案仍以英文为主;验证:文档中不再声明“站点纯英文”,且新旧 README 对应段落一致
- [x] 7.3 集成验证:`uv run manage.py compilemessages`、`uv run manage.py check`、`uv run manage.py test` 全绿,并抽查首页、案例页、登录页、embed 页、API 在 `en` / `zh-hans` 下的行为;验证:命令输出全部通过,抽查结果符合 `specs/platform-localization/spec.md`

## Workflow follow-up

- 本 change 与在途 `portfolio-impact-upgrade` 分开推进;归档前确认生产部署/域名/ICP 等任务不因双语改动回退。
- 所有场景均有测试或人工验证记录后,再执行 OpenSpec archive。
