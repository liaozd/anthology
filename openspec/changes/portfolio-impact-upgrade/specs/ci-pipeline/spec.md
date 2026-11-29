# Spec Delta — ci-pipeline

## Purpose

用 CI 质量门持续证明工程严谨性:每次 push/PR 自动运行全量检查,徽章即时反映主干健康度,供招募者与客户第一眼验证。

## ADDED Requirements

### Requirement: push/PR 全量检查

每次向主干 push 与每个 PR,CI 自动运行依赖安装(uv 冻结锁 `--frozen`)、Django 系统检查与全量测试。

#### Scenario: 测试失败即红
- **WHEN** 任一测试失败或 check 不通过
- **THEN** workflow 失败(红),PR 上显示失败状态,失败不进入可合并信号

#### Scenario: 无外部服务依赖
- **WHEN** CI 运行
- **THEN** 仅使用 Django 内置 SQLite 测试运行器,不依赖 Postgres/Redis/LLM 上游,单次运行 10 分钟内完成

### Requirement: README 徽章

中英文两份 README 均展示 CI 状态徽章。

#### Scenario: 徽章反映主干状态
- **WHEN** main 分支最近一次 workflow 通过或失败
- **THEN** README 徽章显示对应状态
