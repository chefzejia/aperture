#!/usr/bin/env python3
"""Minimal behavioral tests for verify.py and sync_plugin.py physical invariants."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import sync_plugin  # noqa: E402
import verify  # noqa: E402


def _seed_repo(repo: Path) -> None:
    (repo / "VERSION").write_text("1.0.0\n", encoding="utf-8")
    (repo / "rules" / "hosts").mkdir(parents=True)
    (repo / "rules" / "constitution.md").write_text("# Constitution\n\n1. Minimal boundaries.\n", encoding="utf-8")
    (repo / "rules" / "hosts" / "antigravity.md").write_text("## Host: AGY\n\n- Single writer.\n", encoding="utf-8")
    (repo / "skills" / "demo").mkdir(parents=True)
    (repo / "skills" / "demo" / "SKILL.md").write_text(
        "---\nname: demo\ndescription: >\n  Demo skill.\n---\n\n# Demo\n",
        encoding="utf-8",
    )
    (repo / "AGENTS.md").write_text("# Repo\n\n- [demo](skills/demo/SKILL.md)\n", encoding="utf-8")
    (repo / "assets").mkdir()
    (repo / "assets" / "logo.svg").write_text("<svg/>\n", encoding="utf-8")


class GuardAndSyncTests(unittest.TestCase):
    def test_live_repo_and_seed_repo_pass(self) -> None:
        _, live_skills, _, live_errs = verify.verify_repo(ROOT)
        self.assertEqual(live_errs, [])
        self.assertEqual(live_skills, 3)

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_repo(repo)
            ver, skills, _, errs = verify.verify_repo(repo)
            self.assertEqual((ver, skills, errs), ("1.0.0", 1, []))

    def test_verify_enforces_structural_invariants_without_size_caps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_repo(repo)
            # Generous human-readable constitution/skill content must NOT fail arbitrary size caps.
            (repo / "rules" / "constitution.md").write_text("# C\n" + ("readable rule\n" * 400), encoding="utf-8")
            _, _, _, errs_long = verify.verify_repo(repo)
            self.assertEqual(errs_long, [])

            # Real physical invariants MUST fail closed:
            (repo / "rules" / "constitution.md").write_text("   \n", encoding="utf-8")
            (repo / "skills" / "demo" / "assets").mkdir()
            (repo / "skills" / "demo" / "assets" / "AGENTS.md").write_text("bad", encoding="utf-8")
            (repo / "skills" / "demo" / "SKILL.md").write_text(
                "---\nname: wrong\ndescription: d\n---\n[out](../../AGENTS.md)\n[dead](./missing.md)\n",
                encoding="utf-8",
            )
            _, _, _, errs = verify.verify_repo(repo)
            self.assertTrue(any("rules/constitution.md: missing or empty" in e for e in errs), errs)
            self.assertTrue(any("frontmatter requires name=demo" in e for e in errs), errs)
            self.assertTrue(any("escapes skill boundary" in e for e in errs), errs)
            self.assertTrue(any("broken link './missing.md'" in e for e in errs), errs)
            self.assertTrue(any("forbidden asset filename" in e for e in errs), errs)

            (repo / "skills" / "demo" / "link").symlink_to(repo / "AGENTS.md")
            _, _, _, errs2 = verify.verify_repo(repo)
            self.assertTrue(any("symlinks are forbidden" in e for e in errs2), errs2)

    def test_sync_plugin_dry_run_drift_multi_host_pruning_and_third_party_protection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo, plugin_dir, home = base / "repo", base / "plugin", base / "home"
            repo.mkdir()
            _seed_repo(repo)
            s_dirs, r_files = sync_plugin.host_targets(home)
            # Ensure ~/.gemini/GEMINI.md and ~/.agents/skills are NOT targeted (prevents AGY double-injection/mount).
            self.assertNotIn(home / ".gemini" / "GEMINI.md", r_files)
            self.assertNotIn(home / ".agents" / "skills", s_dirs)
            (home / ".claude").mkdir(parents=True)
            (home / ".claude" / "CLAUDE.md").write_text("@RTK.md\n", encoding="utf-8")

            actions, errs = sync_plugin.sync_plugin(repo, plugin_dir, s_dirs, rule_files=r_files, dry_run=True)
            self.assertEqual(errs, [])
            self.assertTrue(actions and not plugin_dir.exists())

            (plugin_dir / "plugin.json").parent.mkdir(parents=True)
            (plugin_dir / "plugin.json").write_text(json.dumps({"version": "0.1.0", "keep": True}), encoding="utf-8")
            actions, errs = sync_plugin.sync_plugin(repo, plugin_dir, s_dirs, rule_files=r_files)
            self.assertEqual(errs, [])
            self.assertIn("Host: AGY", (plugin_dir / "rules" / "AGENTS.md").read_text(encoding="utf-8"))
            claude_md = (home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
            self.assertTrue(claude_md.startswith("@RTK.md\n") and "Minimal boundaries." in claude_md)
            self.assertIn("Minimal boundaries.", (home / ".codex" / "AGENTS.md").read_text(encoding="utf-8"))
            self.assertFalse((home / ".gemini" / "GEMINI.md").exists())
            self.assertFalse((home / ".agents" / "skills").exists())
            for sd in s_dirs:
                self.assertEqual((sd / "demo").resolve(), (repo / "skills" / "demo").resolve())
            pjson = json.loads((plugin_dir / "plugin.json").read_text(encoding="utf-8"))
            self.assertTrue(pjson["keep"])
            self.assertEqual(pjson["description"], sync_plugin.PLUGIN_DESCRIPTION)
            self.assertEqual(sync_plugin.sync_plugin(repo, plugin_dir, s_dirs, rule_files=r_files, check=True), ([], []))

            # Retired Aperture symlinks are detected by --check and pruned while external third-party links stay untouched
            ext_prism = base / "third_party_prism"
            ext_prism.mkdir()
            for target_dir in [plugin_dir / "skills", *s_dirs]:
                (target_dir / "retired-skill").symlink_to((repo / "skills" / "retired-skill").resolve())
                (target_dir / "prism").symlink_to(ext_prism)
            drifts, errs = sync_plugin.sync_plugin(repo, plugin_dir, s_dirs, rule_files=r_files, check=True)
            self.assertEqual(errs, [])
            self.assertEqual(sum("prune" in d for d in drifts), 3)
            prune_actions, errs = sync_plugin.sync_plugin(repo, plugin_dir, s_dirs, rule_files=r_files)
            self.assertEqual(errs, [])
            self.assertEqual(sum("prune" in a for a in prune_actions), 3)
            for target_dir in [plugin_dir / "skills", *s_dirs]:
                self.assertFalse((target_dir / "retired-skill").exists() or (target_dir / "retired-skill").is_symlink())
                self.assertEqual((target_dir / "prism").resolve(), ext_prism.resolve())

            # Rule drift detected across Antigravity + Claude + Codex by --check
            (repo / "rules" / "constitution.md").write_text("# Constitution\n\n1. Changed.\n", encoding="utf-8")
            drifts, errs = sync_plugin.sync_plugin(repo, plugin_dir, s_dirs, rule_files=r_files, check=True)
            self.assertEqual(len(drifts), 3)
            self.assertEqual(errs, [])

            # Same-name external third-party symlink is never overwritten
            ext = base / "third_party_demo"
            ext.mkdir()
            claude_skills = home / ".claude" / "skills"
            (claude_skills / "demo").unlink()
            (claude_skills / "demo").symlink_to(ext)
            _, errs = sync_plugin.sync_plugin(repo, plugin_dir, s_dirs, rule_files=r_files)
            self.assertTrue(any("external path" in e for e in errs), errs)
            self.assertEqual((claude_skills / "demo").resolve(), ext.resolve())


if __name__ == "__main__":
    unittest.main()
