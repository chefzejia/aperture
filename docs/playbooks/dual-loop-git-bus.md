# 跨窗口无人值守双环与 Git 总线手册（Dual-Loop & Git Bus Playbook）

当 Brain（面向人类的思考环）与无人值守的后台常驻 Router（执行环）分属不同窗口或宿主时，采用本手册的双环 Git 队列协议；单宿主原生编排（主会话直接派生隔离 `Worker` / `Tester` / `Auditor`）无需搭建常驻 Router、`post-commit` 钩子或常驻 `docs/TASKS.md` 队列。

---

## 一、角色边界与 `docs/TASKS.md` 队列四约束

| 角色 | 职责与生命周期 | 严禁越界 |
| :--- | :--- | :--- |
| **Brain** | 思考环，唯一面对人类；冻结上游契约；向 `docs/TASKS.md` 末尾追加或标 `superseded` 并 `git commit --only`；处理 `blocked` 与最终审美裁定 | 不写业务代码；不覆盖或删除仍为 `pending` 的里程碑；不把 `blocked` 静默改为 `verified`；不留未提交契约草稿 |
| **Router** | 执行环唯一常驻会话（由宿主排队避免并发消费同一队列）；取单、派 `Worker` 与全新 `Tester`、管 `.tmp/worktrees/`、打回记 `docs/LESSONS.md`、整合候选树与结案、按需派生并核实 `Auditor` | **不停下向人类提问、不等待回复、不短超时早退**；不把显性问题转 Brain；取单不改状态/不提交；**不亲自改切片代码（哪怕两行）** |

1. **状态值**：`pending | verified | blocked | superseded`，只存在于里程碑，切片无独立状态。`pending` 同时表示排队与执行中，无“进行中”状态。
2. **前置（`Depends-On`）**：前置全部 `verified` 才可派发；前置为 `superseded (by #M)` 时沿链追踪至最终替代里程碑；前置为 `blocked` 时下游保持 `pending` 不派发，等 Brain 处理。
3. **只追加或标废 + `--only` 提交**：Brain 改未完成（`pending` / `blocked`）里程碑一律改为 `superseded (by #M)` 再追加新单（无替代写 `superseded (cancelled)` 并处理下游）。派单、标废或其他契约修改一律用 `git commit --only <目标文件>`，不夹带 `Worker` 未提交代码。
4. **滑动窗口与仓外分诊**：只保留未结案区块（`pending`、`blocked`）及最近 1~2 个已结案锚点（更早交由 `git log`）；仍被未结案 `Depends-On` 直接或经 `superseded` 链引用的区块不得移出。海量外部 Issue/PR 在仓外去重聚类，仅立项执行者入板。

---

## 二、Router 无人值守执行循环（9 步）与台账联动

1. **取单与崩溃幂等恢复**：每次取单前重读 `docs/ROLES.md` 与 `docs/TASKS.md`。按序取第一个前置已满足的 `pending` 里程碑，先查 `main` 历史（`git log --grep="Milestone: #<N>"`）——若业务提交已在崩溃前线性入 `main` 但未核销，跳过重做直接补齐 `verified` 提交；取单时不改状态、不提交。
2. **派切片（派前防废检）**：每次派切片前重读 `docs/TASKS.md`；若已标 `superseded` 立即停止派发、关闭该里程碑已派成员、清理 Worktree 与未合入草稿分支并转下一单（**不擅自回滚已提交代码**）。在 `.tmp/worktrees/m<N>-s<K>` 与本地短命分支开发返工（不用全局临时目录或仓库外父目录，不推远端）；仅 Scope 正交且上游契约冻结才并行（2~3 个），有跨目录接口依赖按序派，跨里程碑流水线重叠默认关闭。
3. **切片实现**：`Worker` 跑通全仓门禁、手动破壁验证、写 Commit Body（含 `Milestone: #<N>`）并自检 UI 图。
4. **整合候选树与里程碑验收**：多切片交卷后先在临时集成候选分支合出整合树（`A ∪ B ...`）跑通全仓门禁；改变外部可观测表面时派**全新 `Tester`** 一轮验收（同里程碑返工复验沿用，换里程碑派新会话并关旧会话）；验收栏写“无”则跳过 `Tester`。
5. **打回分诊与机制晋升**：漏项、体验瑕疵或未触禁区的同切面漏列支撑文件，Router 当场授权补改并按文件位置归因切片返工；对比自检与 `Tester` 报告按失效**机制**记 `docs/LESSONS.md`（合并症状累加 `Seen N×`，`git commit --only docs/LESSONS.md`）。同机制同里程碑二次或已晋升机制复发转**机制级修复**（显式模型 + 覆盖维度的矩阵测试，已晋升机制直接扩充原守卫测试不另建 `Seen 1×`）；累计 `Seen 3×` 或严重回归，能测的令 `Worker` 固化为 `tests/` 守卫测试，需改契约的标 `blocked` 交 Brain/人，晋升后移出正文留文末记录。
6. **升级（`blocked`）**：仅当需改冻结契约或契约冲突、触碰禁区/不在范围内目录、业务价值二义性、破坏性操作或连续 3 轮返工未过时，写回证据并改 `blocked`（`git commit --only docs/TASKS.md`），关成员清 Worktree 与分支。
7. **线性收口与结案**：验收（及按需审计）通过后，**重读 `docs/TASKS.md` 确认未被标 `superseded`**；有效则按最小可独立回滚语义单元（单切片或强耦合多切片 = 1 条；可独立编译回滚正交切片 = 每片 1 条）**Squash 线性合入 `main`**（严禁 `wip:` 与菱形 `merge commit`），核对 `git diff <candidate-tree> HEAD` 为空，Commit Body 写 `Milestone: #<N>` 与验证证据；关成员删 Worktree 与本地分支；再改 `verified` 填 `Verified-Commit` 并 `git commit --only docs/TASKS.md`（有 `docs/FEATURES.md` 时同次提交）。
8. **同一回合排空**：每次提交后、结束回合前重读 `docs/TASKS.md`，仍有前置已满足 `pending` 就在本回合继续，否则进入第 9 步。
9. **睡前审计（`Auditor`）**：队列排空后，自 `docs/LESSONS.md` 首行 `reviewed-through` 起已结案 $\ge 2$ 个里程碑，或其间跳过了 `Tester`，派生全新只读异源 `Auditor` 审查区间；Router 逐条核实实证问题后派新 `Worker` 清理并按需复验，全部干净后推进 `reviewed-through` 至最新 `HEAD`（`git commit --only docs/LESSONS.md`），再重读一次 `docs/TASKS.md` 确认无新可执行单后休眠。

> **建有 `docs/FEATURES.md` 时**：改动共享内核、存储格式、权限或公共协议须保守扩大 `Features` 列表；`Tester` 逐行给结论；结案前重读台账只改所列行（跳过 `Tester` 降为 `待复验`，受控夹具标「受控」，跑通台账守卫后 `git commit --only docs/TASKS.md docs/FEATURES.md`）；发版里程碑前必须独立重验清零 `待复验`。

---

## 三、Git `post-commit` 边沿唤醒钩子模板

将 `<wake-project-router-command>` 替换为执行环宿主的唤醒命令，`<project>` 替换为项目名：

```bash
#!/usr/bin/env bash
# 仅在主工作树触发（linked worktree 共享 hooks 目录，避免在 Worktree 内合并 main 时误唤醒）：
GIT_DIR="$(git rev-parse --git-dir 2>/dev/null)" || exit 0
COMMON_DIR="$(git rev-parse --git-common-dir 2>/dev/null)" || exit 0
if [ "$(cd "$GIT_DIR" && pwd -P)" != "$(cd "$COMMON_DIR" && pwd -P)" ]; then
  exit 0
fi

# 满足其一即唤醒本项目的常驻 Router：
# 1. 本次提交在 docs/TASKS.md 的 diff 中新增了 Status: pending 行；
# 2. 有里程碑新变为 pending（整块挪动或改写时，diff 可能把 pending 行当成上下文）。
# Router 的结案提交只把 pending 改成别的状态，两条都不满足，不会自激。
pending_ids() {
  git show "$1:docs/TASKS.md" 2>/dev/null \
    | awk '/^## \[Milestone #/{id=$0; sub(/^## \[Milestone #/, "", id); sub(/\].*/, "", id)} /^(- \*\*Status\*\*|Status): pending([[:space:]]|$)/{if (id != "") print id}' \
    | LC_ALL=C sort -u
}
NEW_PENDING="$(LC_ALL=C comm -13 <(pending_ids HEAD~1) <(pending_ids HEAD))"

if git diff-tree --no-commit-id -p HEAD --root -- docs/TASKS.md 2>/dev/null | grep -qE "^\+(- \*\*Status\*\*|Status): pending([[:space:]]|$)" || [ -n "$NEW_PENDING" ]; then
  <wake-project-router-command> "[AUTO-WAKEUP] 你是 <project> 的无人值守 Router，对面没有人在看，不要停下提问或等待回复。先重读 docs/ROLES.md，以文件里的协议为准，不沿用会话里记住的旧规则；再按它执行 docs/TASKS.md 中前置已满足的 pending 里程碑，排空后才休眠。" 2>>"$COMMON_DIR/router-wakeup.err" || echo "[post-commit] wake-router failed, see $COMMON_DIR/router-wakeup.err" >&2
fi
```
