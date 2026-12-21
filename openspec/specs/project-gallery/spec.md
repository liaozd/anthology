# project-gallery Specification

## Purpose

Gallery 首页是平台的对外入口:以卡片列表汇总所有已接入的投标演示项目,按访问者权限过滤,让客户在投标沟通中第一屏即可看到演示入口。

## Requirements

### Requirement: Gallery 展示演示项目列表

系统 SHALL 在 Gallery 首页以卡片列表展示已接入的演示项目。每张卡片 MUST 包含项目名称、一句话简介和进入该项目的入口链接。

#### Scenario: 访问者打开首页

- **WHEN** 访问者打开 Gallery 首页
- **THEN** 页面以卡片形式列出其有权查看的演示项目,每张卡片含名称、简介与入口链接

#### Scenario: 暂无任何演示项目

- **WHEN** 平台尚未接入任何演示项目
- **THEN** 首页展示空状态提示,而非空白或报错

### Requirement: Gallery 按可见性过滤

Gallery SHALL 仅展示当前访问者有权查看的演示项目。访问者无权查看的项目(包括受限项目)MUST 不出现在 Gallery 列表中。

#### Scenario: 匿名访问者只看到公开项目

- **WHEN** 匿名访问者(未登录)打开 Gallery 首页
- **THEN** 列表中仅出现可见性为公开(public)的演示项目,受限项目不出现

#### Scenario: 登录用户看不到未授权的受限项目

- **WHEN** 已登录但未被授权某受限项目的用户打开 Gallery 首页
- **THEN** 该受限项目不出现在列表中,该用户看不到其标题或存在性

### Requirement: 卡片展示项目元数据

每张卡片 SHALL 展示该项目声明式元数据中的标题、简介与标签(技术栈/领域)。元数据随项目接入声明,Gallery MUST NOT 要求为展示单个项目而修改 Gallery 自身代码。

#### Scenario: 新项目元数据自动展示

- **WHEN** 一个演示项目完成接入并声明了元数据
- **THEN** Gallery 卡片按其声明的标题、简介与标签展示,无需修改 Gallery 代码

### Requirement: 卡片入口链接指向项目挂载路径

每张卡片的入口链接 SHALL 指向该演示项目挂载的 URL 前缀。点击卡片后访问者进入该演示项目页面;对无权访问受限项目的访问者,入口行为遵循 project-access 能力的强制执行规则。

#### Scenario: 点击卡片进入演示项目

- **WHEN** 有权访问的访问者点击某项目卡片
- **THEN** 浏览器进入该项目挂载前缀下的页面

### Requirement: 统一视觉主题与移动端适配

平台页面(Gallery 首页、登录页等)SHALL 采用统一的深色科技感视觉主题;页面引用的样式与脚本 SHALL 由本站同源静态资源提供,不依赖外部 CDN;页面 SHALL 在移动端视口下正常浏览与操作。

#### Scenario: 移动端浏览 Gallery

- **WHEN** 以手机宽度的视口打开 Gallery 首页
- **THEN** 卡片以自适应布局正常展示,入口链接可正常点击

#### Scenario: 静态资源全部同源

- **WHEN** 检查平台页面引用的样式与脚本资源地址
- **THEN** 均为本站同源静态文件,不引用任何外部 CDN

### Requirement: 卡片案例入口

Gallery 卡片对已声明案例内容的 demo 增加 "Case study" 入口链接。

#### Scenario: 有案例页的 demo

- **WHEN** 某 demo 已同步至 Gallery 且存在案例页
- **THEN** 其卡片展示 "Case study" 链接,指向 `/cases/<slug>/`

#### Scenario: 无案例页的 demo

- **WHEN** 某 demo 未声明案例内容
- **THEN** 卡片保持既有形态,不出现案例入口
