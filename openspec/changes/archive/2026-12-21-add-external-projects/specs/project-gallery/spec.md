# Spec Delta — project-gallery(已有能力,增量)

## ADDED Requirements

### Requirement: 外部项目卡片入口

外部项目的卡片入口 SHALL 指向其平台入口:跳转模式为 `/go/<slug>/`(新标签页打开,入口文案与内嵌 demo 区分,如 "Live demo");嵌入模式为 `/embed/<slug>/`(站内打开)。内嵌 demo 卡片保持指向挂载前缀的既有行为;外部项目遵循与内嵌 demo 相同的可见性过滤。

#### Scenario: 点击跳转模式卡片入口

- **WHEN** 有权访问的访问者点击跳转模式外部项目的卡片入口
- **THEN** 浏览器经启动端点跳转到该项目声明的线上地址

#### Scenario: 点击嵌入模式卡片入口

- **WHEN** 有权访问的访问者点击嵌入模式外部项目的卡片入口
- **THEN** 浏览器在站内打开该项目的嵌入宿主页

#### Scenario: 两类卡片并存

- **WHEN** Gallery 同时存在内嵌 demo 与外部项目
- **THEN** 内嵌 demo 卡片入口仍指向其挂载前缀,外部项目卡片入口指向其平台入口,跳转模式与内嵌 demo 的入口文案可区分

#### Scenario: 外部项目遵循可见性过滤

- **WHEN** 匿名访问者或未获授权的登录用户打开 Gallery
- **THEN** 可见性为 `authenticated`/`restricted` 的外部项目不出现,与内嵌 demo 的过滤规则一致
