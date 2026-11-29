# Proposal

## Why

投标 Upwork 项目 **VosynVerse**(Vosyn 公司的多语言媒体平台:视频/音频/文本/图像播放、翻译、字幕、TTS、观看派对;技术栈 Next.js 14 + Django REST Framework/Channels/Celery/PostgreSQL/Redis,$60–90/hr,6 个月以上)。客户是真实公司(Vosyn.ai,120+ 语言实时本地化,消费端产品 waitlist 阶段),但账号为新号(0 hire rate,50+ proposals)。按平台既定打法,在 Anthology 上做一个**最小可用的产品概念 demo**,用演示代替简历投标——重点覆盖该 job 的核心职责:多类型媒体库、播放器与阅读视图、字幕/翻译面板、TTS、Peer Play(同步播放/聊天/反应)、播放进度、上传、REST API。

## What Changes

- 新增投标 demo app `demos/vosynverse`(slug `vosynverse`,URL 前缀 `/demos/vosynverse/`,可见性 public),继承平台主题与权限体系,不动平台任何既有代码。
- **多类型媒体库 + 搜索**:视频/音频/文本/图像四类条目卡片列表,按标题/简介文本搜索。
- **类型化播放视图**:HTML5 视频/音频播放器、文本阅读视图、图像查看器。
- **字幕面板**:带时间轴的 transcript 分段,点击分段跳转播放;播放时高亮当前分段。
- **翻译面板**:选择目标语言,transcript 分段经平台统一 LLM 网关翻译并缓存(复用 `llm_gateway.client`,项目 token 走 env);网关不可用时优雅降级。
- **TTS 控件**:阅读视图与字幕面板支持浏览器原生语音播报(Web Speech API,零后端成本)。
- **播放进度记忆**:按访问者记录播放位置,再次打开续播。
- **Peer Play(观看派对)**:创建/加入会话(分享码)、同步播放(主持人操作广播给访客)、会话内聊天、表情反应;MVP 用短轮询实现,生产映射 Django Channels。
- **统一视觉调性**:demo 页面套 VosynVerse 品牌调性主题层(demo 作用域 CSS,零平台改动)——深黑底、品红→紫→蓝渐变、粉色 CTA,对照其官网/开发版实际视觉(见 design D9);**React/Next.js 侧按用户确认整体忽略**,纯 Django templates 实现(客户栈中 Django/DRF 本就是要求项)。
- **URL 方式添加内容**(登录后):提交媒体 URL/文本建条目,不落媒体文件存储;**运维成本零新增**(无新依赖/服务/部署步骤,见 design D10)。
- 预置种子内容(公开样例媒体 URL),保证 demo 开箱即看。

## Capabilities

### New Capabilities

- `vosynverse-media`: 媒体库、搜索、类型化播放/阅读视图、字幕面板与点击跳转、经网关的翻译面板、TTS 控件、播放进度记忆、URL 方式添加内容。
- `vosynverse-peer-play`: Peer Play 观看派对——会话创建/加入、同步播放、会话内聊天、表情反应、会话结束。

### Modified Capabilities

(无——纯新增 demo app,平台既有 capabilities 行为不变;新 demo 经既有 demo-integration 协议接入。)

## Impact

- **代码**:新增 `demos/vosynverse` app(models/migrations/views/urls/静态 JS/模板/fixture 种子);`anthology/urls.py` 加一行 include;settings 增加一个 demo token env(`VOSYNVERSE_GATEWAY_TOKEN`)。平台 apps(common/gallery/llm_gateway)零改动。
- **依赖**:无新依赖(同步用轮询、TTS 用 Web Speech API、翻译走既有网关 client、媒体用 URL 引用不落存储)。
- **对外接口**:demo 前缀下的 JSON API(`/api/media/`、`/api/transcript/<id>/translate/`、`/api/peer/<code>/state|chat|reaction/`、`/api/progress/<id>/`),供 demo 自身 JS 与潜在外部前端调用。
- **运维**:种子内容引用公开样例媒体 URL(Google 公开样例桶等),需客户网络可达;翻译消耗网关 token(有缓存兜底)。
- **投标映射**:design.md 附「与客户技术栈的映射」(Next.js 14/MUI/Redux ↔ 平台 demo 等价物;DRF/Channels/Celery/Redis ↔ MVP 轮询/同步视图),投标信可直接引用。
- **已确认(用户,2026-11-28)**:demo 部署在 Anthology(Django templates),React 部分忽略;最低运维成本;Django 侧即满足客户栈要求。~~假设~~ → 决策。
- **仍开放的实现细节**:种子样例媒体源、翻译演示语言集合(design Open Questions,不影响设计)。
