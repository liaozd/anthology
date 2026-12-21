# Spec Delta — public-api(已有能力,增量)

## ADDED Requirements

### Requirement: 项目类型与源码字段

项目列表与详情端点 SHALL 为每个项目返回 `kind`(内嵌 demo / 外部项目)与可选的 `repo_url`(未声明时为 null);对外部项目,`entry_url` 为其平台入口路径 —— 跳转模式为 `/go/<slug>/`,嵌入模式为 `/embed/<slug>/` —— 而非外部线上地址。字段为纯增量,既有字段含义不变;可见性语义与站点一致。

#### Scenario: 请求包含外部项目的列表

- **WHEN** 匿名客户端 GET `/api/v1/projects/` 且存在 public 外部项目
- **THEN** 该项目出现在结果中,`kind` 为 external,`entry_url` 为其平台入口路径,`repo_url` 为其声明的源码地址或 null

#### Scenario: 请求公开外部项目详情

- **WHEN** 匿名客户端 GET 一个 public 外部项目的 `/api/v1/projects/<slug>/`
- **THEN** 返回 200,字段与列表端点一致

#### Scenario: 非公开外部项目不泄露

- **WHEN** 请求的 slug 属于 `authenticated`/`restricted` 或已停用的外部项目
- **THEN** 列表中不出现该项目,详情返回 404 且响应体不区分原因
