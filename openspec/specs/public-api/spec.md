# public-api Specification

## Purpose

为外部调用方(EdgeOne 部署的前端、小程序、集成方)提供版本化、只读、匿名可访问的公开 REST API,并自带机器可读契约(OpenAPI)与交互式文档,使平台能力可被发现、验证与集成。

## Requirements

### Requirement: 项目列表端点

系统在 `/api/v1/projects/` 提供项目列表只读端点,匿名可访问,返回分页的项目公开信息(slug、标题、简介、tags、案例页链接、入口链接)。

#### Scenario: 匿名请求项目列表

- **WHEN** 未认证客户端 GET `/api/v1/projects/`
- **THEN** 返回 200 与分页结果,且仅包含当前对外可见(public)且激活的项目;`authenticated`/`restricted` 项目不出现在结果中

#### Scenario: 分页可用

- **WHEN** 结果超过单页容量
- **THEN** 响应包含分页元信息(总数、下一页链接),客户端可逐页取全

### Requirement: 项目详情端点

`/api/v1/projects/<slug>/` 返回单个项目的公开信息,字段结构与列表一致。

#### Scenario: 公开项目详情

- **WHEN** 匿名请求一个 public 项目的 slug
- **THEN** 返回 200,字段与列表端点一致

#### Scenario: 非公开项目不泄露存在性

- **WHEN** 请求的 slug 属于 `authenticated`/`restricted`、已停用或不存在的项目
- **THEN** 返回 404,且响应体不区分"不存在"与"无权限"

### Requirement: OpenAPI 契约与文档页

系统提供机器可读 OpenAPI schema 与交互式文档页,且 schema 由代码生成、与实际端点行为一致(不允许手维护漂移)。

#### Scenario: 获取 schema

- **WHEN** GET `/api/schema.yaml`
- **THEN** 返回覆盖全部 `/api/v1/` 端点的 OpenAPI 文档,包含请求/响应字段与错误码定义

#### Scenario: 交互式文档页

- **WHEN** 用户访问 `/api/docs/`
- **THEN** 渲染 Swagger UI,可浏览器内直接试调 `/api/v1/` 端点

### Requirement: API 错误格式

公开 API 的错误响应为一致的结构化 JSON,生产模式下不泄露内部细节。

#### Scenario: 结构化错误

- **WHEN** 请求不存在的 API 路径,或生产模式下端点抛出异常
- **THEN** 返回统一结构的 JSON 错误体(含 type/code 与人类可读 message),不含堆栈、内部路径或上游密钥

### Requirement: 只读边界

`/api/v1/` 端点族仅允许安全方法,无任何写路径。

#### Scenario: 写方法被拒

- **WHEN** 对 `/api/v1/*` 发 POST/PUT/PATCH/DELETE
- **THEN** 返回 405,不产生任何数据变更
