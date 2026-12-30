# Aperture

> **Focus infinite intelligence into finite purpose.**

本仓库是 Aperture 的唯一规范源（安装与宿主启用见 [README.md](README.md)）。

## 路由

- **常驻宪法与宿主适配**：[rules/constitution.md](rules/constitution.md) · [rules/hosts/antigravity.md](rules/hosts/antigravity.md)
- **底层公理与评测卫生**：[docs/core/agentic-work-model.md](docs/core/agentic-work-model.md) · [Harness 效率与减法实证](docs/research/agent-harness-efficiency-and-unhobbling.md) · [单测卫生与黑盒 Eval](docs/research/outcome-evals-and-test-hygiene.md)
- **三个正交原子 Skill**：
  - [设计原则与项目治理](skills/design-principles/SKILL.md) — 极简立仓、取舍原则三级蒸馏、定期剪枝与三份按需模板
  - [项目目标与评测](skills/project-goals/SKILL.md) — 可衡量成功标准、防退化护栏、三级裁判归属与 `EVALS` 模板
  - [实证研究与架构审判](skills/empirical-research/SKILL.md) — 事前实证研究、冷启动异源互搏、排错与反加码纯瘦身 `gc`

## 仓库约束与验证

- 仅守真实结构不变量：根 [`VERSION`](VERSION) 合法、`rules/constitution.md` 与 `rules/hosts/*.md` 非空；每个 `skills/<name>/SKILL.md` 含合法 `name` 与 `description` 且已路由至本文件；`skills/` 内禁软链、禁越界相对引用；所有相对链接有效；模板仅位于 `skills/*/assets/`、使用 `*.template.md` 且禁名 `AGENTS.md` / `CLAUDE.md`。

```bash
python3 scripts/verify.py
python3 -m unittest discover -s tests -v
python3 scripts/sync_plugin.py --all-hosts --check
```
