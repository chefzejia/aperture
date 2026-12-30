<p align="center">
  <img src="assets/logo.svg" alt="Aperture" width="96" height="96" />
</p>

# Aperture

> **Focus infinite intelligence into finite purpose.**
> **以有限之孔径，聚无限之智能。**

当编码算力趋于充裕，真正稀缺的是人的单线程注意力与确定性边界。Aperture 以 **1 份常驻宪法 + 1 篇底层公理 + 3 个正交原子 Skill（`design-principles`、`project-goals`、`empirical-research`）**，管住 Agent 开发中的代码膨胀、回音室自嗨与防御性加码（完整路由见 [AGENTS.md](AGENTS.md)）。

## 一键挂载至全宿主（Antigravity / Claude Code / Codex）

```bash
# 同步 3 个原子 Skill 软链与常驻宪法至 Antigravity 插件、Claude Code 与 Codex（不重复写入 ~/.agents/skills，自动清理已退役旧软链并保留 @RTK.md 等用户内容）
python3 scripts/sync_plugin.py --all-hosts

# 校验全宿主同步状态与仓库结构不变量（零第三方依赖）
python3 scripts/sync_plugin.py --all-hosts --check
python3 scripts/verify.py && python3 -m unittest discover -s tests
```

- **Antigravity 建议配置**：在 `Settings → Models & Usage → Orchestrator Settings` 中分别指定旗舰规划模型与高速执行模型；开启 `aperture` 全局插件后，`rules/AGENTS.md` 自动注入会话（注：`.agents/` 仅为工作区级目录，全局配置位于 `~/.gemini/config/plugins/aperture/`）。

[Apache License 2.0](LICENSE)
