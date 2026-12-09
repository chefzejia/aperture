#!/usr/bin/env python3
"""Unit and integration guard tests for verify.py, replay.py, and the git-bus hook."""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "evals"))

import replay  # noqa: E402
import sync_plugin  # noqa: E402
import verify  # noqa: E402


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.setdefault("GIT_AUTHOR_NAME", "Test")
    env.setdefault("GIT_AUTHOR_EMAIL", "test@example.com")
    env.setdefault("GIT_COMMITTER_NAME", "Test")
    env.setdefault("GIT_COMMITTER_EMAIL", "test@example.com")
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
        env=env,
    )


def _init_min_aperture_repo(repo: Path) -> None:
    _git(repo, "init", "-b", "main")
    (repo / "VERSION").write_text("1.0.0\n", encoding="utf-8")
    skill_dir = repo / "skills" / "demo"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\nname: demo\nversion: 1.0.0\ndescription: >\n  Demo skill.\n---\n\n# Demo\n",
        encoding="utf-8",
    )
    (repo / "AGENTS.md").write_text("# Demo Repo\n\n- [demo](skills/demo/SKILL.md)\n", encoding="utf-8")
    evals_dir = repo / "evals"
    evals_dir.mkdir(parents=True)
    (evals_dir / "scenarios.toml").write_text(
        '[[scenario]]\nid = "demo-basic"\nskills = ["demo"]\nprompt = "hi"\ncriteria = ["ok"]\n',
        encoding="utf-8",
    )
    assets_dir = repo / "assets"
    assets_dir.mkdir(parents=True)
    (assets_dir / "logo.svg").write_text("<svg></svg>\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "init")


class VerifyGuardTests(unittest.TestCase):
    def test_clean_repo_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_min_aperture_repo(repo)
            ver, skills, mds, errors = verify.verify_repo(repo)
            self.assertEqual(ver, "1.0.0")
            self.assertEqual(skills, 1)
            self.assertEqual(mds, 2)
            self.assertEqual(errors, [])

    def test_untracked_skill_link_escape_and_broken_link_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_min_aperture_repo(repo)
            (repo / "README.md").write_text("# Root\n", encoding="utf-8")
            # Untracked new skill file escaping boundary + untracked doc with broken link.
            new_skill = repo / "skills" / "fresh"
            new_skill.mkdir(parents=True)
            (new_skill / "SKILL.md").write_text(
                "---\nname: fresh\nversion: 1.0.0\ndescription: Fresh.\n---\n\n[escape](../../README.md)\n",
                encoding="utf-8",
            )
            (repo / "notes.md").write_text("[missing](does-not-exist.md)\n", encoding="utf-8")
            _, _, _, errors = verify.verify_repo(repo)
            self.assertTrue(any("escapes standalone skill boundary" in e for e in errors), errors)
            self.assertTrue(any("broken relative link 'does-not-exist.md'" in e for e in errors), errors)

    def test_percent_encoded_path_and_anchor_and_double_backtick_code_span(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_min_aperture_repo(repo)
            target = repo / "中文文档.md"
            target.write_text("# 第一节 概述\n", encoding="utf-8")
            encoded_path = quote("中文文档.md")
            encoded_anchor = quote("第一节-概述")
            (repo / "README.md").write_text(
                f"[ok]({encoded_path}#{encoded_anchor})\n\n"
                "Inline double backticks: ``[not a link](missing.md)`` and `[also ignored](nope.md)`.\n\n"
                "Multiline single span: `line1\n[multiline-ignored](missing1.md)\nline3`.\n\n"
                "Multiline double span: ``line1\n`[multiline-ignored-2](missing2.md)`\nline3``.\n",
                encoding="utf-8",
            )
            _, _, _, errors = verify.verify_repo(repo)
            self.assertEqual(errors, [])

    def test_unclosed_backtick_does_not_swallow_next_paragraph(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_min_aperture_repo(repo)
            (repo / "README.md").write_text(
                "Paragraph with unclosed `backtick.\n\n"
                "Second paragraph has a real [broken](still-missing.md) link.\n",
                encoding="utf-8",
            )
            _, _, _, errors = verify.verify_repo(repo)
            self.assertTrue(any("still-missing.md" in e for e in errors), errors)

    def test_forbidden_asset_filenames_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_min_aperture_repo(repo)
            assets = repo / "skills" / "demo" / "assets"
            assets.mkdir()
            (assets / "AGENTS.md").write_text("# bad\n", encoding="utf-8")
            (assets / "CLAUDE.md").write_text("# bad\n", encoding="utf-8")
            _, _, _, errors = verify.verify_repo(repo)
            self.assertTrue(any("AGENTS.md" in e for e in errors), errors)
            self.assertTrue(any("CLAUDE.md" in e for e in errors), errors)

    def test_version_mismatch_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_min_aperture_repo(repo)
            (repo / "VERSION").write_text("2.0.0\n", encoding="utf-8")
            _, _, _, errors = verify.verify_repo(repo)
            self.assertTrue(any("does not match root VERSION '2.0.0'" in e for e in errors), errors)

    def test_malformed_or_flow_collection_frontmatter_rejected(self) -> None:
        for bad_desc in ("{unterminated", "{a: 1}", "[a, b]", '"unterminated'):
            with tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                _init_min_aperture_repo(repo)
                (repo / "skills" / "demo" / "SKILL.md").write_text(
                    f"---\nname: demo\nversion: 1.0.0\ndescription: {bad_desc}\n---\n\n# Demo\n",
                    encoding="utf-8",
                )
                _, _, _, errors = verify.verify_repo(repo)
                self.assertTrue(errors, f"expected verify_repo to reject description: {bad_desc}")

    def test_asset_json_and_yaml_templates_validated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_min_aperture_repo(repo)
            assets = repo / "skills" / "demo" / "assets"
            assets.mkdir()
            (assets / "bad.template.json").write_text("{broken json", encoding="utf-8")
            (assets / "bad.yml").write_text("name: ok\n\tbad: indent\n", encoding="utf-8")
            (assets / "unclosed.yaml").write_text('title: "unterminated\n', encoding="utf-8")
            _, _, _, errors = verify.verify_repo(repo)
            self.assertTrue(any("bad.template.json" in e and "Fix:" in e for e in errors), errors)
            self.assertTrue(any("bad.yml" in e and "Fix:" in e for e in errors), errors)
            self.assertTrue(any("unclosed.yaml" in e and "Fix:" in e for e in errors), errors)

    def test_missing_skill_routing_and_eval_coverage_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_min_aperture_repo(repo)
            extra = repo / "skills" / "extra"
            extra.mkdir(parents=True)
            (extra / "SKILL.md").write_text(
                "---\nname: extra\nversion: 1.0.0\ndescription: Extra.\n---\n\n# Extra\n",
                encoding="utf-8",
            )
            _, _, _, errors = verify.verify_repo(repo)
            self.assertTrue(any("AGENTS.md" in e and "extra" in e and "Fix:" in e for e in errors), errors)
            self.assertTrue(any("scenarios.toml" in e and "extra" in e and "Fix:" in e for e in errors), errors)

    def test_skill_size_budget_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_min_aperture_repo(repo)
            skill_md = repo / "skills" / "demo" / "SKILL.md"
            header = "---\nname: demo\nversion: 1.0.0\ndescription: Demo.\n---\n\n# Demo\n\n"
            skill_md.write_text(header + ("a" * (verify.MAX_SKILL_BYTES + 64)), encoding="utf-8")
            _, _, _, errors = verify.verify_repo(repo)
            self.assertTrue(any("exceeds Aperture budget" in e and "Fix:" in e for e in errors), errors)


class SyncPluginTests(unittest.TestCase):
    def test_dry_run_makes_zero_writes_and_sync_preserves_third_party_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            _init_min_aperture_repo(repo)
            plugin_dir = base / "plugin"
            agents_dir = base / "agents"

            # --dry-run must not even create missing target directories.
            actions, errors = sync_plugin.sync_plugin(repo, plugin_dir, agents_dir, dry_run=True)
            self.assertEqual(errors, [])
            self.assertTrue(actions)
            self.assertFalse(plugin_dir.exists())
            self.assertFalse(agents_dir.exists())

            # Seed local private dir + custom plugin.json + third-party symlink.
            (plugin_dir / "skills" / "gpt-peer").mkdir(parents=True)
            (plugin_dir / "skills" / "gpt-peer" / "SKILL.md").write_text("private", encoding="utf-8")
            (plugin_dir / "plugin.json").write_text(
                json.dumps(
                    {
                        "name": "aperture",
                        "displayName": "Aperture Custom",
                        "version": "0.9.0",
                        "customField": ["keep-me"],
                    }
                ),
                encoding="utf-8",
            )
            third_party_src = base / "external-skill"
            third_party_src.mkdir()
            agents_dir.mkdir(parents=True)
            (agents_dir / "external-skill").symlink_to(third_party_src.resolve())

            # --check reports drift before syncing without mutating anything.
            drifts, errors = sync_plugin.sync_plugin(repo, plugin_dir, agents_dir, check=True)
            self.assertEqual(errors, [])
            self.assertTrue(drifts)
            self.assertFalse((plugin_dir / "skills" / "demo").exists())

            # Full sync updates symlinks & version while keeping custom keys and private/third-party entries.
            actions, errors = sync_plugin.sync_plugin(repo, plugin_dir, agents_dir)
            self.assertEqual(errors, [])
            self.assertTrue(actions)
            self.assertEqual(
                (plugin_dir / "skills" / "demo").resolve(),
                (repo / "skills" / "demo").resolve(),
            )
            self.assertEqual(
                (agents_dir / "demo").resolve(),
                (repo / "skills" / "demo").resolve(),
            )
            self.assertEqual(
                (plugin_dir / "assets" / "logo.svg").resolve(),
                (repo / "assets" / "logo.svg").resolve(),
            )
            self.assertTrue((plugin_dir / "skills" / "gpt-peer" / "SKILL.md").is_file())
            self.assertEqual((agents_dir / "external-skill").resolve(), third_party_src.resolve())

            meta = json.loads((plugin_dir / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["version"], "1.0.0")
            self.assertEqual(meta["displayName"], "Aperture Custom")
            self.assertEqual(meta["customField"], ["keep-me"])

            # --check is now clean (exit 0 equivalent).
            drifts, errors = sync_plugin.sync_plugin(repo, plugin_dir, agents_dir, check=True)
            self.assertEqual(errors, [])
            self.assertEqual(drifts, [])
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    sync_plugin.main(["--repo", str(repo), "--plugin-dir", str(plugin_dir), "--agents-dir", str(agents_dir), "--check"]),
                    0,
                )

            # Drift when VERSION bumps or a new skill appears.
            (repo / "VERSION").write_text("1.0.1\n", encoding="utf-8")
            drifts, errors = sync_plugin.sync_plugin(repo, plugin_dir, agents_dir, check=True)
            self.assertEqual(errors, [])
            self.assertTrue(any("version" in d for d in drifts), drifts)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(
                    sync_plugin.main(["--repo", str(repo), "--plugin-dir", str(plugin_dir), "--agents-dir", str(agents_dir), "--check"]),
                    1,
                )

            # Removing a skill from repo prunes stale Aperture symlink without touching third-party/private dirs.
            (repo / "skills" / "obsolete").mkdir(parents=True)
            (repo / "skills" / "obsolete" / "SKILL.md").write_text(
                "---\nname: obsolete\nversion: 1.0.1\ndescription: Old.\n---\n", encoding="utf-8"
            )
            _, errors = sync_plugin.sync_plugin(repo, plugin_dir, agents_dir)
            self.assertEqual(errors, [])
            self.assertTrue((plugin_dir / "skills" / "obsolete").is_symlink())
            self.assertTrue((agents_dir / "obsolete").is_symlink())

            for p in (repo / "skills" / "obsolete").rglob("*"):
                if p.is_file():
                    p.unlink()
            (repo / "skills" / "obsolete").rmdir()

            actions, errors = sync_plugin.sync_plugin(repo, plugin_dir, agents_dir)
            self.assertEqual(errors, [])
            self.assertFalse(os.path.lexists(plugin_dir / "skills" / "obsolete"))
            self.assertFalse(os.path.lexists(agents_dir / "obsolete"))
            self.assertTrue((plugin_dir / "skills" / "gpt-peer" / "SKILL.md").is_file())
            self.assertEqual((agents_dir / "external-skill").resolve(), third_party_src.resolve())


class ReplayTests(unittest.TestCase):
    def test_slug_preserves_provider_prefix(self) -> None:
        self.assertNotEqual(replay.slug("providerA/gpt-5@high"), replay.slug("providerB/gpt-5@high"))
        self.assertEqual(replay.slug("providerA/gpt-5@high"), "providerA__gpt-5_high")

    def test_parse_judgement_with_surrounding_braces_and_prose(self) -> None:
        raw = (
            'Note {ignored}: {"meta": 1}\n'
            '{"results": [{"id": 2, "pass": false, "reason": "missed"}, '
            '{"id": 1, "pass": true, "reason": "ok"}]}\n'
            "Trailing {comment}"
        )
        parsed = replay.parse_judgement(raw, 2)
        self.assertEqual(parsed, [{"pass": True, "reason": "ok"}, {"pass": False, "reason": "missed"}])

    def test_parse_judgement_rejects_bad_ids_without_type_error(self) -> None:
        for bad in (
            '{"results": [{"id": "1", "pass": true}]}',
            '{"results": [{"id": true, "pass": true}]}',
            '{"results": ["not-a-dict"]}',
            '{"results": [{"id": 1, "pass": "yes"}]}',
        ):
            with self.assertRaises(ValueError):
                replay.parse_judgement(bad, 1)

    def _write_record(
        self,
        run_dir: Path,
        sid: str,
        model: str,
        criteria: list[str],
        passes: list[bool],
        *,
        repeat: int = 0,
        judge: str | None = "judge-a",
        criteria_override: list[str] | None = None,
        prompt: str | None = None,
    ) -> None:
        c_sha = replay.sha(json.dumps(criteria_override or criteria, ensure_ascii=False))
        rec: dict = {
            "scenario": sid,
            "model": model,
            "repeat": repeat,
            "criteria_sha": c_sha,
            "results": [{"pass": p, "reason": "ok" if p else "fail"} for p in passes],
        }
        if prompt is not None:
            rec["prompt_sha"] = replay.sha(prompt.strip())
        if judge is not None:
            rec["judge"] = judge
        p = run_dir / sid / f"{replay.slug(model)}.{repeat}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec), encoding="utf-8")

    def test_compare_fail_closed_cases_and_pass_worse(self) -> None:
        scenarios = [
            {"id": "s1", "criteria": ["c1", "c2"]},
            {"id": "s2", "criteria": ["c3"]},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root / "a", root / "b"
            a.mkdir()
            b.mkdir()

            # Missing directory -> fail closed (2)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(replay.compare(a, root / "missing", scenarios), 2)

            # Empty / no overlapping models -> fail closed (2)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(replay.compare(a, b, scenarios), 2)

            # Stale criteria_sha on s1 alongside valid s2 -> MUST fail closed (2) mentioning stale, not silently compare only s2
            self._write_record(a, "s1", "m1", scenarios[0]["criteria"], [True, True], criteria_override=["old"])
            self._write_record(b, "s1", "m1", scenarios[0]["criteria"], [True, True])
            self._write_record(a, "s2", "m1", scenarios[1]["criteria"], [True])
            self._write_record(b, "s2", "m1", scenarios[1]["criteria"], [True])
            stale_err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stale_err):
                self.assertEqual(replay.compare(a, b, scenarios), 2)
            self.assertIn("stale", stale_err.getvalue())

            # Judge mismatch -> fail closed (2)
            self._write_record(a, "s1", "m1", scenarios[0]["criteria"], [True, True], judge="judge-a")
            self._write_record(b, "s1", "m1", scenarios[0]["criteria"], [True, True], judge="judge-b")
            self._write_record(b, "s2", "m1", scenarios[1]["criteria"], [True], judge="judge-b")
            judge_err = io.StringIO()
            with contextlib.redirect_stderr(judge_err):
                self.assertEqual(replay.compare(a, b, scenarios), 2)
            self.assertIn("judge mismatch", judge_err.getvalue())

            # Matching judge + one-sided new scenario s2 (only in b) -> passes (0) and notes s2
            (a / "s2" / f"{replay.slug('m1')}.0.json").unlink()
            self._write_record(b, "s1", "m1", scenarios[0]["criteria"], [True, True], judge="judge-a")
            self._write_record(b, "s2", "m1", scenarios[1]["criteria"], [True], judge="judge-a")
            err_buf = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err_buf):
                self.assertEqual(replay.compare(a, b, scenarios), 0)
            self.assertIn("s2", err_buf.getvalue())

            # Regression -> exit 1
            self._write_record(b, "s1", "m1", scenarios[0]["criteria"], [True, False], judge="judge-a")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(replay.compare(a, b, scenarios), 1)

    def test_compare_rejects_missing_baseline_swapped_judges_and_missing_judge(self) -> None:
        scenarios = [
            {"id": "s1", "criteria": ["c1"]},
            {"id": "s2", "criteria": ["c2"]},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root / "a", root / "b"
            a.mkdir()
            b.mkdir()

            # Baseline has s1 & s2, candidate b lost s2 -> MUST fail closed (2)
            self._write_record(a, "s1", "m1", scenarios[0]["criteria"], [True], judge="j1")
            self._write_record(a, "s2", "m1", scenarios[1]["criteria"], [True], judge="j1")
            self._write_record(b, "s1", "m1", scenarios[0]["criteria"], [True], judge="j1")
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                self.assertEqual(replay.compare(a, b, scenarios), 2)
            self.assertIn("missing baseline", err.getvalue())

            # Swapped per-scenario judges (global set is {j1, j2} on both sides) -> MUST fail closed (2)
            self._write_record(a, "s1", "m1", scenarios[0]["criteria"], [True], judge="j1")
            self._write_record(a, "s2", "m1", scenarios[1]["criteria"], [True], judge="j2")
            self._write_record(b, "s1", "m1", scenarios[0]["criteria"], [True], judge="j2")
            self._write_record(b, "s2", "m1", scenarios[1]["criteria"], [True], judge="j1")
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                self.assertEqual(replay.compare(a, b, scenarios), 2)
            self.assertIn("judge mismatch", err.getvalue())

            # Missing judge field on a record -> MUST fail closed (2)
            self._write_record(a, "s1", "m1", scenarios[0]["criteria"], [True], judge=None)
            self._write_record(a, "s2", "m1", scenarios[1]["criteria"], [True], judge="j1")
            self._write_record(b, "s1", "m1", scenarios[0]["criteria"], [True], judge="j1")
            self._write_record(b, "s2", "m1", scenarios[1]["criteria"], [True], judge="j1")
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                self.assertEqual(replay.compare(a, b, scenarios), 2)
            self.assertIn("missing judge", err.getvalue())

    def test_compare_rejects_missing_baseline_model_repeat_mismatch_and_prompt_drift(self) -> None:
        scenarios = [
            {"id": "s1", "prompt": "Prompt v2", "criteria": ["c1"]},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            # 1. Baseline has m1 & m2, candidate lost entire model m2 -> MUST fail closed (2)
            a1, b1 = root / "a1", root / "b1"
            a1.mkdir()
            b1.mkdir()
            self._write_record(a1, "s1", "m1", ["c1"], [True], prompt="Prompt v2")
            self._write_record(a1, "s1", "m2", ["c1"], [True], prompt="Prompt v2")
            self._write_record(b1, "s1", "m1", ["c1"], [True], prompt="Prompt v2")
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                self.assertEqual(replay.compare(a1, b1, scenarios), 2)
            self.assertIn("missing baseline model", err.getvalue())

            # 2. Repeat count shrinks (2 repeats -> 1 repeat) -> MUST fail closed (2)
            a2, b2 = root / "a2", root / "b2"
            a2.mkdir()
            b2.mkdir()
            self._write_record(a2, "s1", "m1", ["c1"], [True], repeat=0, prompt="Prompt v2")
            self._write_record(a2, "s1", "m1", ["c1"], [True], repeat=1, prompt="Prompt v2")
            self._write_record(b2, "s1", "m1", ["c1"], [True], repeat=0, prompt="Prompt v2")
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                self.assertEqual(replay.compare(a2, b2, scenarios), 2)
            self.assertIn("repeat count mismatch", err.getvalue())

            # 3. Prompt changed while criteria unchanged -> stale prompt_sha MUST fail closed (2)
            a3, b3 = root / "a3", root / "b3"
            a3.mkdir()
            b3.mkdir()
            self._write_record(a3, "s1", "m1", ["c1"], [True], prompt="Prompt v1 OLD")
            self._write_record(b3, "s1", "m1", ["c1"], [True], prompt="Prompt v2")
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                self.assertEqual(replay.compare(a3, b3, scenarios), 2)
            self.assertIn("stale", err.getvalue())

    def test_summarize_reports_pass_at_k_and_pass_power_k(self) -> None:
        scenarios = [
            {"id": "s1", "criteria": ["c1", "c2"]},
            {"id": "s2", "criteria": ["c1", "c2"]},
            {"id": "s3", "criteria": ["c1", "c2"]},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            single_dir = root / "single"
            for sid in ("s1", "s2", "s3"):
                self._write_record(single_dir, sid, "m1", ["c1", "c2"], [True, True], repeat=0)
            single_out = io.StringIO()
            with contextlib.redirect_stdout(single_out):
                replay.summarize(single_dir, scenarios)
            self.assertNotIn("pass@", single_out.getvalue())

            multi_dir = root / "multi"
            # s1: 3/3 full passes
            for rep in range(3):
                self._write_record(multi_dir, "s1", "m1", ["c1", "c2"], [True, True], repeat=rep)
            # s2: 1/3 full passes (flaky)
            self._write_record(multi_dir, "s2", "m1", ["c1", "c2"], [True, True], repeat=0)
            self._write_record(multi_dir, "s2", "m1", ["c1", "c2"], [True, False], repeat=1)
            self._write_record(multi_dir, "s2", "m1", ["c1", "c2"], [False, True], repeat=2)
            # s3: 0/3 full passes
            for rep in range(3):
                self._write_record(multi_dir, "s3", "m1", ["c1", "c2"], [True, False], repeat=rep)

            records, stale = replay.load_records(multi_dir, scenarios)
            self.assertEqual(stale, [])
            stats = replay.compute_pass_k(records, scenarios, ["m1"])
            self.assertEqual(
                stats["m1"],
                {"total_scenarios": 3, "pass_at_k": 2, "pass_pow_k": 1, "k_values": [3]},
            )
            multi_out = io.StringIO()
            with contextlib.redirect_stdout(multi_out):
                replay.summarize(multi_dir, scenarios)
            text = multi_out.getvalue()
            self.assertIn("pass@3=2/3", text)
            self.assertIn("pass^3=1/3", text)


class GitBusHookTests(unittest.TestCase):
    def _extract_hook_script(self) -> str:
        text = (ROOT / "skills" / "multi-agent-collab" / "references" / "git-bus.md").read_text(encoding="utf-8")
        m = re.search(r"```bash\n(.*?)\n```", text, re.S)
        self.assertIsNotNone(m, "git-bus.md must contain a bash hook block")
        assert m is not None
        return m.group(1)

    def test_post_commit_hook_edge_triggers_and_worktree_isolation(self) -> None:
        template = self._extract_hook_script()
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            _git(repo, "init", "-b", "main")
            wake_log = Path(tmp) / "wakes.log"
            wake_bin = Path(tmp) / "wake.sh"
            wake_bin.write_text(f'#!/usr/bin/env bash\necho "$*" >> "{wake_log}"\n', encoding="utf-8")
            wake_bin.chmod(wake_bin.stat().st_mode | stat.S_IXUSR)

            hook_script = template.replace("<wake-project-router-command>", str(wake_bin)).replace("<project>", "demo")
            hook_path = repo / ".git" / "hooks" / "post-commit"
            hook_path.write_text(hook_script + "\n", encoding="utf-8")
            hook_path.chmod(hook_path.stat().st_mode | stat.S_IXUSR)

            def wake_count() -> int:
                return len(wake_log.read_text(encoding="utf-8").splitlines()) if wake_log.exists() else 0

            (repo / ".gitignore").write_text(".tmp/\n", encoding="utf-8")
            tasks = repo / "docs" / "TASKS.md"
            tasks.parent.mkdir()

            # 1. Initial commit adding Milestone #1 (pending) -> wakes (1)
            tasks.write_text("# Tasks\n\n## [Milestone #1] First\n- **Status**: pending\n", encoding="utf-8")
            _git(repo, "add", ".gitignore", "docs/TASKS.md")
            _git(repo, "commit", "-m", "add m1")
            self.assertEqual(wake_count(), 1)

            # 2. Unrelated code commit -> no wake (1)
            (repo / "app.txt").write_text("v1\n", encoding="utf-8")
            _git(repo, "add", "app.txt")
            _git(repo, "commit", "-m", "code change")
            self.assertEqual(wake_count(), 1)

            # 3. Router closes #1 (pending -> verified) -> no self-wake (1)
            tasks.write_text("# Tasks\n\n## [Milestone #1] First\n- **Status**: verified\n", encoding="utf-8")
            _git(repo, "commit", "--only", "docs/TASKS.md", "-m", "verify m1")
            self.assertEqual(wake_count(), 1)

            # 4. Create linked worktree before Brain adds #2
            wt = repo / ".tmp" / "worktrees" / "m2-s1"
            _git(repo, "worktree", "add", "-b", "m2-s1", str(wt))

            # 5. Brain appends #2 with plain "Status: pending" on main -> wakes (2)
            tasks.write_text(
                "# Tasks\n\n## [Milestone #1] First\n- **Status**: verified\n\n"
                "## [Milestone #2] Second\nStatus: pending\n",
                encoding="utf-8",
            )
            _git(repo, "commit", "--only", "docs/TASKS.md", "-m", "add m2")
            self.assertEqual(wake_count(), 2)

            # 6. Worker commits and resolves a merge of main inside linked worktree (fires post-commit)
            # -> MUST NOT wake (still 2) and must not error on `.git` being a file
            (wt / "slice.txt").write_text("work\n", encoding="utf-8")
            _git(wt, "add", "slice.txt")
            _git(wt, "commit", "-m", "worker slice")
            _git(wt, "merge", "--no-commit", "--no-ff", "main")
            merge_res = _git(wt, "commit", "-m", "merge main into worktree")
            self.assertNotIn("Not a directory", merge_res.stderr)
            self.assertEqual(wake_count(), 2)

            # 7. Rewriting block heading so diff treats Status: pending as context -> NEW_PENDING wakes (3)
            tasks.write_text(
                "# Tasks\n\n## [Milestone #1] First\n- **Status**: verified\n\n"
                "## [Milestone #3] Rewritten\nStatus: pending\n",
                encoding="utf-8",
            )
            _git(repo, "commit", "--only", "docs/TASKS.md", "-m", "rewrite heading")
            self.assertEqual(wake_count(), 3)

            err_file = repo / ".git" / "router-wakeup.err"
            if err_file.exists():
                self.assertEqual(err_file.read_text(encoding="utf-8").strip(), "")


if __name__ == "__main__":
    unittest.main()
