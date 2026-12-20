# Spec Delta — showcase-pages(已有能力,增量)

## ADDED Requirements

### Requirement: 外部项目的案例页

声明了案例内容的外部项目在 `/cases/<slug>/` 提供与内嵌 demo 同构的案例页(问题、方案、技术栈、成果),可见性规则与 demo 一致。其入口链接 SHALL 指向该项目的平台入口:跳转模式指向 `/go/<slug>/` 并在新标签页打开,嵌入模式指向 `/embed/<slug>/`;案例页 MUST NOT 自身以 iframe 嵌入外部地址。

#### Scenario: 公开外部项目的案例页

- **WHEN** 匿名访问者 GET 一个 public 外部项目的 `/cases/<slug>/`
- **THEN** 返回 200,渲染声明的案例内容,入口链接指向该项目的平台入口

#### Scenario: 外部项目案例页的可见性

- **WHEN** 访问者 GET 一个 `authenticated`/`restricted` 外部项目的 `/cases/<slug>/`
- **THEN** 按平台可见性规则响应(未登录 → 登录回跳;无权 → 404),与内嵌 demo 的案例页一致

#### Scenario: 外部项目未声明案例内容

- **WHEN** 访问者 GET 一个未声明案例内容的外部项目的 `/cases/<slug>/`
- **THEN** 返回 404

### Requirement: 案例页截图

案例内容可声明若干截图(平台同源静态资源路径 + 英文说明文字)。声明后案例页 SHALL 渲染截图与说明;未声明时案例页形态与此前一致。截图 MUST 由本站同源静态资源提供,不引用外部图床。

#### Scenario: 声明了截图

- **WHEN** 项目的案例内容声明了截图
- **THEN** 案例页按声明顺序渲染截图及说明文字,图片地址为本站同源静态资源

#### Scenario: 未声明截图

- **WHEN** 项目的案例内容未声明截图
- **THEN** 案例页不出现截图区,其余内容不变
