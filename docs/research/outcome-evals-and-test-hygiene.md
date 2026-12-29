# 确定性单测卫生与黑盒结果评测（Outcome Evals）

**一手来源（2026）**：Anthropic — [*Demystifying evals for AI agents*](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)（2026）、[*Unhobbling agent harnesses*](https://claude.dev/blog/unhobbling-agent-harnesses)（2026-12-08）；OpenAI — 2026 Eval-Driven Development 与本地/CI 优先演进（Hosted Evals 于 2026-11-30 退役并转向 MIT Promptfoo）。

> **统合结论**：AI 高速产码后，人靠**双层白盒验证面**守住可诊断性与可重导向性：内层极薄单测守确定性不变量，外层黑盒 Eval 守产品目标并授权架构替换删旧。强制条款归属 [`rules/constitution.md`](../../rules/constitution.md) 与 [`docs/core/agentic-work-model.md`](../core/agentic-work-model.md)。

## 一、内层：确定性单测卫生边界（4 守 vs 3 禁）

| 维度 | 应该守住（4 类不变量） | 严禁出现（3 类伪测试，审计即删或重写） |
| :--- | :--- | :--- |
| **安全授权** | 越权拒绝、OS 沙盒、路径越界 Fail-Closed、凭据隔离 | **恒真 / Mock 假测**：替身自造返回值、从未触达真实逻辑 |
| **持久并发** | 原子写、历史备份与坏文件隔离、WAL 幂等、单树写锁 | **白盒水泥**：锁死私有拆分、调用次数或提示词字面，一改就炸 |
| **细腰契约** | 公开状态机矩阵、确定性解析边界、治理与结构机械守卫 | **空壳能力冒充**：用“不崩溃/非空/延迟通过”冒烟充当能力或感官验收 |
| **真实回归** | 真实故障最小回归，经 **`Broken by hand`** 确认删修即红 | **数字刷量**：无故障锚点、只为保测试数只增不减的样板断言 |

## 二、外层：黑盒结果评测四不变量（Anthropic 2026 原语）

由独立于 Agent Harness 的 **Evaluation Harness** 驱动每个 **Task**，多次 **Trial** 记录完整 **Transcript** 与环境终态 **Outcome**，交分层 **Grader** 判定：

1. **黑盒与实现无关（推倒重写试金石）**：只冻结真实输入与可观测终态（Grade outcomes, not paths）。删空现行代码换新引擎或原生全双工模型，同一组 Eval 须能**零修改复跑**。
2. **裁判与执行者物理分离**：改代码/调提示词者**严禁修改或削弱 Task 与 Grader**；裁判靠 **Reference Solution**（正解必过）、**`Broken by hand`**（破壁必败）与人工标定自证。
3. **按真相类型诚实分级（Swiss Cheese）**：客观物理/逻辑/安全 → 确定性 **Code Grader**；多轮与开放语义 → 窄二值 **Model Grader**（仅判 `Pass/Fail` 事实，禁模糊 1–5 分）+ **User Simulator** + **周期人工抽读原始 Transcript**；感官品味与人类真懂 → **严禁 LLM 替人打分**，机器批量产出**匿名盲测 A/B 并排对比**、人作 100% 终审。
4. **宽谱立 Spec 与以评促删**：目标清晰即立全维度地图（`spec-only` → `seeded` 20–50 条真实样本 → `active`）；Capability 看 `pass@k` + Partial Credit，饱和（`~100%`）即毕业为 Regression 改看 `pass^k`；新方案打平或胜出即获得删旧管线与拆脚手架的硬授权。

## 三、轻量落地（纯文本优先，禁自造重框架）

- 按需在业务仓维护单份 `docs/EVALS.md`（与 `docs/PRODUCT.md` 成对，由 `AGENTS.md` 路由）；Task 夹具与盲测记录纯文本随 Git 共管。
- 优先复用既有无头 CLI/单测跑样本；确需批量矩阵对比或看板时选用 MIT 开源运行器（如 Promptfoo、Inspect AI），不自造平行平台。
