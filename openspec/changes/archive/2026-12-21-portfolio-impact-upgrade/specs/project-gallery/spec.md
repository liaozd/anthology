# Spec Delta — project-gallery(已有能力,增量)

## ADDED Requirements

### Requirement: 卡片案例入口

Gallery 卡片对已声明案例内容的 demo 增加 "Case study" 入口链接。

#### Scenario: 有案例页的 demo
- **WHEN** 某 demo 已同步至 Gallery 且存在案例页
- **THEN** 其卡片展示 "Case study" 链接,指向 `/cases/<slug>/`

#### Scenario: 无案例页的 demo
- **WHEN** 某 demo 未声明案例内容
- **THEN** 卡片保持既有形态,不出现案例入口
