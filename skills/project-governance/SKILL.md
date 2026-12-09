---
name: project-governance
version: 2.0.0
description: >
  为新项目或现有仓库建立极简、防腐败、按需生长的治理文档、模板脚手架与目录架构。
  当用户要求初始化项目文档、改造 AGENTS.md、梳理仓库结构或清理冗余文档债时使用。
  不适用于单次代码实现、日常功能开发、方案互搏审计或纯业务知识库整理。
---

# 项目治理 Skill

## 核心原则（设计推导见 [references/rationale.md](references/rationale.md)）

1. **代码管生死（Guard Tests），薄契约管边界（Thin Contracts）**：
   - **能写成单测的红线不留文字**：依赖方向、禁用写法、配置同步与台账一致性直接写进 `tests/` 守卫单测（失败带可执行修复指引）。
   - **薄契约只写代码表达不出的边界**：`docs/ARCHITECTURE.md`（超大型项目可拆 `docs/subsystems/*.md`）必须锁死**核心原语表（Core Primitives，建议 3~5 个、上限 7 个）**与 **Truth（唯一持久真相）vs Derived（纯函数派生，禁落盘副本）vs Cache（可重建缓存）** 权属，按实际垂直切分单向无环 DAG（禁 `service/handler/util` 水平泥球），记录职责边界、失败语义、淘汰方案（Why not X）并直接链向源码符号。
   - **纯净现在时 + 零文档税**：注释与文档只用现在时描述当前契约，禁写心路历程、待办打勾或 `"（已实现！）"`；意图与破壁证据写入 Git Commit Body，对外契约未变则内部重构零文档税。
2. **极简起步，按需裂变**：新/小项目只建根 `AGENTS.md`（~50 行）和 `README.md`，不预设空目录，不跨仓复制通用工程红线。
3. **斩断中间态（No Bureaucratic Artifacts）**：
   - **单份 `docs/PRODUCT.md` 封顶**：产品定位、模块、交互铁律与术语内聚一处，不拆散为 `PRD/DOMAIN/TERMS/RFC`；顶层代码目录 1:1 映射产品模块（Directory-as-Product）；高保真原型一旦转入生产即以生产代码为唯一视觉真源，及时退役早期草稿及文字版 `DESIGN.md`。
   - **稳定核心与易腐边缘隔离**：核心逻辑与高频突变外部适配分包隔离，长尾高维护模块定期剥离出主仓。
4. **错误复利与台账守卫**：独立打回按失效机制记 `docs/LESSONS.md`（`Seen N×`），累计 `3×` 或严重回归固化为守卫测试（需改契约交人裁定）并移至文末已晋升列表，首行 `<!-- reviewed-through: <sha> -->` 记录审计水位线。建有 `docs/FEATURES.md` 时用守卫单测锁死结构、词表与提交可追溯性，改共享内核/存储/协议须把受影响条目保守降为 `待复验`。
5. **两级漏斗与极简 Issue 表单**：海量外部反馈留在平台或 `.tmp/triage/` 只读去重聚类，仅立项执行的活跃里程碑进 `docs/TASKS.md`（滑动窗口仅留未结案 + 最近 1~2 锚点）；用 [assets/issue-templates/](assets/issue-templates/) 引导人类只填「坐标 + 现状/期望 + `- [ ]` 清单」配合 `[直接修] / [先讨论] / [先记着]` 开关。
6. **单一事实来源**：每类事实只有一个维护者，索引只路由不维护第二份摘要。

## 文档演进梯度（按真实痛点从 [assets/](assets/) 实例化）

| 阶段 | 仓库文档（模板见 `assets/`） | 触发条件（何时建立） |
| --- | --- | --- |
| L0 必选 | `AGENTS.md` / `README.md` | 任何仓库起步时（[agents.template.md](assets/agents.template.md) / [readme.template.md](assets/readme.template.md)） |
| L1 演化 | `docs/LESSONS.md` | 同类错误复发待晋升，或需要记录 `reviewed-through` 审计水位线时（[lessons.template.md](assets/lessons.template.md)） |
| L1 调度 | `docs/TASKS.md` | 跨会话长任务或双环队列按需建滑动调度板（[tasks.template.md](assets/tasks.template.md)） |
| L1 协同 | `.github/ISSUE_TEMPLATE/` | 人机频繁通过 GitHub Issue 协同反馈时（[issue-templates/](assets/issue-templates/)） |
| L2 产品 | `docs/PRODUCT.md` | 面向用户的业务产品（纯底层库/Infra 无需，[product.template.md](assets/product.template.md)） |
| L2 台账 | `docs/FEATURES.md` | 能力多到 1 分钟说不清、多端/多身份分别验收、按版本发布或旧验收易失效时（[features.template.md](assets/features.template.md)） |
| L2 契约 | `docs/ARCHITECTURE.md` | 多子系统或代码签名看不出跨模块契约与状态权属时（[architecture.template.md](assets/architecture.template.md)） |
| L2 表面 | `docs/DEPLOYMENT.md` | 产物需部署至外部环境且含不可逆风险时（[deployment.template.md](assets/deployment.template.md)） |
| L2 视觉 | `docs/DESIGN.md` | 尚无可运行原型/统一生产样式前临时使用，生产组件成型即退役（[design.template.md](assets/design.template.md)） |
| L3 扩展 | `docs/COMMUNITY.md` / `docs/adr/` | 开源社区 PR 预审 / 架构决策多到 `ARCHITECTURE.md` 装不下时（[community.template.md](assets/community.template.md) / [adr.template.md](assets/adr.template.md)） |

## 改造或初始化项目的五步循环

1. **盘点**：读现有 `README.md`、`AGENTS.md`、`CLAUDE.md`、构建脚本与目录，识别过期进度、重复副本与占位符。
2. **收敛根 `AGENTS.md`**：只留四项——一句话定位、核心红线（授权边界 / 显式不确定 / 临时与长期分离 / 架构自警与原语守恒 + 项目红线）、真实检查命令、实际存在的按需路由。
3. **剥离动态噪音**：把阶段进度、待办与测试计数移出 `README.md`/`AGENTS.md`（未完入 `TASKS.md`，已完交 Git），调研快照移出默认读取路径。
4. **按需实例化模板**：仅建当前有决策价值的文档；实例化时删尽说明注释、占位符与无用章节，**保留功能性元数据标记**（如 `<!-- reviewed-through: <sha> -->`）。
5. **验证冷启动**：确认新会话从 `AGENTS.md` 出发 1 次跳转找到目标契约、跑通验证且所有 Markdown 链接可解析。

## 停止规则

1. 多份文档对同一架构或业务边界冲突且源码无法证伪；2. 涉及批量移动或删除用户原始文档；3. 无法区分某目录是长期状态还是可重建缓存。

## 验收清单

- [ ] 根 `AGENTS.md` 控制在 ~50 行（Mono-repo $\le 100$ 行），稳定入口不含阶段、待办或测试计数
- [ ] 未预设空目录或空文档，实例化的模板无残留占位符与说明注释（元数据标记如 `reviewed-through` 已保留）
- [ ] 每类契约与状态单一所有者；建了 `docs/ARCHITECTURE.md` 时已锁死核心原语表（3~5，上限 7）与 Truth/Derived/Cache 权属
- [ ] 建了功能台账时，每条 `已验收` 可追至独立验收提交，动到共享内核/存储/协议所波及条目已降为 `待复验`
- [ ] 所有文档内相对链接与锚点均可解析
