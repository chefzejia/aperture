#!/usr/bin/env python3
"""Synchronize Aperture skills, logo, and plugin metadata into host plugin directories.

Usage:
  python3 scripts/sync_plugin.py [--dry-run] [--check] [--agents-dir ~/.agents/skills]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

DEFAULT_REPO = Path(__file__).resolve().parent.parent
DEFAULT_PLUGIN_DIR = Path.home() / ".gemini" / "config" / "plugins" / "aperture"
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


def discover_skills(repo: Path) -> list[str]:
    skills_dir = repo / "skills"
    if not skills_dir.is_dir():
        return []
    return sorted(
        d.name
        for d in skills_dir.iterdir()
        if d.is_dir() and not d.name.startswith(".") and (d / "SKILL.md").is_file()
    )


def read_version(repo: Path) -> str:
    version_file = repo / "VERSION"
    if not version_file.is_file():
        raise ValueError(f"missing VERSION file at {version_file}")
    ver = version_file.read_text(encoding="utf-8").strip()
    if not SEMVER_RE.match(ver):
        raise ValueError(f"invalid SemVer in {version_file}: {ver!r}")
    return ver


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def _atomic_symlink(src_resolved: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp_link = dst.parent / f".{dst.name}.tmp.{os.getpid()}"
    tmp_link.unlink(missing_ok=True)
    try:
        os.symlink(str(src_resolved), str(tmp_link))
        os.replace(tmp_link, dst)
    except Exception:
        tmp_link.unlink(missing_ok=True)
        raise


def _resolve_raw_link(entry: Path) -> Path:
    raw = Path(os.readlink(entry))
    if not raw.is_absolute():
        raw = entry.parent / raw
    return raw.resolve(strict=False)


def _sync_symlink(
    dst: Path,
    src_resolved: Path,
    label: str,
    *,
    dry_run: bool,
    check: bool,
    actions: list[str],
    errors: list[str],
) -> None:
    if dst.is_symlink():
        cur_resolved = _resolve_raw_link(dst)
        if dst.exists() and cur_resolved == src_resolved:
            return
        msg = (
            f"drift: {label} points to {cur_resolved}, expected {src_resolved}"
            if check
            else f"update symlink {label} -> {src_resolved}"
        )
        actions.append(msg)
        if not dry_run and not check:
            _atomic_symlink(src_resolved, dst)
        return

    if os.path.lexists(dst):
        errors.append(f"conflict: {dst} exists and is not a symlink; refusing to overwrite")
        return

    msg = (
        f"drift: missing symlink {label} -> {src_resolved}"
        if check
        else f"link {label} -> {src_resolved}"
    )
    actions.append(msg)
    if not dry_run and not check:
        _atomic_symlink(src_resolved, dst)


def _prune_stale_symlinks(
    target_dir: Path,
    valid_names: set[str],
    repo_skills_root: Path,
    dir_label: str,
    *,
    dry_run: bool,
    check: bool,
    actions: list[str],
) -> None:
    if not target_dir.is_dir():
        return
    for entry in sorted(target_dir.iterdir(), key=lambda p: p.name):
        if not entry.is_symlink():
            continue
        resolved_target = _resolve_raw_link(entry)
        if not resolved_target.is_relative_to(repo_skills_root):
            continue
        if entry.name in valid_names and resolved_target.exists():
            continue
        msg = (
            f"drift: stale symlink {dir_label}/{entry.name} -> {resolved_target}"
            if check
            else f"prune stale symlink {dir_label}/{entry.name}"
        )
        actions.append(msg)
        if not dry_run and not check:
            entry.unlink()


def _default_plugin_metadata(version: str) -> dict:
    return {
        "name": "aperture",
        "displayName": "Aperture",
        "version": version,
        "logo": "assets/logo.svg",
        "description": (
            "AI-Native engineering discipline, minimal anti-rot project governance, "
            "unified multi-agent collaboration (single-host & dual-loop), "
            "feedback & bounded RSI loop, shared knowledge-base management, and "
            "offline web research packages."
        ),
        "repository": "https://github.com/chefzejia/aperture",
        "suggestedPrompts": [
            "按 project-governance 梳理并初始化本仓库的极简 AGENTS.md 与治理文档",
            "按 engineering-discipline 的原语守恒、反 Slop 单测与破壁验证纪律审查当前改动",
            "按 multi-agent-collab 规划或执行当前里程碑",
        ],
    }


def _sync_plugin_json(
    plugin_json: Path,
    version: str,
    *,
    dry_run: bool,
    check: bool,
    actions: list[str],
    errors: list[str],
) -> None:
    if plugin_json.is_symlink() or (os.path.lexists(plugin_json) and not plugin_json.is_file()):
        errors.append(f"conflict: {plugin_json} is not a regular file")
        return

    if plugin_json.is_file():
        try:
            data = json.loads(plugin_json.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"invalid plugin.json at {plugin_json}: {exc}")
            return
        if not isinstance(data, dict):
            errors.append(f"invalid plugin.json at {plugin_json}: expected JSON object")
            return
        cur_ver = data.get("version")
        if cur_ver == version:
            return
        msg = (
            f"drift: plugin.json version is {cur_ver!r}, expected {version!r}"
            if check
            else f"update plugin.json version {cur_ver!r} -> {version!r}"
        )
        actions.append(msg)
        if not dry_run and not check:
            data["version"] = version
            _atomic_write_text(plugin_json, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        return

    msg = (
        f"drift: missing {plugin_json} (expected version {version!r})"
        if check
        else f"create plugin.json (version {version})"
    )
    actions.append(msg)
    if not dry_run and not check:
        _atomic_write_text(
            plugin_json,
            json.dumps(_default_plugin_metadata(version), ensure_ascii=False, indent=2) + "\n",
        )


def sync_plugin(
    repo: Path,
    plugin_dir: Path,
    agents_dir: Path | None = None,
    *,
    dry_run: bool = False,
    check: bool = False,
) -> tuple[list[str], list[str]]:
    """Sync skills, logo, and plugin.json from repo into plugin_dir (and optional agents_dir).

    Returns (actions, errors). Under dry_run=True or check=True, zero filesystem writes occur.
    """
    actions: list[str] = []
    errors: list[str] = []

    repo = repo.resolve()
    try:
        version = read_version(repo)
    except ValueError as exc:
        errors.append(str(exc))
        return actions, errors

    skills = discover_skills(repo)
    if not skills:
        errors.append(f"no skills discovered under {repo / 'skills'}")
        return actions, errors

    logo_src = (repo / "assets" / "logo.svg").resolve()
    if not logo_src.is_file():
        errors.append(f"missing logo asset at {logo_src}")
        return actions, errors

    repo_skills_root = (repo / "skills").resolve()
    plugin_skills_dir = plugin_dir / "skills"
    valid_names = set(skills)

    for skill in skills:
        src = (repo_skills_root / skill).resolve()
        _sync_symlink(
            plugin_skills_dir / skill,
            src,
            f"plugin/skills/{skill}",
            dry_run=dry_run,
            check=check,
            actions=actions,
            errors=errors,
        )

    _prune_stale_symlinks(
        plugin_skills_dir,
        valid_names,
        repo_skills_root,
        "plugin/skills",
        dry_run=dry_run,
        check=check,
        actions=actions,
    )

    _sync_symlink(
        plugin_dir / "assets" / "logo.svg",
        logo_src,
        "plugin/assets/logo.svg",
        dry_run=dry_run,
        check=check,
        actions=actions,
        errors=errors,
    )

    _sync_plugin_json(
        plugin_dir / "plugin.json",
        version,
        dry_run=dry_run,
        check=check,
        actions=actions,
        errors=errors,
    )

    if agents_dir is not None:
        for skill in skills:
            src = (repo_skills_root / skill).resolve()
            _sync_symlink(
                agents_dir / skill,
                src,
                f"agents/{skill}",
                dry_run=dry_run,
                check=check,
                actions=actions,
                errors=errors,
            )
        _prune_stale_symlinks(
            agents_dir,
            valid_names,
            repo_skills_root,
            "agents",
            dry_run=dry_run,
            check=check,
            actions=actions,
        )

    return actions, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", type=Path, default=DEFAULT_REPO, help="Aperture repository root")
    parser.add_argument("--plugin-dir", type=Path, default=DEFAULT_PLUGIN_DIR, help="Target plugin directory")
    parser.add_argument(
        "--agents-dir",
        type=Path,
        default=None,
        help="Optional extra skills directory to symlink (e.g. ~/.agents/skills)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print planned changes without writing")
    parser.add_argument("--check", action="store_true", help="Verify sync state without writing; exit 1 on drift")
    args = parser.parse_args(argv)

    actions, errors = sync_plugin(
        args.repo,
        args.plugin_dir,
        args.agents_dir,
        dry_run=args.dry_run,
        check=args.check,
    )

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    if args.check:
        if actions:
            for item in actions:
                print(item, file=sys.stderr)
            return 1
        print(f"OK: plugin synced at {args.plugin_dir} (v{read_version(args.repo.resolve())})")
        return 0

    prefix = "[DRY-RUN] " if args.dry_run else ""
    if not actions:
        print(f"{prefix}Already up to date ({args.plugin_dir}, v{read_version(args.repo.resolve())})")
    else:
        for item in actions:
            print(f"{prefix}{item}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
