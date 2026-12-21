# llm-gateway Specification

## Purpose

平台统一的 LLM/agent 调用入口:所有需要 LLM 能力的演示项目、外部前端与小程序,通过同一个 OpenAI 兼容 API 调用大模型,由平台统一承担鉴权、限流、重试、上游切换与用量记录,上游 API key 不下发到任何调用方。

## Requirements

### Requirement: OpenAI 兼容入口

网关 SHALL 在 `/api/llm/v1/` 前缀下提供 OpenAI 兼容的对话补全 API(至少包含 chat completions,且支持流式与非流式两种响应),使标准 OpenAI 客户端 SDK 无需改动即可指向网关使用。

#### Scenario: 标准 OpenAI SDK 指向网关调用

- **WHEN** 调用方将 OpenAI SDK 的 base URL 指向 `/api/llm/v1/` 并使用网关签发的 token 发起 chat completions 请求
- **THEN** 请求成功返回符合 OpenAI 格式的响应

#### Scenario: 流式响应

- **WHEN** 调用方在请求中声明流式(stream)模式
- **THEN** 网关以符合 OpenAI 流式约定的分块响应返回

### Requirement: 项目级 API token 鉴权

网关 SHALL 签发与演示项目绑定的 API token(在 Django admin 中创建、查看与吊销)。所有对网关的请求 MUST 携带有效且未吊销的 token;缺失、无效或已吊销的 token SHALL 被拒绝(401),拒绝响应不泄露有效 token 信息。

#### Scenario: 有效 token 调用成功

- **WHEN** 调用方携带为其项目签发的有效 token 调用网关
- **THEN** 请求被接受并正常处理

#### Scenario: 无效或缺失 token 被拒绝

- **WHEN** 调用方不携带 token 或携带无效 token 调用网关
- **THEN** 网关返回 401,不执行任何上游调用

#### Scenario: 吊销后的 token 失效

- **WHEN** 管理员在 admin 中吊销某 token 后,该 token 再被用于调用
- **THEN** 网关返回 401

### Requirement: 按 token 限流

网关 SHALL 对每个 token 独立执行限流,限流参数(如每分钟请求数)MUST 可在 admin 中按 token 配置。超过限额的请求 SHALL 被拒绝(429,OpenAI 错误格式),不同 token 的限额相互独立。

#### Scenario: 超过限额被限流

- **WHEN** 某 token 在限流窗口内的请求次数超过其配置的限额
- **THEN** 后续请求被网关返回 429,不触发上游调用

#### Scenario: 各 token 限额独立

- **WHEN** token A 触发限流后,另一个未超限的 token B 发起请求
- **THEN** token B 的请求正常处理,不受 token A 限流影响

### Requirement: 上游调用自动重试

网关调用上游 provider 失败时 SHALL 自动重试:对网络错误与上游 5xx 按可配置次数以指数退避重试;对上游 4xx(如请求本身不合法、上下文超限)MUST NOT 重试。重试耗尽仍失败时,网关 SHALL 向调用方返回失败响应并说明原因。

#### Scenario: 上游瞬时故障被自动重试

- **WHEN** 上游 provider 对某次调用先返回 5xx 或网络错误,随后恢复
- **THEN** 网关自动重试后成功返回结果,调用方无感知

#### Scenario: 上游持续失败返回错误

- **WHEN** 上游 provider 在所有重试次数内持续失败
- **THEN** 网关返回失败响应(OpenAI 错误格式),说明上游不可用

#### Scenario: 上游 4xx 不重试

- **WHEN** 上游 provider 返回 4xx 错误
- **THEN** 网关不重试,将该类错误按约定格式返回调用方

### Requirement: 上游 provider 路由与 key 隔离

网关 SHALL 支持配置多个上游 provider(如 OpenAI、DeepSeek、Anthropic)及各自的 API key 与模型清单;管理员 SHALL 能在 admin 中为每个项目(或 token)配置所使用的上游 provider 与默认模型。上游 provider 的 API key MUST NOT 出现在任何对调用方的响应中。

#### Scenario: 不同项目使用不同上游

- **WHEN** 项目 A 与项目 B 被分别配置为使用不同的上游 provider 并各自调用网关
- **THEN** 两次调用分别路由到各自配置的上游并成功返回

#### Scenario: 上游 key 不泄露

- **WHEN** 查看网关对调用方的任何响应(成功或错误)
- **THEN** 响应内容不包含任何上游 provider 的 API key

### Requirement: 用量记录与查看

网关 SHALL 记录每次调用的用量信息(项目/token、时间、模型、token 消耗、耗时、结果状态)。管理员 SHALL 能在 Django admin 中按项目/token 查看调用记录与汇总用量。

#### Scenario: 调用后产生用量记录

- **WHEN** 某 token 完成一次网关调用(无论成功或失败)
- **THEN** admin 中可查到该次调用的记录,含项目、模型、token 消耗与结果状态

### Requirement: 网关错误采用 OpenAI 错误格式

网关的所有错误响应(鉴权、限流、上游失败等)SHALL 采用 OpenAI 错误响应格式(含 error 结构),使调用方可以用统一的错误处理逻辑。

#### Scenario: 限流错误格式

- **WHEN** 调用方触发限流
- **THEN** 429 响应体为 OpenAI 错误格式,error 中包含限流相关说明

### Requirement: token 可设有效期

管理员 SHALL 能为 API token 设置可选的有效期;到期后该 token 的调用 MUST 被拒绝(401),如同已吊销,且不触发任何上游调用。未设置有效期的 token 不受影响。

#### Scenario: 到期 token 调用被拒绝

- **WHEN** 有效期已过的 token 发起网关调用
- **THEN** 网关返回 401,不执行任何上游调用

#### Scenario: 有效期内 token 正常

- **WHEN** 处于有效期内的 token 发起网关调用
- **THEN** 请求正常处理
