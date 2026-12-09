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

1. **新项目选型用 AI-Native 选型剃刀**：优先物理性能与编译器确定性最强的原生方案，不引入只为迁就人类手写速度的妥协层；选型三问与准则以 `engineering-discipline` Skill 为准。
2. **代码管生死（Guard Tests），薄契约管边界（Thin Contracts）**：
   - **能写成单测门禁的规则不写进文档**：模块依赖方向、禁用语法/API、配置同步等架构红线，直接写进 `tests/` 下的架构守卫单测。
   - **架构文档只写代码表达不出的边界，只链符号不抄代码**：`docs/ARCHITECTURE.md`（或大型项目的 `docs/subsystems/*.md`）必须锁死**核心原语表（Core Primitives，建议 3~5 个、上限 7 个）**与**唯一持久真相（Truth）vs 纯函数派生（Derived）vs 可重建缓存（Cache）**的权属边界，记录模块职责、状态流转、失败语义及拒绝过的替代方案（Why not X），并直接链接源码文件与符号名；只要对外契约不变，内部重构无需改文档。
   - **不写“心路历程”，一律使用现在时**：注释与文档只写当前生效的契约，删除推导过程、验收打勾清单与 `"（已实现！）"` 等状态标注。
   - **台账同样由守卫锁住**：建了 `docs/FEATURES.md` 时，用守卫单测检查它的表格结构与状态词表、每条已验收都能追到真实存在的验收提交、回归测试表与条目一一对应，台账才不会悄悄失真。
3. **极简起步，按需裂变**：新项目或小项目只建根 `AGENTS.md`（控制在 50 行内）和 `README.md`，不预设空目录，不跨仓复制静态通用标准。
4. **斩断冗余中间态，按变化率物理分层（No Bureaucratic Artifacts & Core vs. Volatile Edge）**：
   - **单份 `docs/PRODUCT.md` 封顶**：产品定位、模块、交互与领域概念内聚于一份文档，不拆散为 `PRD / DOMAIN / TERMS / RFC`。
   - **目录即产品（Directory-as-Product）**：顶层目录直接映射产品核心模块或垂直物理机制；按业务领域或物理机制垂直分包（不按 `service / handler / repository / util` 等技术工种水平分层）、包间单向无环、在 `main` 入口显式组装依赖，细则以 `engineering-discipline` Skill 为准，具体分层由各项目 `ARCHITECTURE.md` 定义。
   - **核心稳定态与长尾易腐态物理隔离（Core vs. Volatile Edge & Retire Stack）**：高确定性内核与高频突变的外部适配层分包或经插件宿主隔离，并用守卫单测锁死单向引用（细则见 `engineering-discipline`）；对维护成本高或合规风险大的长尾内置模块，定期剥离至外部插件并从主仓彻底移除（Retire Stack）。
   - **唯一视觉真源（Single Visual Truth）**：建仓初期高保真原型一旦转入生产组件，即以生产代码与样式系统（Production-as-Truth）为唯一演进真源，及时退役早期静态草稿且不再额外维护重复的文字版 `DESIGN.md`（防止 Agent 被过时的早期原型误导）。
5. **错误复利漏斗（`LESSONS.md` → 守卫单测或正式契约）、周期性逆熵审计（`Auditor`）与 Commit Body 审计账本**：
   - **日常按机制记账与晋升（`docs/LESSONS.md`）**：平时一次通过的里程碑零额外开销；独立验收打回时按背后失效的**机制**（而非表面症状）记入 `docs/LESSONS.md` 并累加 `Seen N×`。累计 `Seen 3×` 或属严重回归时，能机械校验的固化为覆盖输入维度的 `tests/` 守卫测试，需修改契约文档或 Skill 的交 Brain 与人裁定；晋升后从正文移入文末已晋升列表，保留机制名与目标链接（具体分诊与执行循环以 `multi-agent-collab` Skill 为准）。
   - **周期性逆熵审计（Fresh-Context Auditor）**：`docs/LESSONS.md` 首行 `<!-- reviewed-through: <sha> -->` 记录最近一次审计的水位线；触发条件、派生方式与实证门槛以 `multi-agent-collab` Skill 为准。
   - **纯净现在时文档 + Commit Body 留痕**：文档与注释永远保持现在时态的纯净契约，而每次修改的意图/根因、破壁验证证据与未覆盖边界按需写入 Git Commit Body，供 `git log / git blame` 永久审计。
6. **两级任务漏斗（海量外部 Triage vs. 仓内活跃调度板 `docs/TASKS.md`）与人机极简 Issue 协议**：
   - **第一级（仓外/边缘分诊漏斗 Triage）**：当面对数百上千个外部 Issues、PR 或零散反馈时，不直接灌入仓库 Markdown 制造噪音；原始反馈留在外部平台或 `.tmp/triage/` 中，由只读分诊（Triage）批量去重、聚类归并、筛除缺复现步骤或触碰安全红线的噪音（闭源隐私脱敏采集、自底向上 Open/Axial 错误编码、评测飞轮与安全写分离细则以 `feedback-loop` Skill 为准）；
   - **第二级（仓内活跃里程碑调度板 `docs/TASKS.md`）**：只有经 Brain 确认近期真正立项执行的活跃里程碑（含各切片的写作用域 `Scope` 与验收契约），才进入仓库的 `docs/TASKS.md` 进行单文件滑动队列与多 Worktree 并行调度；
   - **人机极简 Issue 响应协议**：面向人类产品负责人通过 GitHub Issue 提体验反馈/想法时，优先用 `.github/ISSUE_TEMPLATE/`（母版见 [assets/issue-templates/](assets/issue-templates/)）在界面端提醒人只填「坐标 + 现状/期望 + `- [ ]` 清单」，并按标题/标签决策开关分流——`[直接修]`（事实明确无分歧，直接修完验证交付）、`[先讨论]`（有设计/架构权衡，**严禁先写代码**，先读代码给 2–3 个带取舍方案对齐再动工）、`[先记着]`（记入待办池不打断主线）；遇到未走模板的口语化 Issue，Agent 先用 3 行帮人规整要点与开关，绝不要求人填官僚表单。
7. **单一事实来源**：每类事实只有一个维护位置，其他文档通过链接路由。目标契约、在途工作与验收现状分属契约文档、`docs/TASKS.md` 与按需建立的 `docs/FEATURES.md`；索引只负责指路，不维护第二份阶段摘要。

## 文档演进梯度（按真实痛点触发）

不为项目规模或文件数量机械套用整套模板。仅当出现右侧的真实触发条件时，才从 [assets/](assets/) 实例化对应文档：

| 阶段 | 文档 | 回答的问题 | 触发条件（何时建立） |
| --- | --- | --- | --- |
| L0 必选 | `AGENTS.md` | Agent 的边界、验证命令与读取路由 | 任何需要 Agent 协作的仓库起步时 |
| L0 必选 | `README.md` | 项目是什么、如何安装与运行 | 任何独立项目起步时 |
| L1 演化 | `docs/LESSONS.md` | 踩过什么反直觉的坑、哪条机制待晋升（含 `Seen N×` 计数与 Auditor 水位线） | 同一类错误重复发生，需要留存失败证据并在满 3 次时晋升为单测门禁；或启用双环多 Agent 协作时用于承接 `reviewed-through` 水位线（初始化或首次审计建立） |
| L1 调度板 | `docs/TASKS.md` | 当前活跃队列有哪些待办里程碑、各切片的写作用域（`Scope`）与状态是什么 | 单 Agent 简单项目仅在跨会话长任务时按需临时建立（收官即删）；启用双环多 Agent 协作时作为常驻轻量滑动调度板，格式、模板与提交规则见 `multi-agent-collab` Skill（仅保留未结案区块 + 最近 1~2 个已结案锚点，不堆砌历史验收大表，详细验证证据写入 Git Commit Body） |
| L1 协同 | `.github/ISSUE_TEMPLATE/` | 人类向 Agent 提体验问题/新想法的 20 秒极简表单与 `[直接修] / [先讨论]` 开关 | 人机并行体验与开发、频繁通过 GitHub Issue 提单时，从 [assets/issue-templates/](assets/issue-templates/) 按项目平台定制实例化（`01-fix.yml` + `02-discuss.yml` + `config.yml`） |
| L2 产品 | `docs/PRODUCT.md` | 服务谁、核心模块与交互铁律、明确不做什么 | 面向用户的业务产品（纯底层库/Infra 无需建立） |
| L2 台账 | `docs/FEATURES.md` | 现在什么能用、凭什么、还缺什么：每条用户能力的验收状态、最近一次独立验收、已知缺口与回归测试 | 面向用户的产品出现任一情况：能力多到无法凭 `TASKS.md` 与 `git log` 在 1 分钟内说清现状；有多个宿主、平台或用户身份要分别验收；要按版本发布；出现过“以为做完了其实没验”，或重构后旧验收悄悄失效。格式见 [assets/features.template.md](assets/features.template.md)，与里程碑的联动见 `multi-agent-collab` Skill |
| L2 契约 | `docs/ARCHITECTURE.md` | 子系统职责、单向 DAG 边界、状态所有权与淘汰方案 | 存在多子系统，或代码签名看不出跨模块契约（超大型仓库可按子系统拆为 `docs/subsystems/*.md`） |
| L2 表面 | `docs/DEPLOYMENT.md` | 如何构建、部署、核验与回滚 | 产物需部署到外部环境才生效，且含不可逆风险 |
| L2 上线 | `feedback-loop`（按需挂载 Skill） | 闭源/上线产品如何隐私安全地回收用户问题、做错误分析、建评测飞轮与受控自迭代 | 产品已进入内测/发版阶段，出现真实外部用户、沉默流失或持续线上报错（0→1 原型期禁止提前堆砌） |
| L2 可选 | `docs/DESIGN.md` | 视觉气质、配色排版、禁用风格 | 仅有视觉产出但尚无可运行原型或统一生产 `styles.css` 时（一旦生产组件成型即退役） |
| L3 扩展 | `docs/COMMUNITY.md` | Agent 如何安全审查社区 PR/Issue | 开源项目且由 Agent 参与社区 PR/Issue 预审 |
| L3 扩展 | `docs/adr/` | 复杂架构决策的生命周期（`proposed / implemented / rejected`） | 仅当架构决策极多、无法内联在 `ARCHITECTURE.md` 的关键决策章节时才独立建目录 |

## 改造或初始化项目的五步循环

### 1. 盘点现有入口与事实源
- 读取现有的 `README.md`、`AGENTS.md`、`CLAUDE.md`、构建脚本与目录结构。
- 识别过期状态（如半年前的“当前进度”）、重复维护的副本和无效占位符。

### 2. 收敛根入口（`AGENTS.md`）
使用 [assets/agents.template.md](assets/agents.template.md) 建立或重写根 `AGENTS.md`，只保留四件事：
- **项目定位**：一句话说明服务对象与职责边界。
- **核心红线**：3~5 条不可逾越的底线（授权边界、显式不确定、当前与长期分离 + 项目特有红线）。
- **验证入口**：调用脚本或配置定义的真实检查命令（如 `pnpm test`、`make check`）。
- **按需路由**：指向实际存在的 `docs/*.md` 或子模块入口，不存在的文档不留死链。

### 3. 剥离动态状态与历史噪音
- 把散落在 `README.md` 或 `AGENTS.md` 里的“当前待办、阶段进度、测试数量”移出：需要跨会话调度或交接的放入 `docs/TASKS.md`（用完即滑动清理，不追加完成日志），已完成的直接删除（交由 Git 历史留存）。
- 把历史调研、一次性会话指令移出默认读取路径。

### 4. 按触发条件补充契约文档
- 对照“文档演进梯度”，只建立当前已有明确决策价值的文档。
- 实例化 [assets/](assets/) 中的模板时，必须删除模板说明注释、占位符和无用章节，保留模板明确声明的功能性元数据标记（例如 `docs/LESSONS.md` 首行的 `<!-- reviewed-through: <commit-sha> -->` 审计水位线）。

### 5. 验证冷启动路径
- 检查新的 Agent 从 `AGENTS.md` 出发，能否在 1 次跳转内找到目标模块的契约、跑通验证命令并开始任务。
- 检查所有 Markdown 链接是否真实可解析。

## 停止规则

遇到以下情况时停下来交给人裁定：
1. 现有多份文档对同一架构边界或业务规则的描述互相冲突，且源码无法证伪；
2. 涉及批量移动或删除用户原始文档；
3. 不清楚某个目录是长期状态（不可删）还是可重建缓存。

## 验收清单

- [ ] 根 `AGENTS.md` 控制在 50 行左右（复杂 Mono-repo 不超过 100 行）
- [ ] 稳定入口（`README.md` / `AGENTS.md`）不包含当前阶段、待办列表或测试计数
- [ ] 没有为了凑结构而建立的空文档或残留 `<占位符>` 的模板文件
- [ ] 每类契约与状态只有一个维护所有者，其余位置通过链接引用
- [ ] 建了功能台账时，每条 `已验收` 都能追到一次独立验收的提交，之后被改动动到的条目（含改动共享内核/底层存储/公共协议所波及的受影响子系统）已保守降为 `待复验`
- [ ] 建了 `docs/ARCHITECTURE.md` 时，已锁死核心原语表（3~5 个，上限 7 个）及 Truth vs. Derived 状态所有权边界
- [ ] 所有文档内链接均可解析

---

深度参考：
- [references/rationale.md](references/rationale.md) — 为什么拒绝跨仓大副本、Mono-repo 治理边界与规则演化漏斗
- [assets/](assets/) — 纯净版按需文档模板（`.template.md`）
