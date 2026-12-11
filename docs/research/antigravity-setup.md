# Antigravity（AGY）落地复刻指南

**事实核查时间**：2026-12-09（对应 Antigravity Customization System：全局配置根 `~/.gemini/config/`、工作区级 `.agents/`、原生 **Orchestrator Settings** 双模型配置、`invoke_subagent` / `browser` subagent 与显式 `/swarm`、`/teamwork`）

本指南面向以 **Antigravity（AGY）** 为主力宿主的开发者，说明如何将本仓的全部通用 Skill、动态模型路由偏好与只读异源审计器无痛接入 AGY，同时保持业务仓库和公开 Skill 100% 宿主与模型无关。

---

## 一、先避开一个常见目录坑：`.agents/` 不是 AGY 的全局目录

在 Antigravity 中：
- **`.agents/`（或 `.agent/`）是工作区 / 项目级发现目录**：AGY 从当前目录一路向上扫描到 `.git` 仓库根即停止，**不会**扫描家目录下的 `~/.agents/skills/`；
- **`~/.gemini/config/` 才是机器级全局配置根目录**，官方推荐把一组相关能力封装为全局 **Plugin**（`~/.gemini/config/plugins/<name>/`），可在 Customizations 页面一键启停且实时生效。

---

## 二、第 1 步：用 `sync_plugin.py` 挂载全局 `aperture` 插件（零硬编码清单、零副本同步）

将 `<path-to-aperture>` 替换为你本机克隆 `aperture` 仓库的绝对路径：

```bash
APERTURE_DIR="<path-to-aperture>"

# 1. 预演变更（零写入）
python3 "$APERTURE_DIR/scripts/sync_plugin.py" --dry-run --agents-dir "$HOME/.agents/skills"

# 2. 自动发现 skills/*/ 挂载全部 Skill 软链、logo，并把根 VERSION 同步至 plugin.json（保留自定义字段与私有目录）
python3 "$APERTURE_DIR/scripts/sync_plugin.py" --agents-dir "$HOME/.agents/skills"

# 3. 零漂移校验（已同步退出 0，有漂移退出 1）
python3 "$APERTURE_DIR/scripts/sync_plugin.py" --check --agents-dir "$HOME/.agents/skills"
```

若无需同步兼容家目录软链 `~/.agents/skills`，省略 `--agents-dir` 参数即可。每次 `git pull` 或发版后重跑一次上述命令（或 `--check`），即可自动接上新增 Skill、清理已退场软链并更新 `plugin.json` 版本号。

---

## 三、第 2 步：启用 AGY 原生编排双模型 + 极简全局规则

AGY 的 **Settings → Models & Usage → Orchestrator Settings** 现已支持分别配置 **Orchestrator Model**（规划、架构决策、结果审查，选旗舰模型）与 **Executor Model**（搜索、编辑、构建、测试，选高速高性价比次旗舰编码模型）。

因此不再需要为了“让执行层用上指定编码模型”而在普通会话里绕路私调 `swarm`；三条通道按本质各司其职：
- **Orchestrator 编排模式（日常与单切片首选）**：直接承担「旗舰大脑 + 次旗舰执行层」的算力分层，零编排摩擦；
- **`invoke_subagent`（信息隔离与轻型并行）**：用于需要独立冷上下文的只读 `research`、真实网页 `browser` 验收（`Tester`），以及 1–2 个独立终端 `Tester` 或 `Workspace: "share"` 正交切片；
- **`/swarm` / `/teamwork`（重型并行团队）**：遵守 AGY 官方约束，**仅在用户显式触发时启用**（适合 ≥3 个正交长时并行切片与共享看板协作）。

在插件内新建 **`~/.gemini/config/plugins/aperture/rules/AGENTS.md`**（纯 Markdown，**不加 YAML frontmatter**；只要 `aperture` 插件开启，该规则会注入 `<user_rules>` 对本机所有 AGY 会话与项目默认生效，且不污染任何业务仓库）：

```markdown
# Aperture 全局宪法与 AGY 协作偏好

> 每次对话默认生效；用户当次显式指定模型或编排方式时以用户为准。建仓治理调 `project-governance`，方案互搏/排错破盲/体检/审计调 `arch-review`。

1. **动手前对齐、原语守恒与单实现禁设假腰（`Rule of Two`）**：超 5 步改动先过三问——核心语义/边界无歧义（有歧义严禁脑补开写，先给 2–3 带取舍选项对齐）、优先组合既有核心原语（3~5 个，上限 7 个）、禁为纯函数可算派生值另存同步副本；跨界细腰守「零实现泄漏 + `N+1` 扩展零改腰」，凡不跨物理/编译包边界且仓内无 `>= 2` 个真实生产实现（禁拿测试 Mock 充数或单宿主包内划假框架边界）一律直写具体深模块，严禁抽 `protocol` 或 `*Adapter/*Provider` 中转浅壳；100–200 行纯算法零依赖直写，外部标准语法/密码学用成熟解析器。
2. **根设计错位即熔断与反浅壳胶水税**：命中四绊索之一（跨 ≥3 模块散弹特例或塞入千行总控、叠 `Adapter/Bridge/Proxy/Host/Provider` 壳或单实现抽象中转或同包 ≥3 层透传、派生值落盘双写、换内部拆分即炸大批旧测试），立即停码提交《根因 + 最小止血 vs 重塑窄腰（含待删旧代码与旧测试）》即视作满分交付（硬塞代码交差视作失败）；合并/瘦身里程碑须在当场兑现目标模块 `net LOC < 0` 并点名旧类名物理消亡（禁留旧外壳转调新核）；局部腐化附一行 `Arch-Smell: <文件与卡点>`。
3. **防御式编码与反测试水泥**：Fail-Closed、禁 `?.`/`??` 掩盖契约、禁 `sleep`/`setTimeout(0)` 等就绪、直改原函数禁 `_old/_backup`、动前查 `git status` 严护未提交与未跟踪现场；测试只钉狭窄契约细腰与不变量（禁为内部拆分浇水泥，重塑架构连旧测试一并删），核心测试必做 `Broken by hand`，交卷跑全仓门禁，GUI 变更截真图肉眼自检。
4. **Git 线性原子主干**：`main` 只收经验收的线性原子提交（禁 `wip:` 与菱形 `merge commit`，Body 记意图/根因与破壁证据）；开发隔离于本地短命分支/Worktree（不推远端，完即删），按最小可独立回滚单元 Squash 入 `main`；禁改写/强推 `main` 历史；公开仓用 noreply 隐私邮箱。
5. **AGY 分层派发与看门狗**：
   - **Orchestrator 双模型（默认首选）**：常规单切片直接走 AGY 原生 Orchestrator（旗舰）+ Executor（次旗舰编码），不套壳拉团队；
   - **`invoke_subagent`（隔离与轻并行）**：`research`（只读探索）与 `browser`（独立 GUI `Tester`）用 `Model: "flash"`；终端 `Tester` 或 1–2 个正交并行写用 `Workspace: "share"`（同工作树写并发上限 `1`），重推理指定 `Model: "pro"`；
   - **`/swarm` / `/teamwork`（仅用户显式触发）**：成员名带前缀且全局唯一，先确认 Squash 入 `main` 再 `swarm(action="kill")` 回收；
   - **反假死看门狗**：派生编码/验收子代理挂 `schedule(DurationSeconds=600~900, TimerCondition="any")`，后台长任务挂 `schedule(DurationSeconds=300~600, TimerCondition="<taskId或any>")`，唤醒先看状态与实时心跳（推进中则续期，僵死才 `kill`）；本地测试配显式硬超时禁嵌套抢构建锁。
6. **人机极简 Issue 开关**：`[直接修]`/`fix` 直接修验交付；`[先讨论]`/`discuss` 严禁写代码，先查代码给 2–3 选项对齐；`[先记着]` 入待办池；口语 Issue 先用 3 行规整。
```

> **为什么需要第 5 条看门狗**：AGY 的后台 `run_command` 默认没有硬超时，且消息机制要求 Agent 结束回合等待自动唤醒。一旦子代理跑的测试脚本发生自死锁或浏览器句柄挂死，就会出现“子代理无限等后台任务、主控无限等子代理”的双层静默假死；用 AGY 原生 `schedule(..., TimerCondition=...)` 挂条件取消闹钟，正常完工零开销，卡死时能自动破冰，仍在健康推进时看心跳续期即可。

**同时确保各业务仓库自身不与全局规则打架**：不要在项目仓的 `AGENTS.md` 或 `docs/ROLES.md` 中写死 `invoke_subagent`、`swarm`、具体模型名或特定宿主派发器；业务仓只需声明“按宿主全局规则执行独立验收与异源审计”，换代或换宿主时只改上面这一处全局文件即可全机生效。

---

## 四、第 3 步：对接异源第二大脑与双向互审（可选）

- **纯 AGY 内部方案**：使用显式 `/swarm` 且账号内异源模型配额充裕时，可为只读顾问/审计成员指定异源旗舰模型；
- **接入外部异源 CLI（如本机 Codex CLI / Claude Code，推荐——走独立额度）**：直接按 [跨模型异源协作与交叉审计参考实现](../../skills/arch-review/references/cross-model-audit.md) 调用本机 Codex CLI / Claude Code，或在 `~/.gemini/config/plugins/aperture/skills/` 下放置仅本机生效的私有封装（`sync_plugin.py` 会自动保留非 Aperture 自建目录）：
  - 支持全周期多模式：`debate`（0→1 方案互搏）、`debug`（疑难排错破盲）、`adversarial-tests`（对抗边界测试矩阵）、`first-principles`（第一性全局架构体检）、`plan`（方案红队）、`diff`（合并前 0 噪音实证审计），以及显式 `--worktree-write` 才开启的 `implement`（隔离 Git Worktree 专项攻坚 + 主控双向反审）；
  - 默认强制只读沙盒 + 一次性无痕会话 + 非交互模式 + 隔离临时输出文件（要求完整 `turn.completed` 才发布，杜绝复用旧报告）；
  - 启用 JSONL 事件流实时心跳 + **分态空闲超时**（思考态按 `--effort` 自适应、本地命令 `120s`、收尾态 `30s`）+ **活锁熔断与 Fail-Fast** + 捕获 `SIGTERM` 的整组 `SIGTERM → SIGKILL` 清理，替代单一机械总超时；
  - 模型解析严格遵循 `Brain 显式参数 > 环境变量 > 外部 CLI 本机默认配置`，不在脚本里写死型号；
  - 日常 GUI / Web 体验验收留在 AGY 原生 `browser` subagent，不下放给无头 CLI。

---

## 五、第 4 步：单项目专属 Skill 与权限边界

1. **单项目重型业务 Skill 不要挂全局**：在对应业务仓库根目录建 `.agents/skills.json`，只在打开该仓库时自动加载：
   ```json
   {
     "entries": [
       { "path": "skills" }
     ]
   }
   ```
2. **审陌生开源仓库时收紧项目级权限**：若全局开启了激进自动执行模式或关闭终端沙盒，在打开外部陌生仓库审查 PR 前，务必在 AGY 的 **Project-Level Settings** 中单独开启终端沙盒并切回审批模式。
