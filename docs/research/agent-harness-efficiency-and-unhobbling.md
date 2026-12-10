# Agent Harness 演进双螺旋：效率工程（MiniMax Code）与拆绊马索减法（Anthropic Unhobbling）

**事实核查时间**：2026-12-10  
**一手来源**：
- Anthropic / Claude Developer Blog — Lance Martin，[*Unhobbling agent harnesses*](https://claude.dev/blog/unhobbling-agent-harnesses)（2026-12-08；承接 2026-03 *Harness design for long-running application development* 与 2026-04 *Scaling Managed Agents: Decoupling the brain from the hands*）
- MiniMax — [*MiniMax Code: Harness Engineering for Agent Efficiency*](https://github.com/MiniMax-AI/minimax-code/blob/main/docs/MiniMax_Code_Technical_Report.pdf)（2026-12-09，53 页技术报告，MIT 开源仓 [`MiniMax-AI/minimax-code`](https://github.com/MiniMax-AI/minimax-code)）

---

## 一、第一性统合命题：该拆什么，该做精什么？

2026 年 12 月前后脚发布的两份重磅报告表面上方向相反——Anthropic 呼吁**拆掉 Harness 给强模型松绑**，MiniMax 呼吁**深耕 Harness 工程压降 57% 成本**——落回第一性原理实则是**同一枚硬币的正反两面**：

> **拆掉“教模型怎么思考”的保姆式控制流脚手架（Cognitive Hobbling），只留并做精“省物理 I/O、缓存与人类注意力税”的操作系统级极薄原语（Physical Infrastructure）。**

- **随模型变强会迅速腐化的层（必须定期消融删除）**：替旧弱模型兜底的固定思考步骤、逐工具调用复审员、强制子代理分工、满屏 `MUST`/`IMPORTANT` 强调词、过细的单用途窄工具与死板低预算倒计时。
- **无论模型多强都绕不过去的物理定律（必须工程化做深）**：API 前缀缓存“首字节不同即整段失效”的物理机制、$O(N^2)$ 多轮历史重读的二次方上下文税与长尾注意力稀释（Context Rot）、OS 内核级权限隔离沙盒，以及人类单线程注意力的监督带宽。

---

## 二、Anthropic《Unhobbling agent harnesses》实证消融与六大反模式

核心洞见：**Harness 中的每一个规则与脚手架，本质上都是对“旧模型自己做不到什么”的一条假设。**当前沿模型（如 Claude Opus 5 / 5.5 / Fable 5 系列）原生具备交错思考（interleaved thinking）、长程自检与动态委托能力后，昨日的最佳实践直接退化为今日的烧钱反模式：

| 旧脚手架反模式 | 实证消融代价（44 工单支撑台评测 / 生产案例） | 第一性替代方案 |
| :--- | :--- | :--- |
| **逐工具调用审核员（Per-tool-call reviewers）** | 单任务成本 **`+89%`**，准确率 **零提升** | 取消中间步监工；仅在任务终态对照明确完成判据跑一次端到端验收，将具体失败回传模型并限制重试上限 |
| **强制子代理委派（Mandatory sub-agent delegation）** | 强制委派比“提供子代理但由主模型自决”成本 **`+55%`**（子代理查一遍、主模型往往再查一遍） | 禁止按组织架构固定死角色或强制委派；只说明何时值得隔离上下文，由主模型按上下文隔离需求自决 |
| **强制二次核查仪式（Verification rituals）** | 注入“每次退款/升级后再查一次订单”使成本 **`+23%`**，零精度收益 | 移除“请再次检查你的工作”式空泛口令；强模型已默认自检 |
| **语气加强词与脚本化思考（Boosters & `<think>` 工具）** | `"be extra careful"` 使成本 **`+11%`**；向原生推理模型强塞外置推理模板甚至触发拒答 | 删除 `IMPORTANT` / `MUST` / `CRITICAL` 堆砌；输出过浅时直接调高 API 原生 `effort` 档位 |
| **死板过小预算与隐藏时钟（Undersized budgets & hidden clock）** | 12 工单给 6,000 token 倒计时使后 5 单完成率从 **`100%` 暴跌至 `41%`**（40,000 token 为 `100%`）；隐藏已耗时使模型无法规划并行收尾 | 向模型透明展示真实的剩余时间与合理 Token 边界，保留硬上限仅作兜底安全阀 |
| **预设死流程与单用途窄工具（Fixed workflows & narrow tools）** | Claude Code 删去 **`>80%`** 系统提示词规则零掉分；费马大定理（FLT）形式化将专用 `Prove2Me` 平台与窄消息工具换为通用 `git + SQL`，千代理自建表协同，更快完工且输出 Token 降至 **`1/3`** | 给目标、原因与验收标准，少规定死步骤；合并重叠单用途窄工具为接口极简的通用工具，**仅在强制安全/状态机边界处保留窄工具** |

**主动摩擦上报机制**：在执行/无人值守运行中，为 Agent 提供报告环境、工具或架构阻碍的显式通道；配合静态 `prompt-audit` / `harness-audit` 清理上述 8 类反模式，实测平均单票降本 **`~23%`** 且准确率微升 `+0.8` 点。

---

## 三、MiniMax《MiniMax Code: Harness Engineering for Agent Efficiency》全系统效率工程

核心洞见：将同一 **MiniMax M4** 检查点放入 **8 款主流 Coding Harness**（Claude Code、oh-my-pi、MiniMax Code、OpenCode、DeepSeek Harness、Codex、pi、Hermes）盲测 **230 个真实任务**（软件工程、终端、浏览器/桌面、深度检索），前六名得分高度收敛在 `56.87%~58.18%`（Claude Code `58.18%`，MiniMax Code `57.59%`，统计无显著差异），但单任务原始 Token 消耗相差 **2.3~2.8 倍**。MiniMax Code 以 **`20.68M` vs `48.23M`（减少 `57.1%` 原始候选 Token、降低 `55.1%` 加权成本）** 站上帕累托前沿。

### 3.1 三层全系统效率公式（非劣质量门禁下的稀缺资源最优化）

$$\text{Efficiency} = \frac{\text{Accepted Work}}{\text{Scarce Resource}} \quad (\text{subject to Non-Inferior Quality Gate})$$

1. **Token Efficiency（省算力）**：消灭多轮重读历史的 $O(N^2)$ 隐形上下文税；
2. **Attention Efficiency（省人类单线程注意力）**：单主线程交互，人类只在关键决策介入，避免省了机器钱却把账单转嫁为“人肉盯多窗口的注意力税”；
3. **Leverage Efficiency（复利复用）**：将跑通的高频工作流封装为低持有成本的 Skill / Plugin / Mini App，跨任务摊薄固定成本。

### 3.2 五大可复用底层工程原语

1. **Window Freeze（按压缩窗口冻结前缀）**：
   - 前缀缓存只匹配到**第一个差异字节**。在 61 个已安装 Skill（`6.8k` 系统提示词、`150k` 历史）回放中，中途增删改 1 个 Skill 若直接改写系统头，会从第 `863~4,531` token 起击穿整段历史缓存，白增 **`~120k`** 加权 Token；
   - **解法**：可变字段绝不排在不可变前缀之前；工具与 Skill 目录在单个压缩窗口内**字节级冻结**，中途变更仅作为 `140~296` token 的尾部通知追加。Skill 目录按 `min(2% 窗口, 5,000)` token 预算 + 30 天衰减使用率排序，2,000 个 Skill 在 1M 窗口仅占 `12.6k` token。
2. **Tool Search（按需工具披露）**：
   - 162 个 MCP 工具全量挂载时，未开始干活每轮请求先占 **`~46k` token**；超过阈值（如 64 个工具）即转为仅暴露轻量索引、经 `tool_search` 按需装载 Schema。
3. **PTC（Programmatic Tool Calling，程序化多步合并）**：
   - 用嵌入式轻量沙盒（如 QuickJS WASM）让模型一次写短脚本批量并行执行 `read`/`grep`/`glob` 并在本地过滤大输出，替代“一轮调一次工具”的串行往返：Zulip 编码任务中位请求数从 **`134 → 64`**（Token `11.34M → 7.18M`，隐藏测试 6/6 全过），办公文档任务请求数从 **`96 → 44`**（Token `10.75M → 4.93M`）。
4. **分页无损压缩（后台软水位热前缀摘要 + 原文按需回捞）**：
   - 在 BEAM 1M 长对话评测（Table 6）中揭示了**“无损无感压缩”的核心秘密**：
     - 传统 `0.95 L_max` 纯摘要无回捞：得分仅 **`0.47`**；
     - 降至 **`0.6 L_max` 软水位后台异步压缩 + 开启原文按需回捞（On-demand Retrieval）**：主请求成本直降 **`26%~28%`**（含后台压缩总成本仍降 `23%`），得分保持 **`0.65`** 零损耗；而一旦关掉按需回捞，同轨迹得分立刻从 `0.65` 跌回 **`0.47`**！
   - **纯比例双水位无感切段公式（Figure 12，零硬编码常数）**：
     - 可用消息上限 $L_{\max} = W - \min(O_{\max},\; W / 4)$；设**异步软水位 $L_{\text{soft}} = 0.6\,L_{\max}$** 与**同步硬兜底线 $L_{\text{hard}} = 0.95\,L_{\max}$**，摘要头预算按比例缩放 $B_{\text{header}} = \min(0.2\,L_{\text{soft}},\; 25\text{k})$（保留约 $0.16\,L_{\max}$ 近期原文尾段）；
     - **段内绝对冻结，段间后台无感切换**：在 $[0,\; L_{\text{soft}})$ 段内严守 `Window Freeze`（段首拍一次全量快照，段内每轮只追加尾部 `delta`，100% 命中前缀缓存）；某轮结束后一旦越过 $L_{\text{soft}}$，利用与 $L_{\text{hard}}$ 之间 $0.35\,L_{\max}$ 的缓冲余量在**回合间隙后台异步生成摘要头**，在下一新回合开始前原子切换新段并刷新段首快照（前台用户等待 **0ms**）；摘要仅作携带回合锚点的虚拟内存目录，原始对话日志留盘供统一读工具按需回捞。
5. **不对称双模型配对与并发旁问（`/btw`）**：
   - 主控协调层（`~10%` Token）绑定最强旗舰模型，隔离上下文的有界执行层（`~90%` Token）路由至高性价比快模型（参见 [dsh-native-agent-team-workflow.md](dsh-native-agent-team-workflow.md)）；`/btw` 允许基于最近提交边界发起并发旁问而不打断或污染主会话前缀。

---

## 四、向 Aperture 与自研 Agent 运行时沉淀的四条铁律

上述两份实证研究已转化为本仓规范（见 [`rules/constitution.md`](../../rules/constitution.md) 与 [`skills/arch-review/SKILL.md`](../../skills/arch-review/SKILL.md)）：

1. **破除 RLHF 顺从惯性的物理绊索与激励反转**：Agent 默认倾向“顺着腐化代码找缝硬塞交差”。必须设 4 条可数绊索（跨 $\ge 3$ 模块散弹修改或改千行巨型总控、叠兼容代理壳、纯派生值落盘双写、换内部拆分即炸大批旧测试），明文规定**命中即停码提重塑方案 = 满分交付**，并在非阻断场景开放 1 行 `Arch-Smell` 摩擦信号避免腐化滚雪球。
2. **纸面架构审查 2 轮硬刹车（`READY_TO_BUILD`）**：架构无唯一全局最优，只有帕累托前沿。纸面互审超过 2 轮必陷无摩擦震荡；复核仅拦 4 类物理硬伤，其余交还编译器与真实运行。
3. **零样本集负担的「模型换代灰度试删法（Canary Deletion）」**：个人与敏捷团队无需为消融专门伪造静态评测集——模型升级时先静态砍掉 5 类高税旧拐杖，再挑可疑旧规则直接试删并在随后 3~5 天真实新任务中裸跑验证，不复发旧病即永久移除。
4. **自研 Agent 运行时三层微内核标尺**：Agent 内核只保留零业务概念的 **协议总线（Protocol Bus）+ 分页虚拟上下文（Context VM：段内前缀冻结、`0.6 L_max` 后台异步软压缩切段 + `0.95 L_max` 硬兜底、原文按需回捞与 Spill 暂存柜）+ 工具与沙盒内核（Tool Kernel & OS Seatbelt）**；业务能力一律外置为同进程窄腰协议插件，按原语合并为 `~10–14` 个宽工具并按压缩窗口冻结暴露。
