## 宿主适配段：Antigravity（AGY）

- **通道分工**：日常单切片直接走 AGY 原生 Orchestrator 双模型（主工作树单写者，不套壳拉团队）；信息隔离（只读 `research`、原生浏览器独立 `Tester` `browser`）或正交并行写用 `invoke_subagent`（并行写与终端 `Tester` 必传 `Workspace: "share"` 或 `"branch"` 分配独立工作副本）；`/swarm` 与 `/teamwork` 仅在用户显式触发时启用。
- **反假死看门狗**：派生子代理或后台长任务配合 `NotificationTimeoutSeconds` 或 `schedule(..., TimerCondition=...)` 挂条件取消看门狗，唤醒后查运行状态与实时心跳（健康推进则续期，僵死才终止）。
