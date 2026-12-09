<p align="center">
  <img src="assets/logo.svg" alt="Aperture" width="96" height="96" />
</p>

# Aperture

> **Focus infinite intelligence into finite purpose.**
> **以有限之孔径，聚无限之智能。**

在光学里，没有光圈（Aperture）约束的漫射光哪怕再强，落在底片上也只是一片白茫茫的过曝噪点；唯有穿过一个精确收缩的孔径，漫天散乱的光子才能凝结成景深极深、纤毫毕现的清晰图像。

AI 时代的工程与知识工作也是如此。当硅基算力与编码智能趋于无限，真正稀缺且“有限”的只有人的注意力与现实世界的确定性边界。Aperture 研究如何以**极简正交的边界、可证伪的验证台与审美孔径**，让 Agent 写出的系统长期清澈而不膨胀腐败：

- **1 份常驻宪法**（[rules/constitution.md](rules/constitution.md)）：仅二十余行的日常编码与协作底线（原语守恒、根设计错位即熔断、反测试水泥与手动破壁、Git 线性原子主干、角色隔离、Issue 开关），每次对话默认生效。
- **4 个严格正交的按需 Skill**（`skills/`）：
  - [project-governance](skills/project-governance/SKILL.md) — 建仓、重构文档骨架、核心原语表与台账脚手架
  - [arch-review](skills/arch-review/SKILL.md) — 停下来做方案互搏（`debate`）、疑难破盲（`debug`）、对抗测试、第一性体检、实证审计与 `net LOC < 0` 逆熵瘦身
  - [knowledge-base](skills/knowledge-base/SKILL.md) — 共同 Markdown 知识库整理与核对
  - [web-research-with-assets](skills/web-research-with-assets/SKILL.md) — 网页/推文离线图文研究包构建
- **2 份按需参考手册**（`docs/playbooks/`）：[上线反馈与受控 RSI](docs/playbooks/feedback-and-rsi.md)、[跨窗口双环与 Git 总线](docs/playbooks/dual-loop-git-bus.md)。
- **零 LLM-API 评测重壳**：靠 [verify.py](scripts/verify.py) 的确定性守卫（行/字节预算、YAML/JSON 校验、自封闭链接、路由覆盖）与真实项目狗粮实战检验规则本身。

## 目录与入口

仓库结构、约束与验证命令见 [AGENTS.md](AGENTS.md)。

- `rules/`：常驻宪法（`constitution.md`）
- `docs/core/`：底层公理（人机协同模型、AI-Native 第一性原理与 Unix 六公理、Skill 设计规范）
- `skills/`：4 个独立自封闭、互相正交的可执行 Skill（含 [sync_plugin.py](scripts/sync_plugin.py) 一键挂载同步）
- `docs/playbooks/` & `docs/research/`：按需参考手册与调研归档（[研究索引](docs/research/README.md)）

## 快速挂载到宿主

```bash
# 将全部 4 个正交 Skill 软链挂载到 Antigravity 插件目录（支持 --dry-run / --check / --agents-dir）
python3 scripts/sync_plugin.py --agents-dir "$HOME/.agents/skills"
```

Antigravity 完整配置、全局规则挂载与外部异源 CLI 接入见 [Antigravity 落地指南](docs/research/antigravity-setup.md)。

[Apache License 2.0](LICENSE)
