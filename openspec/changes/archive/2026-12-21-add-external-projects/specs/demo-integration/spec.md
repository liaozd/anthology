# Spec Delta — demo-integration(已有能力,改写一项需求)

## MODIFIED Requirements

### Requirement: iframe 嵌入约定

采用特殊前端技术栈的演示项目 SHALL 可通过 iframe 嵌入平台页面展示。平台 MUST 提供嵌入宿主页,且宿主页在渲染 iframe 之前 MUST 强制执行平台可见性规则。iframe 内应用的权限结果 MUST 与直接访问该应用时一致:应用公开,或经平台同源反向代理接入平台鉴权;宿主页对入口的保护 MUST NOT 被视为对应用本体的保护。

#### Scenario: iframe 内应用的权限与直链一致

- **WHEN** 平台页面通过 iframe 嵌入某演示项目应用
- **THEN** iframe 内应用所见的权限结果与用户直接访问该项目 URL 时一致

#### Scenario: 嵌入宿主页先执行平台可见性

- **WHEN** 未登录或无权访问某项目的访问者请求该项目的嵌入宿主页
- **THEN** 按平台可见性规则被拒绝(未登录 → 登录回跳,无权 → 404),且不渲染 iframe
