# AI-Native 产品反馈闭环、评测飞轮与受控 RSI 调研

- **事实核查日期**：2026-12-08
- **状态**：核心结论已并入 [`docs/core/agentic-work-model.md`](../core/agentic-work-model.md)、`feedback-loop`、`engineering-discipline`、`multi-agent-collab` 与 `project-governance` Skill；本文保留调研快照与出处核验。

---

## 一、调研背景与核心结论

在 Agent 主力编码时代，仅靠“内部构建 → 单测 → 合并”的右半环不足以驱动产品持续进化：闭源或本地优先产品无法天然依赖开源 Issue，传统意见表单因脱离故障现场摩擦过高而失效，而沉默流失（Silent Churn）往往占产品失败的绝大多数。与此同时，社区围绕“产品能否递归自我改进（RSI）”涌现出大量工程实践。

综合 18 项公开案例后，业界共识收敛为四点：

1. **没有无人值守的产品方向 RSI**：自主循环能否收敛而非发生 Reward Hacking 或熵增自毁，唯一前提是**存在客观、不可作弊、且编码 Agent 不可篡改的 Verifier（验证器）**。
2. **闭源与高质量反馈、严格隐私并不矛盾**：核心解法是“痛点毫秒现场一键脱敏诊断（明文预览 + 显式确认）+ 闭源公开纯反馈仓 + `Fail-Closed` 结构化错误码 + Clio 式隐私聚合”。
3. **评测必须自底向上长出来**：禁止先拍脑袋写通用 LLM-Judge；先人工读真实失败 Trace 做 Open Coding / Axial Coding，优先代码确定性校验，再将高难 Capability Evals 逐步毕业晋升为近 100% 通过的 Regression Evals。
4. **工程工厂的核心是“确定性护具 + 周期性逆熵 GC”**：Agent 会忠实放大仓库里已存在的坏模式；缺少修复式报错守卫、Blueprint 确定性外壳、硬性重试上限与定时净删行 GC，代码库必然在高频增量开发中迅速膨胀。

---

## 二、18 项案例机制快照

### 2.1 左端信号：反馈采集、隐私洞察与分诊

| 案例 | 核心机制 | 关键工程细节 | 失效边界 / 踩坑教训 |
| :--- | :--- | :--- | :--- |
| **Anthropic `Clio`** | 隐私保护自底向上洞察流水线（*Claude Insights and Observations*） | ① 小模型低温摘要并剥离 PII；② 提取结构化 **Facets**；③ 向量语义聚类；④ **$k$-anonymity 最小聚合阈值**（不足阈值丢弃/合并）；⑤ 独立 **Privacy Auditor** 复审簇标题防语义暴露；⑥ 层级分类树钻取。 | 原论文最小阈值依赖大规模用户；小体量或本地优先产品应将摘要脱敏下沉到**用户本机**，明文预览后再发。 |
| **Linear** | `Customer Requests` + `Triage Intelligence` + `Product Intelligence` | 外部工单/Slack/邮件挂接为 Issue 下的请求并保留客户层级权重；LLM 自动判重、打标、路由；PR 合入后自动反向通知提单人闭环；提供 GraphQL API / Webhook / Agent SDK 触发后台编码会话。 | 偏 B2B ARR 权重模型；C 端审美驱动产品盲从请求计数易滑向功能堆砌。 |
| **`anthropics/claude-code`** | 闭源核心 + 公开反馈壳仓库 + `/bug` `/feedback` | 核心 CLI 闭源，公开 GitHub 仓库集中承接社区 Issue 与复现讨论；客户端内置斜杠命令就地发起反馈。 | 曾出现自动化流程误将私仓 Issue 路由到公开仓、默认写入提交归因 trailer 引发隐私争议与企业策略拦截。**必须坚持本地明文预览与显式目标确认。** |
| **PostHog** | 定性反馈 × `Session Replay` / 日志绑定 | 应用内微调查/报错提交自动关联回放、错误日志与前序事件流，并支持 MCP/AI 调查汇总。 | 录屏对 Web SaaS 有效，但在私密内容/本地知识类产品中会泄露正文，必须降级为无正文状态机面包屑。 |
| **Cursor 社区论坛** | 高频社区论坛暴露复杂真实工作流缺陷 | 捕获真实项目长尾边界。 | 纯 AI 客服缺人工升级通道会引发严重信任摩擦；自主 `Auto` 模式缺硬终止条件易陷入无限自审死循环。 |
| **Raycast / Obsidian** | 闭源原生极速入口 & 本地优先纯文本 | 快捷键将反馈/建单摩擦压至 1 秒；闭源本体 + 公开社区论坛 + 本地 Markdown 数据主权。 | 证明闭源与强社区反馈、用户所有权兼容。 |

### 2.2 评测飞轮

| 案例 | 核心机制 | 关键工程细节 |
| :--- | :--- | :--- |
| **Hamel Husain《Your AI Product Needs Evals》** | 三层评测 + 扎根理论错误分析 + Shadow Mode | Level 1（每次改动必跑的确定性断言）→ Level 2（定期 Trace 审阅与 LLM-Judge）→ Level 3（重大里程碑 A/B）；**Shadow Mode** 后台跑真实流量收集 Trace；先读 ~100 条真实 Trace 做 **Open Coding → Axial Coding → 频次/严重度表**（通常 2–3 类占 60%+ 失败），且须由领域专家/产品负责人主导。 |
| **Anthropic《Demystifying evals for AI agents》** | 多步工具调用 Agent 评测 | 从 **20–50 个真实失败案例**起步；Grader 优先级 **Code-based > Model-based > Human 校准锚**；区分 **Transcript（过程）** 与 **Outcome（终态）**；用 **`pass@k`**（$k$ 次至少成 1 次）测探索能力、**`pass^k`**（$k$ 次全成）测生产一致性；低通过率 **Capability Evals** 达标后毕业晋升为近 100% **Regression Evals**。 |

### 2.3 中环执行：线上故障 → 自主 PR 工厂

| 案例 | 触发源 / 规模 | 沙盒与验证机制 | 核心架构洞见 |
| :--- | :--- | :--- | :--- |
| **Stripe `Minions`** | Slack / CLI；每周合入 **1,300+** Agent PR | 预热 EC2 Devbox（~10s 启动，用完即弃）+ Goose 引擎分支 + Toolshed MCP（~500 工具）。 | ① **Blueprints**：确定性节点（lint/autofix/push/test）与 Agent 节点交替，LLM 无权跳过；② 预抓上下文后**仅暴露 ~15 个窄工具**；③ **CI 硬上限 = 2 轮**，超限即停交人。 |
| **Ramp `Inspect`** | 后台多人协作触发；占合并 PR 约 **30%+** | Modal 轻量 VM + 每 ~30 分钟预热镜像/快照 + 完整运行栈、Datadog/Sentry 与视觉截图。 | 从开环转为闭环自验（含 UI 截图）直到全绿再交人；新瓶颈转为人工 Review 与 CI 可靠性。 |
| **Sentry `Seer`** | 线上未捕获异常 / 性能退化 | 消费堆栈、面包屑、分布式 Span、日志与 Profiling + 代码仓关联。 | 追溯真正引发故障的源头行而非抛出帧；先算 **Actionability Score** 过滤，再直接开 PR 或向外部 Coding Agent 移交结构化根因包。 |
| **Spotify `Honk`** | Fleet Management 跨数千微服务批量维护 | K8s 沙盒 + Claude Agent SDK + 极简工具集 + 独立 Linux/macOS 构建验证 Stop Hook。 | **关键反转**：早期叠加的独立 **LLM-as-a-Judge** 在前沿模型成熟与确定性 CI 收紧后被**彻底移除**，证明确定性裁判才是承重墙。 |
| **StrongDM `Software Factory`** | 激进“暗黑工厂”（Level 5 自治） | **Digital Twin Universe**（Okta/Jira/Slack 等内存克隆）+ **仓外 Holdout 场景集**。 | 仓外 Holdout Set 可防针对可见单测过拟合；但“不写也不审代码”不适用于重审美、重交互 C 端产品。 |
| **GitHub Agentic Workflows (`gh-aw`)** | 定时 / Issue / PR 事件驱动 | Markdown + YAML frontmatter 编译为 `.lock.yml` Actions，跑在受限防火墙沙盒内。 | **默认严格只读（Read-Only）** + **`safe-outputs`** 写分离下游作业（配 `max: N` 上限）+ 网络域名白名单 + 威胁检测，有效阻断外部恶意 Issue 的 Prompt Injection。 |

### 2.4 复利工程与 RSI 边界

| 案例 | 核心机制 | 关键工程细节 |
| :--- | :--- | :--- |
| **OpenAI《Harness Engineering》** | *"Humans steer. Agents execute."*（5 个月 ~100 万行代码） | 精简目录式 `AGENTS.md`；**Golden Principles** 写成自定义 Linter/结构测试且**报错自带修复指令（Remediation Instructions）**；后台定时 **Garbage Collection** PR 取代不可扩展的手工“周五清理日”；每 Git Worktree 独立 dev server 与日志/指标管道。 |
| **Every《Compound Engineering》** | 80% Plan+Review / 20% Work；`EveryInc/compound-engineering-plugin` | `/ce-ideate` → `/ce-brainstorm` → `/ce-plan` → `/ce-work`（TDD）→ `/ce-compound`（沉淀 `docs/solutions/`）。注意无晋升淘汰的文字方案库长期会腐败，应优先晋升为可执行守卫测试。 |
| **Karpathy `autoresearch`** | 三文件单卡过夜 RSI | 不可变 `prepare.py`（裁判）+ 唯一可写 `train.py` + 人类 `program.md`；固定 **5 分钟**墙钟预算、词表无关指标 **`val_bpb`**、原子 `keep / git revert` + `results.tsv` 账本。界定了全自动无人值守 RSI 的四条硬前提。 |
| **Duolingo `Birdbrain`** | 半衰期回归（HLR） | 用 $p = 2^{-\Delta/h}$ 将个体记忆半衰期建模为连续潜变量，实时匹配能力与难度；属于**运行期个体自适应（Runtime RSI）**，与代码仓迭代正交。 |

---

## 三、跨领域反证门禁记录

对照 [`ai-native-first-principles.md`](../core/ai-native-first-principles.md) 的三场景反证要求：

| 候选原则 | 系统基础设施 | 商业 Web/客户端 | 游戏/高频引擎 | 处置 |
| :--- | :---: | :---: | :---: | :--- |
| RSI 三同心圆边界 | ✓ | ✓ | ✓ | 并入 `docs/core/agentic-work-model.md` |
| 不可变裁判四前提（`autoresearch` 模式） | ✓ | ✓ | ✓ | 并入 `docs/core/`、`engineering-discipline` 与 `feedback-loop` |
| 守卫报错自带修复指令 + 周期逆熵 GC（`net LOC < 0`） | ✓ | ✓ | ✓ | 并入 `engineering-discipline` |
| Blueprint 外壳 + ≤2 轮 CI + 只读默认/`safe-outputs` | ✓ | ✓ | ✓ | 并入 `multi-agent-collab` |
| 隐私安全反馈 + Open/Axial 错误分析 + 评测飞轮 | ✓ | ✓ | ✓ | 独立为按需挂载 Skill `feedback-loop`（L2+ 上线触发） |
| 录屏回放 / ARR 排序 / 无限追加 `docs/solutions/` / 暗黑工厂不审代码 | ✗ | 部分 ✓ | ✗ | 拒绝升格为全局规则，仅保留在 `references/` 标明边界 |

---

## 四、公开参考链接

- OpenAI — *Harness engineering: leveraging Codex in an agent-first world*: https://openai.com/index/harness-engineering/
- Stripe Dev Blog — *Minions: Stripe's one-shot, end-to-end coding agents*: https://stripe.dev/blog/minions
- Ramp Builders — *Why We Built Our Background Agent*: https://builders.ramp.com/post/why-we-built-our-background-agent
- Anthropic — *Clio: Privacy-preserving insights into AI use*: https://www.anthropic.com/news/clio
- Anthropic — *Demystifying evals for AI agents*: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
- Hamel Husain — *Your AI Product Needs Evals*: https://hamel.dev/blog/posts/evals/
- Andrej Karpathy — *autoresearch*: https://github.com/karpathy/autoresearch
- 其余官方检索词：`EveryInc/compound-engineering-plugin`、`github/gh-aw`（GitHub Agentic Workflows）、`Spotify engineering blog Honk`、`Sentry Seer Autofix`、`Simon Willison StrongDM Software Factory`、`Linear Customer Requests / Triage Intelligence`、`Settles & Meeder Half-Life Regression Duolingo Birdbrain`、`PostHog Session Replay user feedback`。
