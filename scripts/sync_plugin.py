#!/usr/bin/env python3
"""Sync current Aperture skills, host rules, logo, and plugin.json into host directories."""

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
SEMVER_RE = re.compile(r"^(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)$")


def read_version(repo: Path) -> str:
    ver = (repo / "VERSION").read_text(encoding="utf-8").strip()
    if not SEMVER_RE.match(ver):
        raise ValueError(f"invalid version {ver!r} (expected ASCII X.Y.Z)")
    return ver


def discover_skills(repo: Path) -> list[str]:
    skills_dir = repo / "skills"
    if not skills_dir.is_dir() or skills_dir.is_symlink():
        raise ValueError(f"missing skills directory at {skills_dir}")
    out: list[str] = []
    for d in sorted(skills_dir.iterdir(), key=lambda p: p.name):
        if d.name.startswith(".") or not d.is_dir():
            continue
        if d.is_symlink() or any(p.is_symlink() for p in d.rglob("*")):
            raise ValueError(f"forbidden symlink inside skill package: {d}")
        if (d / "SKILL.md").is_file():
            out.append(d.name)
    return out


def render_host_rules(repo: Path, host: str = "antigravity") -> str:
    c_text = (repo / "rules" / "constitution.md").read_text(encoding="utf-8").strip()
    h_text = (repo / "rules" / "hosts" / f"{host}.md").read_text(encoding="utf-8").strip()
    if not c_text or not h_text:
        raise ValueError("empty constitution or host adapter")
    return f"{c_text}\n\n{h_text}\n"


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except Exception:
        Path(tmp).unlink(missing_ok=True)
        raise


def _sync_link(
    dst: Path, src: Path, repo_root: Path, label: str, *, dry_run: bool, check: bool, actions: list[str], errors: list[str]
) -> None:
    if dst.is_symlink():
        raw = Path(os.readlink(dst))
        cur = (raw if raw.is_absolute() else dst.parent / raw).resolve(strict=False)
        if dst.exists() and cur == src:
            return
        if not cur.is_relative_to(repo_root):
            errors.append(f"conflict: {dst} points to external path {cur}; refusing to overwrite")
            return
    elif os.path.lexists(dst):
        errors.append(f"conflict: {dst} exists and is not a symlink")
        return
    actions.append(f"drift: {label}" if check else f"link {label} -> {src}")
    if not dry_run and not check and not errors:
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.parent / f".{dst.name}.tmp.{os.getpid()}"
        tmp.unlink(missing_ok=True)
        os.symlink(str(src), str(tmp))
        os.replace(tmp, dst)


def sync_plugin(
    repo: Path, plugin_dir: Path, agents_dir: Path | None = None, *, host: str = "antigravity", dry_run: bool = False, check: bool = False
) -> tuple[list[str], list[str]]:
    actions, errors = [], []
    repo = repo.resolve()
    try:
        version = read_version(repo)
        skills = discover_skills(repo)
        rules_text = render_host_rules(repo, host=host)
    except (OSError, ValueError) as exc:
        return actions, [str(exc)]
    logo_src = (repo / "assets" / "logo.svg").resolve()
    if not skills or not logo_src.is_file():
        return actions, ["missing skills or assets/logo.svg"]

    pjson = plugin_dir / "plugin.json"
    pdata: dict = {"name": "aperture", "displayName": "Aperture", "version": version, "logo": "assets/logo.svg"}
    need_pjson = not pjson.is_file()
    if pjson.is_symlink() or (os.path.lexists(pjson) and not pjson.is_file()):
        return actions, [f"conflict: {pjson} is not a regular file"]
    if pjson.is_file():
        try:
            loaded = json.loads(pjson.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict):
                raise ValueError("expected JSON object")
            pdata, need_pjson = loaded, loaded.get("version") != version
        except (json.JSONDecodeError, ValueError) as exc:
            return actions, [f"invalid {pjson}: {exc}"]

    for s in skills:
        src = (repo / "skills" / s).resolve()
        _sync_link(plugin_dir / "skills" / s, src, repo, f"plugin/skills/{s}", dry_run=dry_run, check=check, actions=actions, errors=errors)
        if agents_dir is not None:
            _sync_link(agents_dir / s, src, repo, f"agents/{s}", dry_run=dry_run, check=check, actions=actions, errors=errors)
    _sync_link(plugin_dir / "assets" / "logo.svg", logo_src, repo, "plugin/assets/logo.svg", dry_run=dry_run, check=check, actions=actions, errors=errors)

    rule_dst = plugin_dir / "rules" / "AGENTS.md"
    if rule_dst.is_symlink() or (os.path.lexists(rule_dst) and not rule_dst.is_file()):
        errors.append(f"conflict: {rule_dst} is not a regular file")
    elif not rule_dst.is_file() or rule_dst.read_text(encoding="utf-8") != rules_text:
        actions.append(f"drift: {rule_dst}" if check else "write plugin/rules/AGENTS.md")
        if not dry_run and not check and not errors:
            _atomic_write(rule_dst, rules_text)

    if need_pjson:
        pdata["version"] = version
        actions.append(f"drift: {pjson}" if check else f"write plugin.json (v{version})")
        if not dry_run and not check and not errors:
            _atomic_write(pjson, json.dumps(pdata, ensure_ascii=False, indent=2) + "\n")
    return actions, errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    ap.add_argument("--plugin-dir", type=Path, default=DEFAULT_PLUGIN_DIR)
    ap.add_argument("--agents-dir", type=Path, default=None)
    ap.add_argument("--host", default="antigravity")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    actions, errors = sync_plugin(args.repo, args.plugin_dir, args.agents_dir, host=args.host, dry_run=args.dry_run, check=args.check)
    for msg in (errors if errors else actions):
        print(f"ERROR: {msg}" if errors else (msg if args.check else f"{'[DRY-RUN] ' if args.dry_run else ''}{msg}"), file=sys.stderr if (errors or args.check) else sys.stdout)
    if errors or (args.check and actions):
        return 1
    if not actions:
        print(f"OK: plugin synced at {args.plugin_dir}" if args.check else f"{'[DRY-RUN] ' if args.dry_run else ''}Already up to date ({args.plugin_dir})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
