# demo-integration Specification

## Purpose

定义投标演示项目以最低成本接入平台的规范:每个 demo 一个 Django app、独立 URL 前缀挂载、声明式元数据自动进 Gallery,并约定外部前端(EdgeOne 部署的 React/Vue)与 iframe 的接入方式,使"快速起一个新投标 demo"成为标准化动作。

## Requirements

### Requirement: 每个演示项目对应独立 app

每个演示项目 SHALL 作为独立的 Django app 开发,挂载在平台分配的独立 URL 前缀下(如 `/demos/<slug>/`)。新增或移除一个演示项目 MUST NOT 影响其它演示项目与平台自身的路由。

#### Scenario: 新增演示项目不影响既有项目

- **WHEN** 平台新增一个演示项目 app 并挂载其 URL 前缀
- **THEN** 该前缀下的页面可访问,既有演示项目与平台页面的路由不受影响

### Requirement: 声明式元数据注册进 Gallery

演示项目 SHALL 以声明式方式(在其 app 内注册元数据:slug、标题、简介、标签、可见性初始值等)完成 Gallery 登记;完成注册与挂载后,Gallery MUST 自动出现对应卡片,无需修改 Gallery 代码。

#### Scenario: 接入新 demo 后 Gallery 自动出现卡片

- **WHEN** 开发者按规范新增一个演示项目 app 并声明元数据、挂载 URL 前缀
- **THEN** 无需改动 Gallery 代码,Gallery 首页自动出现该项目的卡片

### Requirement: 演示项目可复用平台用户与权限体系

演示项目内部 SHALL 使用平台统一的会话认证与可见性判定,而不是自建用户体系。演示项目的页面与数据 API 的权限结果 MUST 与平台可见性规则一致。

#### Scenario: 演示项目内页的权限判定与平台一致

- **WHEN** 未被授权的用户访问某受限演示项目内的任意子页面或其数据 API
- **THEN** 一律按平台可见性规则被拒绝,演示项目自身不需要重复实现权限逻辑

### Requirement: 外部前端的 API 接入约定

演示项目的数据 API SHALL 支持被外部前端(如部署在 EdgeOne 的 React/Vue 应用)跨域调用。平台 MUST 支持按需配置 CORS(允许的外部来源),且外部前端的调用遵循与平台内一致的认证与可见性规则。

#### Scenario: 外部前端跨域调用演示项目数据 API

- **WHEN** 被允许的外部来源(EdgeOne 前端)按 CORS 配置调用某演示项目的数据 API
- **THEN** 请求按平台认证与可见性规则处理后正常返回数据

#### Scenario: 未配置的外部来源被拒绝

- **WHEN** 一个未加入 CORS 配置的外部来源调用平台 API
- **THEN** 浏览器侧因 CORS 校验失败而无法读取响应

### Requirement: iframe 嵌入约定

采用特殊前端技术栈的演示项目 SHALL 可通过 iframe 嵌入平台页面展示。平台 MUST 提供嵌入宿主页面,且 iframe 内应用的权限校验 MUST 与直链访问一致(同一套可见性规则)。

#### Scenario: iframe 内应用的权限与直链一致

- **WHEN** 平台页面通过 iframe 嵌入某演示项目应用
- **THEN** iframe 内应用所见的权限结果与用户直接访问该项目 URL 时一致

### Requirement: 单个演示项目故障不拖垮平台

单个演示项目内的运行时异常 MUST NOT 导致平台其它页面或其它演示项目不可用;异常 SHALL 被隔离在该演示项目的响应内(如错误页),平台整体保持可访问。

#### Scenario: 某 demo 视图抛出异常

- **WHEN** 某演示项目的某视图在运行时抛出未处理异常
- **THEN** 该请求返回错误响应,而平台首页、其它演示项目仍正常响应

### Requirement: 演示项目默认继承平台视觉主题

演示项目页面 SHALL 默认继承平台基础模板与统一视觉主题(含移动端适配),不编写任何自有样式即可获得与平台一致的观感;需要特殊视觉的演示项目(如 iframe 嵌入的外部应用)可自带样式,不受此约束。

#### Scenario: 新 demo 零样式接入

- **WHEN** 新演示项目页面直接使用平台基础模板且未编写任何自有 CSS
- **THEN** 页面呈现与平台一致的统一主题
