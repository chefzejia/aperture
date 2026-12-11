<p align="center">
  <img src="assets/logo.svg" alt="Aperture" width="96" height="96" />
</p>

# Aperture

> **Focus infinite intelligence into finite purpose.**
> **以有限之孔径，聚无限之智能。**

当编码算力趋于充裕，真正稀缺的是人的单线程注意力与确定性边界。Aperture 以 **1 份常驻宪法 + 1 篇底层公理 + 4 个自封闭正交 Skill**，管住 Agent 开发中的代码膨胀、回音室自嗨与防御性加码（完整路由见 [AGENTS.md](AGENTS.md)）。

## 挂载至宿主（Antigravity）

```bash
# 同步 4 个 Skill 软链、logo、plugin.json，并拼接生成 ~/.gemini/config/plugins/aperture/rules/AGENTS.md
python3 scripts/sync_plugin.py --agents-dir "$HOME/.agents/skills"

# 校验插件同步状态与仓库基础约束（零第三方依赖）
python3 scripts/sync_plugin.py --check --agents-dir "$HOME/.agents/skills"
python3 scripts/verify.py && python3 -m unittest discover -s tests
```

- **Antigravity 建议配置**：在 `Settings → Models & Usage → Orchestrator Settings` 中分别指定旗舰规划模型与高速执行模型；开启 `aperture` 全局插件后，`rules/AGENTS.md` 自动注入会话（注：`.agents/` 仅为工作区级目录，全局配置位于 `~/.gemini/config/plugins/aperture/`）。

[Apache License 2.0](LICENSE)
