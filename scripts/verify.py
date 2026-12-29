#!/usr/bin/env python3
"""Minimal structural guard for Aperture: required files, metadata parity, budgets, and skill boundaries."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SEMVER_RE = re.compile(r"^(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
FORBIDDEN_ASSET_NAMES = {"AGENTS.md", "CLAUDE.md"}
MAX_SKILL_BYTES = 10_000
MAX_CONSTITUTION_LINES = 60
MAX_CONSTITUTION_BYTES = 3_600
MAX_HOST_LINES = 30


def _strip_code(md: str) -> str:
    lines, fenced = [], False
    for line in md.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced:
            lines.append(re.sub(r"`+[^`]*`+", "", line))
    return "\n".join(lines)


def _read_frontmatter(text: str) -> dict[str, str] | None:
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        return None
    out: dict[str, str] = {}
    cur_key: str | None = None
    for line in text[4:].split("\n---\n", 1)[0].splitlines():
        if cur_key and line.startswith("  "):
            out[cur_key] = f"{out[cur_key]} {line.strip()}".strip()
            continue
        cur_key = None
        if m := re.match(r"^([a-zA-Z0-9_-]+):\s*(.*)$", line):
            k, v = m.group(1), m.group(2).strip().strip("\"'")
            out[k] = "" if v in (">", "|", ">-", "|-") else v
            cur_key = k if v in (">", "|", ">-", "|-") else None
    return out


def verify_repo(root: Path = ROOT) -> tuple[str, int, int, list[str]]:
    root, errors = root.resolve(), []
    ver = (root / "VERSION").read_text(encoding="utf-8").strip() if (root / "VERSION").is_file() else ""
    if not SEMVER_RE.match(ver):
        errors.append(f"VERSION: invalid or missing ASCII X.Y.Z version ({ver!r})")

    const_path = root / "rules" / "constitution.md"
    const_text = const_path.read_text(encoding="utf-8") if const_path.is_file() else ""
    if not const_text.strip() or len(const_text.splitlines()) > MAX_CONSTITUTION_LINES:
        errors.append(f"rules/constitution.md: missing, empty, or exceeds {MAX_CONSTITUTION_LINES} lines")
    if const_path.is_file() and const_path.stat().st_size > MAX_CONSTITUTION_BYTES:
        errors.append(f"rules/constitution.md: exceeds {MAX_CONSTITUTION_BYTES} bytes")

    hosts = list((root / "rules" / "hosts").glob("*.md")) if (root / "rules" / "hosts").is_dir() else []
    if not hosts:
        errors.append("rules/hosts: missing host adapter *.md")
    for hp in hosts:
        ht = hp.read_text(encoding="utf-8")
        if not ht.strip() or len(ht.splitlines()) > MAX_HOST_LINES:
            errors.append(f"{hp.relative_to(root)}: empty or exceeds {MAX_HOST_LINES} lines")

    skills_dir = root / "skills"
    skill_dirs = sorted(p for p in skills_dir.iterdir() if not p.name.startswith(".") and p.is_dir()) if skills_dir.is_dir() else []
    if not skill_dirs:
        errors.append("skills: no skill packages found")
    if skills_dir.exists() and (skills_dir.is_symlink() or any(p.is_symlink() for p in skills_dir.rglob("*"))):
        errors.append("skills: symlinks are forbidden inside standalone skill packages")

    agents_text = (root / "AGENTS.md").read_text(encoding="utf-8") if (root / "AGENTS.md").is_file() else ""
    skill_count = 0
    for sd in [d for d in skill_dirs if not d.is_symlink()]:
        smd = sd / "SKILL.md"
        if not smd.is_file():
            errors.append(f"skills/{sd.name}: missing SKILL.md")
            continue
        skill_count += 1
        rel = smd.relative_to(root)
        if smd.stat().st_size > MAX_SKILL_BYTES:
            errors.append(f"{rel}: exceeds {MAX_SKILL_BYTES} bytes")
        fm = _read_frontmatter(smd.read_text(encoding="utf-8"))
        if not fm or fm.get("name") != sd.name or (ver and fm.get("version") != ver) or not fm.get("description"):
            errors.append(f"{rel}: frontmatter requires name={sd.name}, version={ver}, and non-empty description")
        if f"skills/{sd.name}/SKILL.md" not in agents_text:
            errors.append(f"AGENTS.md: missing route for skills/{sd.name}/SKILL.md")

    md_count = 0
    for md_file in sorted(root.rglob("*.md")):
        rel = md_file.relative_to(root)
        if any(part.startswith(".") or part == "thirdparty" for part in rel.parts) or md_file.is_symlink():
            continue
        if md_file.name.endswith(".template.md"):
            if len(rel.parts) < 4 or rel.parts[0] != "skills" or rel.parts[2] != "assets":
                errors.append(f"{rel}: template must live under skills/<skill>/assets/")
            continue
        if len(rel.parts) >= 4 and rel.parts[0] == "skills" and rel.parts[2] == "assets" and md_file.name in FORBIDDEN_ASSET_NAMES:
            errors.append(f"{rel}: forbidden asset filename {md_file.name}")
        md_count += 1
        for raw_target in LINK_RE.findall(_strip_code(md_file.read_text(encoding="utf-8"))):
            target = unquote(raw_target.strip().split()[0].partition("#")[0])
            if not target or target.startswith(("http://", "https://", "mailto:")) or "<" in target:
                continue
            resolved = (md_file.parent / target).resolve()
            if not resolved.exists():
                errors.append(f"{rel}: broken link '{raw_target}'")
            elif rel.parts[0] == "skills" and not resolved.is_relative_to((root / "skills" / rel.parts[1]).resolve()):
                errors.append(f"{rel}: link '{raw_target}' escapes skill boundary")
    return ver, skill_count, md_count, errors


if __name__ == "__main__":
    ver, skills, mds, errs = verify_repo(ROOT)
    for e in errs:
        print(f"FAIL: {e}", file=sys.stderr)
    if not errs:
        print(f"OK: v{ver} — {skills} skills and {mds} markdown files verified.")
    sys.exit(1 if errs else 0)
