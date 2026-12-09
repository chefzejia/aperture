# 拓扑 B：跨窗口无人值守双环协议

本文件承载 [../SKILL.md](../SKILL.md) 中**拓扑 B（思考环 Brain 与执行环常驻 Router 物理分离、以 Git 队列驱动无人值守排空）**的完整执行契约。角色通用原则、异源协作、主干线性收口与自主 PR 护栏以 [../SKILL.md](../SKILL.md) 与 `engineering-discipline` 为准；Git 钩子模板见 [git-bus.md](git-bus.md)，实例化模板见 [../assets/roles.template.md](../assets/roles.template.md) 与 [../assets/tasks.template.md](../assets/tasks.template.md)。

---

## 一、拓扑 B 角色附加红线

| 角色 | 拓扑 B 关键职责 | 严禁越界 |
| :--- | :--- | :--- |
| **Brain** | 冻结上游契约；向 `docs/TASKS.md` 末尾追加或标 `superseded` 并只提交目标文件（`git commit --only`）；处理 `blocked` 与最终审美裁定 | 不写业务代码；不覆盖或删除仍为 `pending` 的里程碑；不把 `blocked` 静默改为 `verified`；不在工作区留未提交的契约/台账草稿 |
| **Router** | 执行环唯一常驻会话（由宿主排队避免并发消费同一队列）；取单、派切片 Worker 与里程碑 Tester、管理 `.tmp/worktrees/`；打回时现场分诊记 `docs/LESSONS.md`；结案、排空队列、派生并核实 Auditor | **不停下向人类提问、不等待回复、不短超时早退**；不把显性问题转给 Brain；取单不改状态/不提交；**不自己改切片代码（哪怕两行）**，只派生不代做 |

---

## 二、`docs/TASKS.md` 队列四条约束

1. **状态值**：`pending | verified | blocked | superseded`，只存在于里程碑上，切片无独立状态。`pending` 同时表示排队中与执行中，**没有“进行中”状态**。
2. **前置（`Depends-On`）**：先后只写在 `Depends-On`（无前置写“—”）。前置全部 `verified` 才可派发；前置为 `superseded (by #M)` 时沿链追踪至最终替代里程碑；前置为 `blocked` 时，下游保持 `pending` 不派发，等 Brain 处理。
3. **Brain 只追加或标废，且 `--only` 原子提交**：新单追加末尾；改未完成（`pending` / `blocked`）里程碑一律改为 `superseded (by #M)` 再追加新单（无替代写 `superseded (cancelled)` 并同步处理下游依赖）。派单、标废或其他契约修改一律用 `git commit --only <目标文件>` 独立提交，绝不带入后台 Worker 未提交代码。
4. **滑动窗口与两级分诊**：只保留未结案区块（`pending`、`blocked`）及最近 1~2 个已结案区块作锚点（更早移出交由 `git log`）；仍被未结案里程碑的 `Depends-On` 直接或经 `superseded` 链引用的区块不得移出。海量外部 Issue/PR 在仓外去重聚类，仅近期立项者入板。

---

## 三、Router 无人值守执行循环（9 步）

1. **取单与崩溃幂等恢复**：每次取单前重读 `docs/ROLES.md` 与 `docs/TASKS.md`（协议改动于下一里程碑生效）。按序取第一个前置已满足的 `pending` 里程碑，先查 `main` 历史（`git log --grep="Milestone: #<N>"`）——若业务提交已在崩溃前线性合入 `main` 但未核销，跳过重做并直接补齐 `verified` 结案提交；否则开始派发。**取单不改状态、不提交**。
2. **派切片（派前防废检）**：每次派切片前重读 `docs/TASKS.md`；若已标为 `superseded`，立即停止派发，关闭该里程碑已派生的 Worker 与 Tester，清理对应 Worktree 与未合入草稿分支，转去下一个 `pending`（**不擅自回滚已提交业务代码**，新里程碑在当前 HEAD 上继续，需回滚由新里程碑明写）。完整里程碑/切片在 `.tmp/worktrees/m<N>-s<K>` 与本地短命分支中开发与返工（不占 `main` 主工作树、不用全局共享临时目录或仓库外父目录以免 `git add -A` 误收嵌套仓库、不推远端）；Scope 正交且上游共享契约已冻结才可并行（2~3 个），有跨目录上下游接口依赖按序派。**跨里程碑流水线重叠默认关闭**。
3. **切片实现**：Worker 在隔离 Worktree 内实现并跑通全仓门禁、手动破坏验证、写清 Commit Body 并自检 UI。
4. **整合候选树与验收**：多切片交卷后，先在临时集成候选分支合出包含全部切片的唯一整合树（`A ∪ B ...`）并跑通一次全仓门禁；改变外部可观测表面时派一个全新 Tester 对该整合候选树一轮验收（同一里程碑返工复验沿用该 Tester，不同里程碑必须派新会话并关闭旧会话）；验收栏写“无”则跳过 Tester，靠整合候选树门禁与 Auditor 兜底。
5. **打回时现场处理与机制记账**：
   - **显性问题不出执行环**：漏项、体验瑕疵、测试逃逸或切片漏列但不在“不在范围内”或禁区内的同切面支撑文件，Router 当场授权补改、指明根因、按文件位置归因切片，派对应 Worker 返工并由同一 Tester 复验（不转 Brain）。
   - **按机制记 `docs/LESSONS.md`**：对比 Worker 自检与 Tester 发现，按失效**机制**（非表面症状）新增或累加 `Seen N×` 并单独提交（`git commit --only docs/LESSONS.md`）。同一机制在同里程碑第二次出现或已晋升机制复发，**停止表层补丁，改派机制级修复**：先写显式确定模型，再补覆盖输入维度的矩阵测试（已晋升机制则直接扩充原守卫测试，不另建 `Seen 1×` 条目），交同一 Tester 全量复验。
   - **晋升与移出**：累计 `Seen 3×` 或属严重回归——能写成测试的直接令 Worker 在返工时固化为 `tests/` 守卫测试（无需人批）；需改契约文档或 Skill 的标 `blocked` 交 Brain/人裁定。晋升后移入 `docs/LESSONS.md` 文末已晋升列表，保留机制名与目标链接。
6. **升级（`blocked`）**：仅当需改上游冻结契约或契约自相矛盾、需触碰禁区/不在范围内文件、需求存在业务价值二义性、涉及破坏性操作或同一里程碑连续 3 轮返工未过时，把证据写回该里程碑区块、状态改 `blocked` 并 `git commit --only docs/TASKS.md`，随后关闭该里程碑的 Worker 与 Tester 并清理其 Worktree 与分支。
7. **线性收口与结案**：验收（及按需审计）通过后，**先重读 `docs/TASKS.md` 确认未被标为 `superseded`**（若已标废严禁合入 `main`，立即关成员清 Worktree 与草稿分支转下一单）；有效则按「最小可独立回滚语义单元」（单切片或强耦合多切片 = 1 条；可独立编译测试回滚的正交切片 = 每切片 1 条）**Squash 线性合入 `main`**（严禁 `wip:` 与菱形 `merge commit`），核对 `git diff <candidate-tree> HEAD` 为空，Commit Body 写明 `Milestone: #<N>` 与完整验证证据；确认合入 `main` 后立即关闭 Worker/Tester、删除 Worktree 与本地分支；再改区块状态为 `verified` 填 `Verified-Commit`（线性落入 `main` 的业务提交 SHA）并 `git commit --only docs/TASKS.md`（有台账时一并提交 `docs/FEATURES.md`）。
8. **同一回合排空**：每次提交后、结束回合前重读 `docs/TASKS.md`，只要仍有前置已满足的 `pending` 里程碑，就在当前回合继续执行，不等新的唤醒；仅剩前置未满足的 `pending` 时进入第 9 步。
9. **睡前审计（Auditor）**：队列排空后，自 `docs/LESSONS.md` 首行 `reviewed-through` 起已结案 $\ge 2$ 个里程碑（可调），或其间有里程碑跳过了 Tester（尚无 `LESSONS.md` 则自首个里程碑提交起算并在审后建档），派生全新只读异源旗舰 Auditor 按四类实证审查该区间。Router 逐条读源码/复现核实后，仅对实证问题派新 Worker 清理并按需复验；全部干净后更新 `reviewed-through` 至最新 `HEAD` 并单独提交 `docs/LESSONS.md`，提交后再重读一次 `docs/TASKS.md` 确认无新进可执行 `pending` 才休眠。

---

## 四、功能台账联动（项目建有 `docs/FEATURES.md` 时）

1. **列条目与保守扩大**：里程碑 `Features` 栏列出推进或动到的条目（无则写“—”）；**改动共享内核、持久化格式、权限或公共协议时，必须保守涵盖受影响子系统的全部已验收条目**。条目增删归 Brain 且改完立即独立提交。
2. **逐行结论**：Tester 报告按所列条目逐行写结论与未覆盖部分。
3. **结案同步**：结案前重读 `docs/FEATURES.md`，只改 `Features` 所列行：独立验收通过改为 `已验收`（同步覆盖列、`#<N> @<Verified-Commit>（日期）`，使用受控夹具时标「受控」）并补全回归测试链接；动到但未独立验收（含验收栏写“无”跳过 Tester）一律降为 `待复验`；发布里程碑同步更新当前版本与对应行状态为 `已发布`。跑通台账守卫后执行 `git commit --only docs/TASKS.md docs/FEATURES.md`。
4. **发布前清债**：写明发布版本的里程碑，必须先把发布范围内的 `待复验` 条目按真实用户路径重新独立验收，再发布（自动化测试绿灯不可替代）。
