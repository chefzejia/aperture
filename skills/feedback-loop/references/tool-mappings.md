# 可选工具与基础设施参考映射（非强制）

Aperture 规范本身保持工具与云厂商无关。下表给出不同团队规模下的常见参考组合及隐私失效边界，按项目实际约束择优替换。

## 一、独立开发者 / 小团队轻量栈（优先低维护、零重型平台）

| 闭环环节 | 轻量参考方案 | 说明与隐私边界 |
| --- | --- | --- |
| 公开反馈入口 | 独立空 GitHub 仓库（`<product>-feedback`，仅开 Issues / Discussions） | 闭源软件照样获得公开讨论、去重检索与状态通知；切勿混放源码 |
| 应用内现场反馈 | 报错卡片 + `/feedback` 弹出明文 JSON 预览 → 极简 Edge Worker（如 Cloudflare Worker）转发私有 Issue | 客户端零内置私钥/Token；Worker 做速率限制、Schema 校验与大小上限，不做正文持久化 |
| 崩溃与性能 | 平台原生框架（如 Apple `MetricKit` / TestFlight 崩溃报告）或轻量 `opt-in` 错误码计数 | 严禁附带用户文档内容、本地绝对路径与凭据 |
| 自动分诊与 GC 巡检 | 定时/事件触发的只读沙盒工作流（如 `gh-aw` Markdown workflow 编译 `.lock.yml`） | Agent 作业默认 `read-only` + 网络白名单；建单/开 PR 经 `safe-outputs` 并设 `max` 上限 |
| 自主修复 PR | 本地/CI 隔离 Worktree + 确定性测试脚本（Blueprint）+ ≤ 2 轮重试 | 仅处理 `[直接修]` 事实 Bug；必须由人 Review 后 Squash 合入 `main` |
| 评测集 | 仓库内轻量 JSON/TOML 夹具 + 确定性断言脚本（`pass@k` / `pass^k`） | 20–50 条真实脱敏失败案例起步；高自治场景将 Holdout 集存放在仓外受控路径 |

## 二、中大型团队参考栈

| 闭环环节 | 常见参考方案 | 适用前提与失效边界 |
| --- | --- | --- |
| 多渠道反馈归集 | Linear（`Customer Requests` + `Triage Intelligence`）或自建工单总线 | 适合多客服/销售渠道与 B2B 客户层级聚合；C 端产品勿唯请求数量是从 |
| 行为分析与回放 | PostHog（应用内反馈 × 日志/事件/回放） | **警告**：本地优先或强隐私产品禁用原始屏幕录制，仅保留无正文状态机事件 |
| 线上异常根因 → PR | Sentry `Seer`（堆栈/Span/Profiling → Actionability Score → PR 或移交 Coding Agent） | 需先设可修复度阈值与人工 Review 门禁，防止低置信度噪音 PR 淹没团队 |
| 大规模背景沙盒 | 预热隔离 VM / 容器池（类似 Stripe Devbox、Ramp Modal 沙盒、K8s Pod） | 仅在周 PR 量或单仓构建耗时成为明显瓶颈时引入；小团队本地/CI Worktree 更轻 |
| 大规模隐私对话洞察 | Clio 式离线管线（去 PII 摘要 → Facets → 聚类 → 最小阈值过滤 → Privacy Auditor） | 仅适用于云端托管且具备大样本量的服务；本地优先产品坚持本机脱敏预览 |

## 三、平台合规红线提醒

- 移动端分发渠道（如 Apple App Store）及严格签名桌面端**禁止在用户设备上热下载或自修改可执行代码**；代码级自迭代只能发生在开发态代码仓（PR → 人工审核 → 签名构建 → 合规发版通道），运行期仅允许纯数据、配置与本机个体策略微调。
