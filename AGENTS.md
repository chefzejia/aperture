# Aperture

> **Focus infinite intelligence into finite purpose.**
> **以有限之孔径，聚无限之智能。**

本项目研究 Agent 时代如何以极简正交的边界驾驭硅基算力，沉淀为 **1 份常驻宪法 + 4 个正交 Skill + 2 份按需 Playbook**（工具与模型无关）。

## 架构与路由

- **常驻底线（Every Turn）**：
  - [常驻工程与协作宪法](rules/constitution.md) — 动手前原语三问、架构熔断、防御式编码与反测试水泥、Git 线性主干、角色隔离、Issue 三开关
- **底层公理（Why）**：
  - [人机协同模型](docs/core/agentic-work-model.md) — 控制面透明 vs 执行面黑盒、人的四个支点与受控 RSI 三同心圆
  - [AI-Native 第一性原理](docs/core/ai-native-first-principles.md) — 从代码抽象走向规则抽象、Unix 六条构造公理与跨领域反证门禁
  - [Skill 设计规范](docs/core/skill-design.md) — 常驻宪法 vs 按需 Skill vs 参考手册分层、独立自封闭与真实验证
- **四个严格正交 Skill（When Triggered）**：
  - [项目治理](skills/project-governance/SKILL.md) — 新建或梳理仓库骨架、薄契约、核心原语表与模板脚手架
  - [架构审视与逆熵](skills/arch-review/SKILL.md) — 0→1 方案互搏、疑难破盲、对抗测试、第一性体检、实证审计与 `net LOC < 0` 清理
  - [知识库协同](skills/knowledge-base/SKILL.md) — Markdown 共同知识对象的构建、核对与维护
  - [网页图文研究包](skills/web-research-with-assets/SKILL.md) — 网页/推文离线剪藏、关键配图本地化与证据包构建
- **按需参考手册与调研（Reference）**：
  - [上线反馈与受控自迭代](docs/playbooks/feedback-and-rsi.md) · [跨窗口双环与 Git 总线](docs/playbooks/dual-loop-git-bus.md) · [研究归档](docs/research/README.md)

## 核心约束

1. **工具与协议解耦**：`rules/`、`docs/core/` 与 `skills/` 保持宿主与模型无关；特定宿主配置归入 `docs/research/` 或本机插件配置。
2. **极简预算与自封闭**：`rules/constitution.md` 不超过 60 行；每个 `skills/<name>/SKILL.md` 严格自封闭（相对链接不越出目录）、体积不超过 10,000 字节、`version` 与 [`VERSION`](VERSION) 一致；模板使用 `*.template.md` 且不得命名为 `AGENTS.md` / `CLAUDE.md`。
3. **单一事实来源**：每条约束只归属一个文件。外部参考源码放在 `thirdparty/`（已 Git 忽略）。

## 修改与验证

```bash
python3 scripts/verify.py
python3 -m unittest discover -s tests
```
