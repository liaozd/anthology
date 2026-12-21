# Tasks

## 1. Demo app 骨架与数据模型

- [x] 1.1 创建 `demos/vosynverse` app:`apps.py`、`anthology_meta.py`(slug `vosynverse`、title "VosynVerse Demo"、public)、`urls.py` 空挂载、`anthology/urls.py` 加 include 行、settings 加 `VOSYNVERSE_GATEWAY_TOKEN` env;验证:`manage.py check` 通过,`sync_projects` 后 Gallery 出现卡片
- [x] 1.2 数据模型:`MediaItem`、`TranscriptSegment`、`TranslationCache`、`PeerSession`、`ChatMessage`、`Reaction`、`PlaybackProgress` + migrations;验证:`manage.py migrate` 成功,`manage.py test` 不回归
- [x] 1.3 种子内容(data migration 或 fixture):视频/音频/文本/图像各 ≥1 条,视频与音频带 4–6 段 transcript,使用长期稳定的公开样例媒体 URL;验证:加载种子后首页 API/ORM 可见四类条目
- [x] 1.4 JSON API 骨架:`GET api/media/?q=` 返回条目列表 JSON;验证:测试(列表结构、搜索过滤)

## 2. 调性主题与媒体库视图

- [x] 2.1 VosynVerse 调性主题层 `demos/vosynverse/static/vosynverse/css/vv-theme.css`:body 类 `.vv` 作用域,覆写平台 `--anth-*` 变量(近黑底、品红→紫→蓝渐变、粉色 CTA、青蓝链接)+ 卡片/播放器 chrome 微调,对照 vosyn.ai 与 dev.vosynverse.com 截图校准;验证:demo 页呈现 VV 调性且 Gallery 等平台页面外观不变
- [x] 2.2 demo 首页(卡片列表 + 搜索框,继承平台 base.html + `.vv` 主题层,类型徽标);验证:测试(匿名可见种子条目、搜索过滤、空结果状态),页面渲染正常
- [x] 2.3 详情页类型化视图:视频/音频 HTML5 播放器、文本阅读视图、图像查看器;权限经 `project_access_required`;验证:测试(视频页含 player 元素、文本页含阅读视图)
- [x] 2.4 URL 方式添加内容(登录后表单:URL scheme 与类型校验、文本类型提交正文);验证:测试(登录添加后出现在库中、匿名被重定向登录、scheme 不匹配被拒)

## 3. 字幕面板与播放进度

- [x] 3.1 字幕面板(时间轴分段列表,点击分段跳转播放器,播放中高亮当前分段);验证:测试(分段 API 数据、点击跳转由前端实现,断言页面含分段数据与交互 JS),浏览器手动验证跳转
- [x] 3.2 播放进度记忆:`GET/POST api/progress/<media_id>/`(匿名会话 key),前端节流上报 + 进入时续播;验证:测试(写入/读取/匿名隔离)

## 4. 翻译面板与 TTS

- [x] 4.1 `POST api/transcript/<segment_id>/translate/`:经 `llm_gateway.client` 翻译分段,写 `TranslationCache`,命中缓存直接返回;env token 缺失或网关错误返回友好错误;验证:测试(mock 网关:成功翻译、缓存命中不再调用、错误降级、响应不含上游信息)
- [x] 4.2 前端翻译面板(目标语言选择、原文/译文对照、加载与错误态);验证:测试(页面含面板与语言选择),compose 冒烟走通一次真翻译
- [x] 4.3 TTS 控件(Web Speech API,全文/分段朗读,停止;不支持时禁用并说明);验证:测试(控件元素存在),浏览器手动验证朗读

## 5. Peer Play(观看派对)

- [x] 5.1 会话模型与页面:`PeerSession` 创建(短随机码)、分享链接、加入页(昵称)、会话播放器页;结束状态;验证:测试(创建返回码、加入进入会话、加入已结束会话得到友好提示)
- [x] 5.2 同步播放:`GET api/peer/<code>/state/` + `POST api/peer/<code>/control/`(仅主持人写状态);前端 2s 轮询对齐播放/暂停/拖动,访客控制条不写状态;验证:测试(主持人写状态、访客写被拒、state 返回 position/playing/updated)
- [x] 5.3 会话内聊天:`GET/POST api/peer/<code>/chat/`(昵称 + 限长文本,模板转义);验证:测试(发送/拉取、超长被拒)
- [x] 5.4 表情反应:`POST api/peer/<code>/reaction/` + 前端短暂浮现;验证:测试(反应写入并出现在轮询结果)

## 6. 收尾与冒烟

- [x] 6.1 API 面注释与 demo 页脚(demo 前缀下的端点清单,投标可引用);验证:页脚可见,注释与 design D7 一致
- [x] 6.2 compose 栈全链路冒烟:Gallery 出现卡片 → demo 首页四类条目 → 调性核对(vv 主题生效、平台页不受影响)→ 视频播放 + 字幕跳转 → 翻译(mock 上游)→ Peer Play 双端同步(curl/浏览器验证)→ 用量记录入账;验证:冒烟清单逐项通过并记录
  - 冒烟记录(2026-11-29):Gallery 卡片 ✓;首页四类型 ✓;vv 调性浏览器截图核对 ✓(平台页不受影响 ✓);字幕点击跳转 26s 实测 ✓ + 播放中高亮 ✓;翻译经网关→mock 上游成功、二次命中缓存 ✓;Peer Play:创建/主持控制/访客 403/聊天/反应/结束锁定/已结束页 ✓;用量 3 条入账 ✓。冒烟中发现并修复:样例视频源(Google Storage)在部分网络不可达 → 换 media.w3.org Sintel;分段跳转的 duration 守卫吞掉未加载时的点击 → 移除;text 页缺 TTS 控件 → 补;body class 钩子缺 class 属性 → 修。

## Workflow follow-up

- 实施完成后更新 AGENTS.md 的 demo 清单(如需)与 README 接入示例引用。(已完成 2026-11-29)
- 投标信引用 design「与客户技术栈的映射」表与 demo 链接。
- 验证 + 美化轮(2026-11-29,用户要求的实施后验证):浏览器端全功能复核通过——双栏详情布局、点击跳转与高亮(乐观更新)、翻译面板 6/6 填充 0 错误(经网关→mock)、进度入库 5.9s + 重载续播 0:05 实测、Peer Play 访客端(加入卡片→跟随播放→聊天渲染→结束提示)与访客控制 403、移动端视口(390×844)布局与续播、文本阅读视图 + TTS 行、121 测试全绿。本轮发现并修复:访客同步卡顿 bug(轮询校正规则改为状态感知:仅播放态变化/服务器位置变化/漂移>6s 时校正,主持人增加 5s 周期位置上报);`window.prompt` 昵称在 IAB 中阻塞页面 → 内联加入卡片;暂停时的进度保存被节流拦截 → force 参数;详情页重排为桌面双栏(播放器 + 字幕面板);首页 hero 增加能力 chips;搜索/发送按钮 text-nowrap。
- 反思优化轮(2026-11-29,第二轮):①批量翻译一错全停 → 每段独立 catch,错误内联展示不中断批次;②TTS 自然播完/出错后按钮标签不复位 → utterance onend/onerror 复位;③用户自建内容无字幕 → 添加表单新增"字幕行"(`起始秒 结束秒 文本`/行,逐行校验报错),端到端实测:浏览器登录→表单创建→详情页字幕面板/翻译/朗读全可用(124 测试);④空字幕渲染空盒子 + 双返回按钮 → 空态提示卡 + 返回按钮去重;⑤图像卡缩略图 + 类型徽标 emoji 图标;⑥反应按钮药丸样式;⑦添加表单 label 堆叠 + 类型默认"视频"。
