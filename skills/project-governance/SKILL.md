---
name: project-governance
version: 1.8.0
description: >
  为新项目或现有仓库建立极简、防腐败、按需生长的 Agent 治理文档与目录架构。
  当用户要求初始化项目文档、改造 AGENTS.md、梳理仓库治理规范或清理冗余文档时使用。
  不适用于单次代码实现、日常功能开发或纯业务知识库整理。
---

# 项目治理 Skill

## 核心原则（设计推导见 [references/rationale.md](references/rationale.md)）

1. **AI-Native 选型剃刀**：新项目优先物理性能与编译器确定性最强的原生方案，不引入迁就人类手写速度的妥协胶水（三问与准则见 `engineering-discipline`）。
2. **代码管生死（Guard Tests），薄契约管边界（Thin Contracts）**：
   - **能写成单测的红线不留文字**：依赖方向、禁用写法、配置同步与台账一致性直接写进 `tests/` 守卫单测（失败带修复指引）。
   - **架构文档只写代码表达不出的边界，只链符号不抄代码**：`docs/ARCHITECTURE.md`（或大型项目 `docs/subsystems/*.md`）必须锁死**核心原语表（Core Primitives，建议 3~5 个、上限 7 个）**与**唯一持久真相（Truth）vs 纯函数派生（Derived，禁落盘同步副本）vs 可重建缓存（Cache）**权属，记录模块职责、状态流转、失败语义及淘汰方案（Why not X）并链向源码符号；对外契约不变时内部重构零文档税。
   - **纯净现在时 + Commit Body 留痕**：文档与注释一律使用现在时，禁写推导心路、进度打勾或 `"（已实现！）"`；意图、根因与破壁证据入 Commit Body。
3. **极简起步，按需裂变**：新/小项目只建根 `AGENTS.md`（~50 行）和 `README.md`，不预设空目录，不跨仓复制通用规则。
4. **斩断冗余中间态，按变化率分层**：
   - **单份 `docs/PRODUCT.md` 封顶**：产品定位、模块、交互与术语内聚一处，不拆散为 `PRD/DOMAIN/TERMS/RFC`；高保真原型一旦转入生产即以生产代码为唯一视觉真源，及时退役静态草稿及文字版 `DESIGN.md`。
   - **目录即产品（Directory-as-Product）+ 稳定核心/易腐边缘隔离**：按业务领域或物理机制垂直分包（禁 `service/handler/util` 水平大泥球），显式组装单向无环 DAG，**具体分层与层数按项目实际由 `ARCHITECTURE.md` 定义（不套用固定层数）**；长尾易腐内置模块定期剥离退场（细则见 `engineering-discipline`）。
5. **错误复利漏斗与周期性逆熵审计**：独立打回按失效**机制**记 `docs/LESSONS.md`（`Seen N×`），累计 `3×` 或严重回归固化为守卫测试（需改契约交 Brain/人，拓扑 B 标 `blocked`），晋升后移出正文留文末记录；`<!-- reviewed-through: <sha> -->` 水位线与冷审计规则以 `multi-agent-collab` 为准。
6. **两级任务漏斗与人机极简 Issue 协议**：
   - **仓外 Triage vs 仓内 `docs/TASKS.md`**：海量外部 Issue/PR 留外部平台或 `.tmp/triage/` 只读去重聚类（采集、错误编码与写隔离细则见 `feedback-loop`），仅经 Brain 确认立项的活跃里程碑进 `docs/TASKS.md`（滑动队列规则见 `multi-agent-collab`）。
   - **人机极简 Issue 开关**：以 `.github/ISSUE_TEMPLATE/`（母版见 [assets/issue-templates/](assets/issue-templates/)）引导人类只填「坐标 + 现状/期望 + `- [ ]` 清单」：`[直接修]` 直接修完交付；`[先讨论]` **严禁先写代码**，先查代码给 2–3 个带取舍选项对齐再动工；`[先记着]` 入待办池；未走模板的口语 Issue 用 3 行帮规整要点与开关。
7. **单一事实来源**：每类事实只有一个所有者，索引只指路不维护第二份摘要。

## 文档演进梯度（按真实痛点触发）

仅当出现右侧触发条件时，从 [assets/](assets/) 实例化对应文档（`*.template.md`）：

| 阶段 | 文档 | 回答的问题 | 触发条件（何时建立） |
| --- | --- | --- | --- |
| L0 必选 | `AGENTS.md` | Agent 边界、验证命令与按需路由 | 任何需要 Agent 协作的仓库起步时 |
| L0 必选 | `README.md` | 项目是什么、如何安装与运行 | 任何独立项目起步时 |
| L1 演化 | `docs/LESSONS.md` | 待晋升失效机制（`Seen N×`）与审计水位线 `reviewed-through` | 同类错误重复发生，或启用双环协作需承接审计水位线时 |
| L1 调度板 | `docs/TASKS.md` | 活跃里程碑队列、切片 `Scope` 与状态 | 跨会话长任务按需建（收官即删）；双环协作时作滑动调度板（仅留未结案 + 最近 1~2 锚点，细则见 `multi-agent-collab`） |
| L1 协同 | `.github/ISSUE_TEMPLATE/` | 20 秒极简反馈单与 `[直接修] / [先讨论]` 开关 | 人机频繁通过 GitHub Issue 协同迭代时（`01-fix.yml` + `02-discuss.yml` + `config.yml`） |
| L2 产品 | `docs/PRODUCT.md` | 服务谁、核心模块、交互铁律与 Non-goals | 面向用户的业务产品（纯底层库/Infra 无需建立） |
| L2 台账 | `docs/FEATURES.md` | 用户能力验收状态、最近独立验收、缺口与回归测试 | 能力多到 1 分钟说不清、多端/多身份分别验收、按版本发布或出现旧验收失效时（联动见 `multi-agent-collab`） |
| L2 契约 | `docs/ARCHITECTURE.md` | 子系统职责、核心原语表、单向 DAG、Truth/Derived/Cache 权属与 Why not X | 多子系统或签名看不出跨模块契约（超大仓拆 `docs/subsystems/*.md`） |
| L2 表面 | `docs/DEPLOYMENT.md` | 构建、部署、核验与回滚 | 产物需部署到外部环境且含不可逆风险 |
| L2 上线 | `feedback-loop`（按需挂载） | 脱敏反馈采集、Open/Axial 错误分析、评测飞轮与半 RSI | 进入内测/发版且有真实用户或线上报错（0→1 原型期禁止） |
| L2 可选 | `docs/DESIGN.md` | 视觉气质、配色与禁用风格 | 尚无可运行原型/生产样式时（生产组件成型即退役） |
| L3 扩展 | `docs/COMMUNITY.md` / `docs/adr/` | 社区 PR 安全预审 / 大量独立架构决策周期 | 开源社区预审 / 决策多到 `ARCHITECTURE.md` 装不下时 |

## 改造或初始化项目的五步循环

1. **盘点**：读现有 `README.md`、`AGENTS.md`、`CLAUDE.md`、构建脚本与目录，识别过期进度、重复副本与占位符。
2. **收敛根 `AGENTS.md`**：用 [assets/agents.template.md](assets/agents.template.md) 重建，只留四项：一句话定位、核心红线（授权边界 / 显式不确定 / 临时与长期分离 / 架构自警与原语守恒 + 项目红线）、真实检查命令、实际存在的按需路由。
3. **剥离动态噪音**：把阶段进度、待办与测试计数移出 `README.md`/`AGENTS.md`（未完进 `TASKS.md`，已完交 Git），调研历史移出默认读取路径。
4. **按需实例化模板**：只建当前有决策价值的文档；实例化时删尽模板说明注释、占位符与无用章节，**保留功能性元数据标记**（如 `docs/LESSONS.md` 首行 `<!-- reviewed-through: <commit-sha> -->`）。
5. **验证冷启动**：确认新 Agent 从 `AGENTS.md` 出发 1 次跳转找到契约、跑通验证并确认所有 Markdown 链接可解析。

## 停止规则

1. 多份文档对同一架构或业务边界冲突且源码无法证伪；2. 涉及批量移动或删除用户原始文档；3. 无法区分某目录是长期状态还是可重建缓存。

## 验收清单

- [ ] 根 `AGENTS.md` 控制在 ~50 行（大型 Mono-repo $\le 100$ 行），稳定入口不含阶段、待办或测试计数
- [ ] 未预设空目录或空文档，实例化的模板无残留占位符与说明注释（元数据标记如 `reviewed-through` 已保留）
- [ ] 每类契约与状态单一所有者；建了 `docs/ARCHITECTURE.md` 时已锁死核心原语表（3~5，上限 7）与 Truth vs. Derived 权属
- [ ] 建了功能台账时，每条 `已验收` 可追至独立验收提交，动到共享内核/存储/协议所波及条目已降为 `待复验`
- [ ] 所有文档内相对链接与锚点均可解析

---
参考：[references/rationale.md](references/rationale.md) · [assets/](assets/)
