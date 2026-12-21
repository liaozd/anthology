# Spec Delta

## Purpose

让不在本仓库内的项目(独立仓库、独立部署、甚至只有一个线上地址)以"一份声明文件"的成本进入作品集:与 demo 共用可见性、授权、案例页与公开 API,并由平台作为唯一稳定入口 —— 默认跳转启动,可控的目标应用可声明为页内嵌入,同域路径挂载的应用还可接入平台统一登录。

## ADDED Requirements

### Requirement: 外部项目声明式登记

不在本仓库内的项目 SHALL 以声明文件完成 Gallery 登记(声明 slug、标题、简介、标签、线上地址,可选源码地址、嵌入开关与案例内容),无需改动 Gallery 代码。声明字段以代码为准;可见性、授权与停用仍由管理员掌握。

#### Scenario: 新增外部项目后 Gallery 自动出现卡片

- **WHEN** 维护者新增一份合法的外部项目声明并运行项目同步
- **THEN** Gallery 出现该项目,卡片按声明的标题、简介与标签展示,重复同步不产生重复行

#### Scenario: 外部地址变更只改声明

- **WHEN** 维护者修改声明中的线上地址后重新同步
- **THEN** 项目入口指向新地址,管理员侧配置的可见性与授权保持不变

#### Scenario: 同一 slug 在两类声明间切换

- **WHEN** 某 slug 的声明由 demo app 改为外部项目(或反之)并重新同步
- **THEN** 该项目的类型与入口随声明更新,管理员侧的可见性与授权保留

### Requirement: 声明校验

项目同步 MUST 拒绝非法声明且不为其写入数据:slug 在全部声明(demo 与外部项目)之间 MUST 唯一;外部项目的线上地址必填,且必须是 `http`/`https` 绝对地址或以单个 `/` 开头的站内路径;声明为嵌入展示的项目,其线上地址 MUST 为 `https` 绝对地址或站内路径。

#### Scenario: slug 冲突

- **WHEN** 两份声明(demo 之间,或 demo 与外部项目之间)使用同一个 slug
- **THEN** 同步报告冲突并跳过冲突的声明,已有同 slug 项目不被覆盖

#### Scenario: 非法地址

- **WHEN** 外部项目声明的线上地址缺失,或不是 http/https 地址也不是站内路径(如 `javascript:`、以 `//` 开头的协议相对地址)
- **THEN** 该声明被跳过并报告错误,不创建项目

#### Scenario: 嵌入项目使用非 https 地址

- **WHEN** 外部项目声明了嵌入展示,但线上地址是 `http` 绝对地址
- **THEN** 该声明被跳过并报告错误,不创建项目

### Requirement: 跳转启动端点

系统 SHALL 在 `/go/<slug>/` 提供项目启动端点:对有权访问者返回 302 —— 外部项目跳转到其声明的线上地址,内嵌 demo 跳转到其挂载路径。端点 MUST 复用平台统一的可见性判定,且 MUST NOT 跳转到任何访问者可控的地址。

#### Scenario: 启动公开的外部项目

- **WHEN** 匿名访问者 GET 一个 public 外部项目的 `/go/<slug>/`
- **THEN** 返回 302,`Location` 为该项目声明的线上地址

#### Scenario: 启动端点强制执行可见性

- **WHEN** 访问者 GET 一个非 public 项目的 `/go/<slug>/`
- **THEN** 按平台可见性规则响应:未登录重定向到登录页并在登录后回到该启动地址;已登录但无权、项目已停用或不存在则返回 404,且不泄露项目存在性

#### Scenario: 内嵌 demo 经启动端点

- **WHEN** 有权访问者 GET 一个内嵌 demo 的 `/go/<slug>/`
- **THEN** 返回 302,`Location` 为该 demo 的挂载路径

#### Scenario: 非 GET/HEAD 方法

- **WHEN** 对 `/go/<slug>/` 发起 POST/PUT/PATCH/DELETE
- **THEN** 返回 405,不发生跳转

### Requirement: 外部项目默认以跳转启动

未声明嵌入的外部项目 MUST 以跳转方式启动:卡片与案例页的入口指向 `/go/<slug>/` 并在新标签页打开,平台页面 MUST NOT 以 iframe 嵌入其页面。

#### Scenario: 卡片与案例页的入口

- **WHEN** 访问者查看一个跳转模式外部项目的卡片与案例页
- **THEN** 入口为指向 `/go/<slug>/` 的新标签链接,页面中不存在指向外部地址的 iframe

### Requirement: 嵌入宿主页

声明了嵌入的外部项目 SHALL 在 `/embed/<slug>/` 获得平台嵌入宿主页:宿主页在渲染前 MUST 强制执行平台可见性规则,随后以 iframe 加载该项目声明的线上地址,并提供在新标签页打开项目与返回 Gallery 的入口。宿主页 MUST NOT 被搜索引擎收录。

#### Scenario: 有权访问者打开嵌入宿主页

- **WHEN** 有权访问者 GET 一个声明了嵌入的外部项目的 `/embed/<slug>/`
- **THEN** 返回 200,页面中的 iframe 指向该项目声明的线上地址

#### Scenario: 嵌入宿主页强制执行可见性

- **WHEN** 访问者 GET 一个非 public 项目的 `/embed/<slug>/`
- **THEN** 未登录则重定向到登录页并在登录后回到该宿主页;已登录但无权、项目已停用或不存在则返回 404,且不泄露项目存在性;被拒绝时不渲染 iframe

#### Scenario: 未声明嵌入的项目

- **WHEN** 访问者 GET 一个未声明嵌入的外部项目或内嵌 demo 的 `/embed/<slug>/`
- **THEN** 返回 404

### Requirement: 反向代理鉴权端点

平台 SHALL 提供鉴权端点供宿主反向代理调用:对给定项目 slug,按平台可见性规则判定当前会话是否有权访问 —— 有权返回 2xx;未登录返回 401;已登录但无权、项目已停用或不存在返回 403。端点 MUST 复用平台统一的可见性判定,其响应 MUST NOT 被任何缓存存储。

#### Scenario: 已登录且有权

- **WHEN** 已登录且对该项目有权的会话请求鉴权端点
- **THEN** 返回 2xx

#### Scenario: 未登录

- **WHEN** 未登录的会话请求一个非 public 项目的鉴权端点
- **THEN** 返回 401(供反向代理转为登录跳转)

#### Scenario: 已登录但无权或项目不存在

- **WHEN** 已登录但无权的会话请求鉴权端点,或该项目已停用 / 不存在
- **THEN** 返回 403(供反向代理转为不泄露存在性的 404)

#### Scenario: 公开项目

- **WHEN** 任意访问者请求一个 public 项目的鉴权端点
- **THEN** 返回 2xx

#### Scenario: 响应不可缓存

- **WHEN** 抓取鉴权端点的响应
- **THEN** 响应头含禁止缓存的 `Cache-Control` 指令

### Requirement: 项目源码链接

项目(内嵌 demo 与外部项目)可声明可选的源码地址;声明存在时,其卡片与案例页 SHALL 显示指向该地址的 "Source" 外链。

#### Scenario: 声明了源码地址

- **WHEN** 项目声明了源码地址
- **THEN** 其卡片与案例页显示 "Source" 外链

#### Scenario: 未声明源码地址

- **WHEN** 项目未声明源码地址
- **THEN** 卡片与案例页不出现源码链接

### Requirement: 启动与嵌入端点不进入发现层

`/go/<slug>/` 与 `/embed/<slug>/` MUST NOT 出现在 sitemap 中;嵌入宿主页 MUST 向搜索引擎声明不被收录;鉴权端点所在路径 MUST 被 robots.txt 禁止抓取;公开的外部项目在 sitemap 中仅以案例页(若已声明案例内容)出现。

#### Scenario: 抓取 sitemap

- **WHEN** 存在一个声明了案例内容的 public 外部项目
- **THEN** sitemap 含其案例页地址,不含其 `/go/<slug>/` 与 `/embed/<slug>/` 地址;未声明案例内容的外部项目不出现在 sitemap 中

#### Scenario: 抓取嵌入宿主页

- **WHEN** 抓取任意嵌入宿主页
- **THEN** 页面含 `noindex` 的 robots 声明

#### Scenario: 抓取 robots.txt

- **WHEN** GET `/robots.txt`
- **THEN** 含针对鉴权端点路径的 `Disallow` 行
