# Agent Harness 演进双螺旋：效率工程（MiniMax Code）与拆绊马索减法（Anthropic Unhobbling）

**一手来源（2026-12）**：
- Anthropic — Lance Martin, [*Unhobbling agent harnesses*](https://claude.dev/blog/unhobbling-agent-harnesses)（2026-12-08）
- MiniMax — [*MiniMax Code: Harness Engineering for Agent Efficiency*](https://github.com/MiniMax-AI/minimax-code/blob/main/docs/MiniMax_Code_Technical_Report.pdf)（2026-12-09，53 页技术报告）

> **统合结论**：拆掉“教强模型怎么思考”的保姆式控制流脚手架（随模型升级迅速退化为高税反模式），只留并做精“省前缀缓存击穿、省多轮历史重读、守内核权限沙盒与省人类单线程注意力”的物理基础设施。本仓现行强制规范唯一归属 [`rules/constitution.md`](../../rules/constitution.md) 与 [`skills/empirical-research/SKILL.md`](../../skills/empirical-research/SKILL.md)。

---

## 一、Anthropic《Unhobbling》六类高税旧脚手架消融数据（特定评测负载）

| 旧脚手架反模式 | 报告实测消融代价 | 减法替代方案 |
| :--- | :--- | :--- |
| **逐工具调用复审员** | 单任务成本 **`+89%`**，准确率零提升 | 取消中间步监工；仅在终态做端到端验收并限重试轮次 |
| **强制子代理委派** | 比主模型按需自决成本 **`+55%`** | 只定义隔离边界，由主模型按上下文体量自决是否派子代理 |
| **强制二次核查仪式** | 注入重复核查口令成本 **`+23%`**，零收益 | 删除“请再次检查”式空泛口令 |
| **强调词堆砌与外置 `<think>`** | `"be extra careful"` 成本 **`+11%`** | 删 `IMPORTANT/MUST` 堆砌，直接调原生推理档位 |
| **过小死板预算与隐藏时钟** | 6k 窄预算使后半完成率从 `100% → 41%` | 透明暴露剩余预算与时钟，硬上限仅作兜底安全阀 |
| **死流程与碎片单用途窄工具** | 删 `>80%` 提示词规则零掉分；换通用原语输出 Token 降 `2/3` | 合并重叠窄工具为宽原语，仅在强制权限/状态机护栏处保留受控命令 |

---

## 二、MiniMax《MiniMax Code》效率公式与核心原语（同 M4 × 230 任务省 57.1% Token）

$$\text{Efficiency} = \frac{\text{Accepted Work}}{\text{Scarce Resource}} \quad (\text{subject to Non-Inferior Quality Gate})$$

同时优化 **Token 效率**（砍 $O(N^2)$ 历史重读税）、**注意力效率**（单主线程交互，只在关键决策打扰人）与 **杠杆效率**（高频闭环沉淀为低持有成本 Skill）：

1. **Window Freeze（段内前缀字节冻结）**：前缀缓存只匹配到首个差异字节（61-Skill 回放中中途改系统头白增 `~120k` Token）。可变状态绝不排在不可变前缀前；工具与 Skill 目录在单个压缩段内字节级冻结，中途变更仅作尾部短通知追加。
2. **Tool Search & PTC**：工具数超阈值时改用轻量索引按需装载 Schema；高频多步只读探测可用轻量沙盒脚本合并往返。
3. **比例双水位后台软压缩 + 原文按需回捞**（BEAM 1M 长对话评测数据）：
   - 纯 `0.95 L_max` 摘要无回捞得分 `0.47`；改为 **`0.6 L_max` 后台软压缩 + 开启原文按需回捞**后，该评测集主请求成本降 `26%~28%` 且得分保持 `0.65`（关掉回捞即跌回 `0.47`）。
   - **比例切段参考模型**：设可用上限 $L_{\max} = W - \min(O_{\max},\; W / 4)$，软水位 $L_{\text{soft}} = 0.6\,L_{\max}$，硬兜底 $L_{\text{hard}} = 0.95\,L_{\max}$，摘要头预算 $B_{\text{header}} = \min(0.2\,L_{\text{soft}},\; 25\text{k})$。在 $[0, L_{\text{soft}})$ 段内冻结前缀只追加尾部增量；越过 $L_{\text{soft}}$ 后在回合间隙后台生成带回合锚点的摘要目录并留存原始日志供读工具回捞（单轮突增穿 $L_{\text{hard}}$ 则退回同步兜底压缩）。压缩水位与工具规模均属负载实验参数，执行端必须独立强制权限与状态不变量。
