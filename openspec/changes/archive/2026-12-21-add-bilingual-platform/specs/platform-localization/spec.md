# Spec Delta — platform-localization

## Purpose

为中文与英文访客提供同一套平台展示层语言选择、内容回退与边界规则,使 Gallery 与 Case 页的核心项目价值可被两种语言理解,同时保持英文规范 URL、英文公开 API 与 demo/外部应用内部实现不扩张。

## ADDED Requirements

### Requirement: 活跃语言解析

系统 MUST 按“显式语言偏好、浏览器 `Accept-Language`、默认英文”的顺序解析活跃语言,支持语言仅为 `en` 与 `zh-hans`。

#### Scenario: 显式偏好优先于浏览器语言

- **WHEN** 访客已有中文语言偏好,但请求头 `Accept-Language` 首选英文
- **THEN** 活跃语言 MUST 为 `zh-hans`

#### Scenario: 首次访问按浏览器语言猜测

- **WHEN** 访客没有语言偏好,且 `Accept-Language` 首选简体中文
- **THEN** 活跃语言 MUST 为 `zh-hans`

#### Scenario: 不支持语言回退英文

- **WHEN** 访客没有语言偏好,且 `Accept-Language` 不属于中文或英文
- **THEN** 活跃语言 MUST 为 `en`

### Requirement: 显式语言切换

平台页面 MUST 提供英文与简体中文的显式切换入口,切换结果 MUST 写入语言偏好并安全回到原页面。

#### Scenario: 切换到中文

- **WHEN** 访客在任意平台页面选择 `中文`
- **THEN** 系统 MUST 保存 `zh-hans` 偏好,并在后续请求中默认使用中文

#### Scenario: 切换回英文

- **WHEN** 已选择中文的访客选择 `EN`
- **THEN** 系统 MUST 保存 `en` 偏好,并在后续请求中默认使用英文

#### Scenario: 拒绝站外回跳

- **WHEN** 语言切换请求携带站外 `next` 地址
- **THEN** 系统 MUST NOT 重定向到该站外地址,而 MUST 回到平台安全默认页

### Requirement: 平台外壳本地化

平台自有的固定 UI 文案 MUST 根据活跃语言渲染,包括导航、登录/退出、Gallery 空状态、卡片动作、案例页小节标题与通用聊天面板控件。

#### Scenario: 中文外壳

- **WHEN** 活跃语言为 `zh-hans` 且访客打开首页或案例页
- **THEN** 平台导航、按钮与小节标题 MUST 显示中文

#### Scenario: 英文外壳不变

- **WHEN** 活跃语言为 `en`
- **THEN** 平台外壳 MUST 保持现有英文文案

### Requirement: 项目中文声明同步

项目声明 MAY 包含中文 title、summary、tags、案例正文与截图 caption;`sync_projects` MUST 幂等地写入这些字段,且 MUST NOT 覆盖 admin 负责的 visibility、授权与 is_active。

#### Scenario: 声明包含中文内容

- **WHEN** 某项目声明包含中文字段并运行同步
- **THEN** 该项目 MUST 同时保存英文与中文展示内容

#### Scenario: 重复同步幂等

- **WHEN** 同一项目声明连续运行两次同步
- **THEN** 项目行 MUST NOT 重复创建,且中英文展示内容 MUST 保持一致

#### Scenario: 未声明中文内容

- **WHEN** 某项目只声明英文内容并运行同步
- **THEN** 其中文字段 MUST 保持为空,且不影响英文展示

### Requirement: Gallery 与 Case 内容本地化

Gallery 卡片和 Case 页 MUST 按字段使用活跃语言内容;中文字段缺失时 MUST 回退对应英文字段,MUST NOT 展示空白、占位符或机器翻译。

#### Scenario: 完整中文项目

- **WHEN** 活跃语言为 `zh-hans`,且项目声明了中文 title、summary、tags 与案例内容
- **THEN** Gallery 卡片与 Case 页 MUST 显示中文内容

#### Scenario: 部分中文字段缺失

- **WHEN** 活跃语言为 `zh-hans`,项目只有中文 title 但没有中文 summary
- **THEN** 页面 MUST 显示中文 title,并回退英文 summary,不得留空

#### Scenario: 英文访客不受影响

- **WHEN** 活跃语言为 `en`
- **THEN** Gallery 与 Case 页 MUST 显示英文内容,即使中文字段存在

### Requirement: HTML 语言标记

页面 `<html lang>` MUST 与活跃语言一致,以便浏览器与辅助技术正确识别当前展示语言。

#### Scenario: 中文页面标记

- **WHEN** 活跃语言为 `zh-hans` 且访客打开平台页面
- **THEN** HTML 根元素 MUST 使用 `lang="zh-hans"`

#### Scenario: 英文页面标记

- **WHEN** 活跃语言为 `en`
- **THEN** HTML 根元素 MUST 使用 `lang="en"`

### Requirement: 单 URL 与 SEO 边界

语言切换 MUST NOT 创建 `/zh/` URL、hreflang 矩阵或额外 sitemap 条目;英文规范 URL MUST 保持唯一可索引入口。

#### Scenario: 中文请求不改变 canonical

- **WHEN** 活跃语言为 `zh-hans` 且访客打开某个公开案例页
- **THEN** canonical MUST 仍指向同一规范 URL,MUST NOT 追加语言路径或查询参数

#### Scenario: sitemap 不新增中文 URL

- **WHEN** 生成 `/sitemap.xml`
- **THEN** sitemap MUST NOT 因中文偏好或中文字段出现额外语言 URL

#### Scenario: 社交与结构化元数据保持英文

- **WHEN** 活跃语言为 `zh-hans`
- **THEN** OG、Twitter 与 JSON-LD 元数据 MAY 保持英文,以避免同一 URL 对爬虫呈现不稳定语言版本

### Requirement: 公开 API 语言边界

本期公开 API MUST 默认返回英文项目字段,MUST NOT 根据浏览器 `Accept-Language` 改变响应内容,也 MUST NOT 新增中文 API 字段。

#### Scenario: API 忽略浏览器中文偏好

- **WHEN** 客户端以 `Accept-Language: zh-Hans` 请求 `/api/v1/projects/`
- **THEN** 响应中的 title、summary 与 tags MUST 仍为英文字段

#### Scenario: API schema 不变

- **WHEN** 获取 `/api/schema.yaml`
- **THEN** schema MUST NOT 因本 change 增加中文内容字段或语言参数

### Requirement: Demo 与外部应用边界

本 capability MUST NOT 要求翻译 demo 内部业务页面或外部挂载应用本体;平台提供的嵌入宿主页与通用聊天控件属于平台外壳,可以本地化。

#### Scenario: 外部应用 iframe 不被平台翻译

- **WHEN** 活跃语言为 `zh-hans` 且访客打开外部应用嵌入页
- **THEN** 平台嵌入栏 MUST 可显示中文,但 iframe 内外部应用自身内容保持其原语言

#### Scenario: demo 内部页面不强制中文

- **WHEN** 活跃语言为 `zh-hans` 且访客打开某个 demo 页面
- **THEN** demo 自有业务文案 MAY 仍为英文;平台不得为了双语而修改 demo 内部实现
