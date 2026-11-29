# Design

## Context

平台 MVP 已上线(anthology-mvp-foundation 实施完毕,demo 接入协议、权限体系、LLM 网关均可直接复用)。本变更是第一个按该协议接入的"产品级"投标 demo:不是技术片段演示,而是 VosynVerse 的核心概念的最小可用实现。客户技术栈(Next.js 14 App Router / MUI / Redux Toolkit / DRF / Channels / Celery / PostgreSQL / Redis)与平台不同,design 末尾给出映射表供投标信使用。

## Goals / Non-Goals

**Goals:**

- 客户打开 `/demos/vosynverse/` 三分钟内看到:媒体库 → 播放 → 字幕 → 翻译(真·LLM 翻译)→ TTS → Peer Play 同步,全部可操作。
- 零新依赖、零平台改动;接入动作 = 建 app + 声明 meta + 一行 include + 一个 env token。
- 每个功能都对应 job 职责清单中的一条,投标信可逐条对齐。

**Non-Goals:**

- 真实上传/文件存储(媒体以 URL 引用)、转码、CDN。
- WebSocket/Channels(Celery/Redis)——MVP 用轮询达到可演示的同步效果;生产方案在映射表中说明。
- 账户体系/多租户/付费(复用平台匿名访问;上传类操作用平台登录挡一下)。
- 120 语言全量翻译——演示 2–3 个目标语言足够。

## Decisions

### D1:demo app 形态

`demos/vosynverse`,slug `vosynverse`,URL 前缀 `/demos/vosynverse/`,可见性 `public`。继承 `base.html` 与平台主题;聊天式面板不复用 chat_panel(本 demo 的聊天在 Peer Play 会话内,自己写,复用 theme CSS)。用户已确认(2026-11-28):**React/Next.js 部分整体忽略,纯 Django templates 实现**;客户栈中 Django/DRF 本就是要求项,demo 即命中。

### D9:VosynVerse 调性主题层(demo 作用域,不动平台)

对照官网(vosyn.ai 营销页)与开发版(dev.vosynverse.com 产品页)的实际视觉:

- **营销页**:深海军蓝底 + 紫→品红渐变波浪 + 粉色实心 CTA(深色文字)+ 白色大标题,沉浸式 premium 感;
- **产品页(dev)**:近黑底、极简表单、细灰边框、蓝色链接、品红品牌标。

demo 主题层 `demos/vosynverse/static/vosynverse/css/vv-theme.css`,以 body 类 `.vv` 作用域化,只在 demo 页面生效、零平台改动:

- 变量覆盖(在 `.vv` 范围内覆写平台 `--anth-*` 变量):底色压暗至近黑(#05070f 系),强调渐变从平台的靛蓝→青改为**品红→紫→蓝**(#d946ef → #7c3aed → #3b82f6),主 CTA 用粉色实心 + 深色文字,链接/次级强调用青蓝;
- 组件微调:媒体卡片与播放器 chrome 用细边框 + 悬浮辉光(贴合产品页的克制),Peer Play 会话页与反应气泡带渐变点缀(贴合营销页的能量感);
- 字体沿用平台栈(无外部字体,不加 CDN),以字重与渐变做品牌感。

效果目标:客户从 dev.vosynverse.com 切到 demo 页,第一眼"这就是我们家的调性"。

### D10:运维成本锁死为零新增

用户确认以最低运维成本交付。本设计已满足:零新依赖(轮询/Web Speech API/URL 引用)、零平台改动、零新服务(不用 Channels/Celery/Redis)、部署零步骤变化(entrypoint 自动 sync_projects,仅多一个 env token)。任何实施中的"顺手优化"若引入新组件,一律拒绝。

### D2:数据模型(demo app 内)

- `MediaItem`:title、summary、type(video/audio/text/image)、source_url(视频/音频/图像)、text_body(文本类型)、tags。
- `TranscriptSegment`:media FK、start/end 秒、text。
- `TranslationCache`:media+segment+lang 唯一,译文文本——避免重复翻译消耗网关 token。
- `PeerSession`:media FK、code(短随机码)、host_name、status(active/ended)。
- `ChatMessage`:session FK、display_name、text、created_at。
- `Reaction`:session FK、display_name、emoji、created_at。
- `PlaybackProgress`:media FK、visitor key(匿名会话 key)、position 秒、updated_at。
- 种子内容用 data migration/fixture:公开样例媒体(Google gtv-videos-bucket 样例 mp4、公有领域音频、自带短文本),各带 4–6 段 transcript。

### D3:Peer Play 同步 = 主持权威 + 短轮询

会话状态以服务端为准:`PeerSessionState`(隐含在 session + 轮询接口)记录当前 playing/paused、position、updated_at;主持人操作经 API 写状态,参与者每 2s 轮询 `/api/peer/<code>/state/`,本地播放器对齐(暂停/跳转;播放中的秒级漂移不做帧级校正,验收口径即秒级)。访客端的控制条不写状态。生产映射:Django Channels consumer 广播 + Redis channel layer,接口语义不变。

### D4:翻译 = 网关 client + 缓存

经 `llm_gateway.client.stream_chat_completions`(非流式取整段更简单——直接用其底层 client 或以 stream 拼接;按 hello_llm 同款模式),prompt 附源文与目标语言,一次一个分段,写入 `TranslationCache`。env `VOSYNVERSE_GATEWAY_TOKEN` 缺失或网关 4xx/5xx → 前端展示"翻译暂不可用",不影响原文。限制:单次只翻选中语言、分段级粒度,避免长上下文超限。

### D5:TTS = Web Speech API

纯浏览器端 `speechSynthesis`,零后端零成本;不支持时控件禁用。生产映射:服务端 TTS(Vosyn 自身能力/云 provider),接口预留。

### D6:内容添加 = URL 引用

登录后表单提交 URL/文本建条目——演示"上传"的产品流程而不引入媒体存储/卷;表单校验 URL scheme 与类型匹配。生产映射:真实上传 → 对象存储 + Celery 转码任务链。

### D7:JSON API 面(自用 + 投标演示)

demo 前缀下:`GET api/media/?q=`、`GET/POST api/progress/<media_id>/`、`POST api/transcript/<segment_id>/translate/`、`GET api/peer/<code>/state/`、`POST api/peer/<code>/control/`(host)、`GET/POST api/peer/<code>/chat/`、`POST api/peer/<code>/reaction/`。全部 `JsonResponse` + 权限经 `project_access_required`。demo JS 用 fetch 消费;这既是 REST API 能力展示,也是 React/Vue 外部前端将来接入的现成契约(映射 DRF serializer/viewset 语义)。

### D8:安全细节

会话码为 8 位随机串(不可枚举);聊天/昵称长度上限并由 Django 模板自动转义;reaction 客户端节流;翻译输入来自 DB 内 transcript(非用户自由输入),prompt 不拼接访客文本,防注入面小。

## 与客户技术栈的映射(投标信素材)

| VosynVerse 技术栈 | 本 demo 等价物 | 生产迁移路径 |
|---|---|---|
| Next.js 14 App Router + MUI + Redux Toolkit | Django templates + VosynVerse 调性主题层(D9)——**用户已确认 React 侧忽略** | API 契约已就绪(D7),客户认可后换 Next.js 前端直连同一组接口 |
| Django REST Framework | JsonResponse API 面(D7)+ Django models——**客户栈要求项,demo 直接命中** | 迁到 DRF serializer/viewset,语义一一对应 |
| Django Channels + WebSocket | 2s 轮询同步(D3) | 接口语义不变,轮询换成 consumer 广播 |
| Celery + Redis | 同步视图内完成 | 转码/翻译批处理移入 Celery 任务 |
| PostgreSQL | 同 PostgreSQL(compose 栈) | 无需迁移 |
| TTS(Vosyn 自有能力) | Web Speech API(D5) | 换服务端 TTS 端点 |

## Risks / Trade-offs

- [轮询同步的秒级延迟不如 WebSocket "惊艳"] → 验收口径写明秒级;投标信展示"接口语义已按 Channels 设计,迁移是替换传输层而非重写"。
- [外部样例媒体 URL 不可达/被下线] → 种子内容选长期稳定的公开源,并提供文本/图像条目兜底(纯本地渲染)。
- [翻译消耗网关 token] → TranslationCache 兜底 + 只演示少量语言;demo token 单独配 RPM。
- [公开 demo 被随意建会话/刷聊天] → 会话码随机、消息限长、reaction 节流;demo 生命周期短,可接受。

## Migration Plan

部署即上线:`docker compose up -d`(entrypoint 已自动 `sync_projects`,新 demo 卡片自动出现在 Gallery)→ admin 确认可见性 public → admin 建 `ApiToken` → 明文写入 `.env` 的 `VOSYNVERSE_GATEWAY_TOKEN` → `docker compose up -d web`。回滚:demo app 独立,移除 include 一行即摘除,不影响平台。

## Open Questions

- 种子内容的样例媒体源(实现时选定并验证可达;文本/图像条目兜底,不影响设计)。
- 翻译演示的目标语言集合(默认中/英/西,实现时按网关上游实际模型效果微调)。
