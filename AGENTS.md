# Aperture

> **Focus infinite intelligence into finite purpose.**

本仓库是 Aperture 的唯一规范源（安装与宿主启用见 [README.md](README.md)）。

## 路由

- **常驻宪法与宿主适配**：[rules/constitution.md](rules/constitution.md) · [rules/hosts/antigravity.md](rules/hosts/antigravity.md)
- **底层公理与评测卫生**：[docs/core/agentic-work-model.md](docs/core/agentic-work-model.md) · [Harness 效率与减法实证](docs/research/agent-harness-efficiency-and-unhobbling.md) · [单测卫生与黑盒 Eval](docs/research/outcome-evals-and-test-hygiene.md)
- **四个正交 Skill**：
  - [项目治理](skills/project-governance/SKILL.md) — 极简项目入口、核心原语契约与三份可选模板
  - [架构审视与减法](skills/arch-review/SKILL.md) — 冷启动异源互搏、排错、实证审判与反加码纯瘦身 `gc`
  - [知识库协同](skills/knowledge-base/SKILL.md) — 共同 Markdown 知识对象的核对、演化与索引回退
  - [网页图文研究包](skills/web-research-with-assets/SKILL.md) — 网页/推文离线证据与关键配图候选包采集

## 仓库约束与验证

- 仅守真实结构不变量：根 [`VERSION`](VERSION) 合法、`rules/constitution.md` 与 `rules/hosts/*.md` 非空；每个 `skills/<name>/SKILL.md` 含合法 `name` 与 `description` 且已路由至本文件；`skills/` 内禁软链、禁越界相对引用；所有相对链接有效；模板仅位于 `skills/*/assets/`、使用 `*.template.md` 且禁名 `AGENTS.md` / `CLAUDE.md`。

```bash
python3 scripts/verify.py
python3 -m unittest discover -s tests -v
python3 scripts/sync_plugin.py --all-hosts --check
```
