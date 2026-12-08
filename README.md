<p align="center">
  <img src="assets/logo.svg" alt="Aperture" width="96" height="96" />
</p>

# Aperture

> **Focus infinite intelligence into finite purpose.**
> **以有限之孔径，聚无限之智能。**

在光学里，没有光圈（Aperture）约束的漫射光哪怕再强，落在底片上也只是一片白茫茫的过曝噪点；唯有穿过一个精确收缩的孔径，漫天散乱的光子才能在底片上凝结成景深极深、纤毫毕现的清晰图像。

AI 时代的工程与知识工作也是如此。当硅基算力与编码智能趋于无限，真正稀缺且“有限”的只有人的注意力与现实世界的确定性边界。**没有边界约束的无限智能只会加速制造熵增与代码屎山；而 Aperture 研究的终极命题，正是如何用有限的规则、边界与审美孔径，去驾驭无限的智能，在 Agent 主力开发的时代同时拿到「效率、质量、稳定」的可能三角。**

围绕这个命题，本仓库持续探索并沉淀三件事：

1. **多 Agent 如何做出不腐败的工程**：为什么有的项目在 Agent 高频迭代下长成难以维护的胶水巨石，有的却能保持高内聚与低认知负担？如何用垂直小包、可离线仿真的纯逻辑内核、反假阳性破壁门禁与周期性逆熵审计（`Auditor`）守住工程质量？
2. **人与 Agent 的白盒/黑盒边界在哪里**：既然现在出了 Bug 也是让 Agent 去改，而且真实系统离不开数据库、编译器和游戏引擎等黑盒，什么才是必须共同看懂的？我们的答案是**「控制面与裁判面（意图、契约、里程碑调度板 `TASKS.md`、守卫断言、Commit 验证账本）必须 100% 对人透明，计算存储与局部代码实现放心交给底层引擎与多 Agent 闭环」**——确保人永远保有对系统的**可诊断性与可重导向性（Steerability）**。
3. **从立项 0 到 1，人的位置退到了哪里**：当编码与回归交由硅基算力闭环，人类工程师的核心价值收敛为四个支点：**定界（Boundary）、造台（Harness）、证伪（Falsification）、审美（Taste）**。

删掉所有派生索引、缓存和外挂编排框架，系统的方向盘（Markdown 契约）和仪表盘（Git 状态与门禁）依然完整，人随时能看清跑偏在哪一层，随时换一批干净的 Agent 接手重导方向。

## 目录与入口

仓库结构、各部分说明与维护约束见 [AGENTS.md](AGENTS.md)。

- `docs/core/`：底层公理
- `skills/`：可执行技能包，如 [multi-agent-collab](skills/multi-agent-collab/SKILL.md)、[engineering-discipline](skills/engineering-discipline/SKILL.md)、[project-governance](skills/project-governance/SKILL.md)、[feedback-loop](skills/feedback-loop/SKILL.md)
- `evals/`：Skill 情景回放，修改 Skill 前后对比行为
- `docs/research/`：调研归档，[研究索引](docs/research/README.md)

## 快速复刻本工作流

1. **挂载 Skills**：将 `skills/` 下各独立自封闭目录直接链接或注册到你使用的 Agent 宿主（支持 Skill / Plugin 的单窗口编排宿主或 CLI 均可；Antigravity 用户可直接参考 [Antigravity 落地指南](docs/research/antigravity-setup.md) 配置全局插件与动态模型路由）。
2. **极简项目治理**：按 [project-governance](skills/project-governance/SKILL.md) 起步，新仓库只建根 `AGENTS.md` 与 `README.md`，出现真实痛点再按梯度引入 `LESSONS.md`、`TASKS.md`、`FEATURES.md` 与薄架构契约。
3. **选择协作拓扑与跨模型异源协同**：按 [multi-agent-collab](skills/multi-agent-collab/SKILL.md) 共用同一套角色隔离与实证内核——单宿主原生编排直接由主会话兼任 Brain + Router（算力分层交给宿主原生双模型，需要隔离或并行再派子代理），跨窗口无人值守场景启用 [Git 总线](skills/multi-agent-collab/references/git-bus.md)；在 0→1 方案互搏、疑难排错破盲、对抗测试设计、第一性全局体检、合并/发版前审计及显式隔离 Worktree 攻坚时，按 [跨模型异源协作与交叉审计参考实现](skills/multi-agent-collab/references/cross-model-audit.md) 接入与主力异源的旗舰模型做双向互证。

[Apache License 2.0](LICENSE)
