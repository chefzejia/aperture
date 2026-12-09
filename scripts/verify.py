#!/usr/bin/env python3
"""Guard test suite for Aperture.

Checks:
1. Root `VERSION` exists and follows strict SemVer (`X.Y.Z`).
2. Every directory under `skills/` has a `SKILL.md` with a strict flat-scalar
   YAML frontmatter subset (plain scalars, quoted strings, folded `>` / literal
   `|` blocks; rejects flow collections `{...}`/`[...]`, unterminated quotes or
   brackets, duplicate keys, and malformed lines), with non-empty `name` matching
   the directory name, `version` matching root `VERSION`, and non-empty
   `description`, and stays within the `MAX_SKILL_BYTES` (18,500 bytes) Aperture budget.
3. Every tracked or untracked-unignored non-template `.md` file has valid inline
   and reference-style relative Markdown links (handling backtick/tilde fences,
   multi-backtick inline code spans, percent-encoded paths/anchors, link titles,
   and heading `#anchor` fragments).
4. Every file inside `skills/<skill>/` is 100% self-contained: no relative link
   inside a skill directory may resolve outside that `skills/<skill>/` boundary.
5. Template files (`*.template.md`) exist only under `skills/*/assets/`, and none
   are named `AGENTS.md` or `CLAUDE.md` (which could be accidentally auto-loaded
   by agent hosts); JSON and YAML templates under `skills/*/assets/` are valid.
6. Every skill under `skills/` is routed in `AGENTS.md` and covered by at least
   one scenario in `evals/scenarios.toml`.
7. Tracked files (`git ls-files -z`) contain no `.DS_Store`, `*_backup*`, or `*_old*`
   artifacts, and untracked unignored files (`--others --exclude-standard`) are clean.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
import unicodedata
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING_RE = re.compile(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$")
INLINE_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
REF_DEF_RE = re.compile(r"^ {0,3}\[([^\]]+)\]:\s*(\S+)")
FORBIDDEN_ASSET_NAMES = {"AGENTS.md", "CLAUDE.md"}
MAX_SKILL_BYTES = 18_500


def read_root_version(errors: list[str], root: Path = ROOT) -> str:
    version_file = root / "VERSION"
    if not version_file.is_file():
        errors.append(
            "VERSION: missing root VERSION file | Fix: create VERSION at repository root with a SemVer string (e.g. 1.0.0)"
        )
        return ""
    ver = version_file.read_text(encoding="utf-8").strip()
    if not SEMVER_RE.match(ver):
        errors.append(
            f"VERSION: '{ver}' is not valid SemVer (expected X.Y.Z) | Fix: set VERSION to X.Y.Z format (e.g. 1.0.0)"
        )
    return ver


def strip_fenced_blocks(text: str) -> str:
    out: list[str] = []
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        m = FENCE_OPEN_RE.match(line)
        if m:
            marker = m.group(1)
            if not fence_char:
                fence_char = marker[0]
                fence_len = len(marker)
                continue
            if marker[0] == fence_char and len(marker) >= fence_len and line.strip() == marker:
                fence_char = ""
                fence_len = 0
                continue
        if not fence_char:
            out.append(line)
    return "\n".join(out)


def strip_inline_code(line: str) -> str:
    out: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        if line[i] != "`":
            out.append(line[i])
            i += 1
            continue
        j = i
        while j < n and line[j] == "`":
            j += 1
        ticks = j - i
        k = j
        closed = -1
        while k < n:
            if line[k] == "`":
                m = k
                while m < n and line[m] == "`":
                    m += 1
                if m - k == ticks:
                    closed = m
                    break
                k = m
            else:
                k += 1
        if closed != -1:
            out.append("\n" * line[i:closed].count("\n"))
            i = closed
        else:
            out.append(line[i:j])
            i = j
    return "".join(out)


def strip_inline_code_paragraphs(body: str) -> str:
    parts = re.split(r"(\r?\n[ \t]*\r?\n)", body)
    return "".join(
        part if idx % 2 == 1 else strip_inline_code(part)
        for idx, part in enumerate(parts)
    )


def github_slug(heading: str) -> str:
    cleaned = re.sub(r"[`*_~]", "", heading)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cleaned)
    cleaned = cleaned.strip().lower()
    out: list[str] = []
    for ch in cleaned:
        if ch in (" ", "\t"):
            out.append("-")
        elif ch == "-":
            out.append("-")
        else:
            cat = unicodedata.category(ch)
            if cat.startswith(("L", "N")) or ch == "_":
                out.append(ch)
    return "".join(out)


def collect_headings(md_path: Path, cache: dict[Path, set[str]]) -> set[str]:
    if md_path in cache:
        return cache[md_path]
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    body = strip_fenced_blocks(md_path.read_text(encoding="utf-8"))
    for line in body.splitlines():
        m = HEADING_RE.match(line)
        if not m:
            continue
        base = github_slug(m.group(1))
        if not base:
            continue
        idx = counts.get(base, 0)
        counts[base] = idx + 1
        slugs.add(base if idx == 0 else f"{base}-{idx}")
    cache[md_path] = slugs
    return slugs


def parse_simple_frontmatter(fm_text: str, rel: Path, errors: list[str]) -> dict[str, str]:
    lines = fm_text.splitlines()
    data: dict[str, str] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not m:
            errors.append(
                f"{rel}: invalid YAML frontmatter line '{line}' | Fix: use flat 'key: value' YAML frontmatter pairs"
            )
            i += 1
            continue
        key, rest = m.group(1), m.group(2).strip()
        if key in data:
            errors.append(
                f"{rel}: duplicate YAML frontmatter key '{key}' | Fix: remove duplicate '{key}' key in frontmatter"
            )
        if rest and not rest.startswith(("'", '"')) and " #" in rest:
            rest = rest.split(" #", 1)[0].strip()
        if rest.startswith("#"):
            rest = ""
        if rest in (">", "|", ">-", "|-"):
            block_lines: list[str] = []
            i += 1
            while i < len(lines):
                bline = lines[i]
                if not bline.strip():
                    block_lines.append("")
                    i += 1
                    continue
                if bline.startswith((" ", "\t")):
                    block_lines.append(bline.strip())
                    i += 1
                else:
                    break
            data[key] = " ".join(x for x in block_lines if x).strip()
            continue
        if rest.startswith(("{", "[")):
            errors.append(
                f"{rel}: unsupported or unterminated YAML flow collection for '{key}' (flat scalar required) | Fix: replace flow collection with a plain scalar or '>'/'|' block scalar"
            )
            data[key] = ""
            i += 1
            continue
        if (rest.startswith('"') and not rest.endswith('"')) or (
            rest.startswith("'") and not rest.endswith("'")
        ):
            errors.append(
                f"{rel}: unterminated YAML value for '{key}' | Fix: close the matching quote for '{key}' in frontmatter"
            )
            data[key] = ""
            i += 1
            continue
        if (rest.startswith('"') and rest.endswith('"')) or (
            rest.startswith("'") and rest.endswith("'")
        ):
            rest = rest[1:-1].strip()
        data[key] = rest
        i += 1
    return data


def check_skills_frontmatter(expected_version: str, errors: list[str], root: Path = ROOT) -> int:
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return 0
    checked = 0
    for subdir in sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith(".")):
        skill_md = subdir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(
                f"skills/{subdir.name}: missing required SKILL.md | Fix: add skills/{subdir.name}/SKILL.md or remove the empty skill directory"
            )
            continue
        checked += 1
        rel = skill_md.relative_to(root)
        content = skill_md.read_text(encoding="utf-8")
        if not content.startswith("---\n"):
            errors.append(
                f"{rel}: missing opening YAML frontmatter '---' | Fix: start {rel} with a '---' YAML frontmatter block"
            )
            continue
        parts = content[4:].split("\n---\n", 1)
        if len(parts) < 2:
            errors.append(
                f"{rel}: missing closing YAML frontmatter '---' | Fix: close YAML frontmatter with a '---' line in {rel}"
            )
            continue
        data = parse_simple_frontmatter(parts[0], rel, errors)
        name_val = data.get("name", "")
        ver_val = data.get("version", "")
        desc_val = data.get("description", "")
        if not name_val:
            errors.append(
                f"{rel}: frontmatter 'name' must be non-empty | Fix: set 'name: {subdir.name}' in {rel} frontmatter"
            )
        elif name_val != subdir.name:
            errors.append(
                f"{rel}: frontmatter name '{name_val}' does not match directory '{subdir.name}' | Fix: set 'name: {subdir.name}' in {rel} frontmatter"
            )
        if not ver_val:
            errors.append(
                f"{rel}: frontmatter missing 'version' | Fix: set 'version: {expected_version or 'X.Y.Z'}' in {rel} frontmatter"
            )
        elif expected_version and ver_val != expected_version:
            errors.append(
                f"{rel}: frontmatter version '{ver_val}' does not match root VERSION '{expected_version}' | Fix: update version in {rel} to '{expected_version}'"
            )
        if not desc_val:
            errors.append(
                f"{rel}: frontmatter 'description' must be non-empty | Fix: add a non-empty 'description' in {rel} frontmatter"
            )
        size = skill_md.stat().st_size
        if size > MAX_SKILL_BYTES:
            errors.append(
                f"{rel}: size {size} bytes exceeds Aperture budget ({MAX_SKILL_BYTES} bytes) | Fix: move rationale/cold-path protocols to references/ or run net-LOC<0 GC to keep the skill prompt focused"
            )
    return checked


def clean_link_target(raw: str) -> str:
    target = raw.strip()
    if target.startswith("<") and ">" in target:
        return target[1 : target.index(">")].strip()
    m = re.match(r'^(\S+)\s+(?:"[^"]*"|\'[^\']*\')\s*$', target)
    if m:
        return m.group(1)
    return target


def validate_target(
    md_file: Path,
    rel: Path,
    raw_target: str,
    heading_cache: dict[Path, set[str]],
    errors: list[str],
    root: Path = ROOT,
) -> None:
    target = clean_link_target(raw_target)
    if (
        not target
        or target.startswith(("http://", "https://", "mailto:"))
        or "<" in target
        or ">" in target
    ):
        return
    if target.startswith("#"):
        frag = unquote(target[1:]).strip().lower()
        if frag and frag not in collect_headings(md_file, heading_cache):
            errors.append(
                f"{rel}: broken heading anchor '{target}' | Fix: update anchor '{target}' in {rel} to match an existing heading"
            )
        return
    path_part, sep, frag = target.partition("#")
    decoded_path = unquote(path_part)
    decoded_frag = unquote(frag)
    resolved = (md_file.parent / decoded_path).resolve()
    if not resolved.exists():
        errors.append(
            f"{rel}: broken relative link '{raw_target}' | Fix: fix path '{raw_target}' in {rel} or restore the missing target file"
        )
        return
    # Enforce self-containment for standalone skill packages:
    # Any file under `skills/<skill>/` must not link outside `skills/<skill>/`.
    if len(rel.parts) >= 2 and rel.parts[0] == "skills":
        skill_root = (root / "skills" / rel.parts[1]).resolve()
        if not resolved.is_relative_to(skill_root):
            errors.append(
                f"{rel}: link '{raw_target}' escapes standalone skill boundary 'skills/{rel.parts[1]}/' | Fix: move referenced content inside skills/{rel.parts[1]}/ or reference by skill name"
            )
            return
    if sep and decoded_frag and resolved.is_file() and resolved.suffix.lower() == ".md":
        if decoded_frag.lower() not in collect_headings(resolved, heading_cache):
            errors.append(
                f"{rel}: broken target anchor '{raw_target}' | Fix: update anchor '#{decoded_frag}' in {rel} to match a heading in {decoded_path}"
            )


def git_tracked_files(root: Path = ROOT) -> list[Path]:
    res = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        capture_output=True,
        check=True,
    )
    return [root / p.decode("utf-8") for p in res.stdout.split(b"\x00") if p]


def git_candidate_files(root: Path = ROOT) -> list[Path]:
    res = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        capture_output=True,
        check=True,
    )
    seen: set[Path] = set()
    out: list[Path] = []
    for raw in res.stdout.split(b"\x00"):
        if not raw:
            continue
        p = root / raw.decode("utf-8")
        if p not in seen:
            seen.add(p)
            out.append(p)
    return sorted(out)


def check_markdown_and_templates(candidates: list[Path], errors: list[str], root: Path = ROOT) -> int:
    checked = 0
    heading_cache: dict[Path, set[str]] = {}
    for md_file in candidates:
        if not md_file.is_file() or md_file.suffix.lower() != ".md":
            continue
        rel = md_file.relative_to(root)
        if md_file.name.endswith(".template.md"):
            if len(rel.parts) < 4 or rel.parts[0] != "skills" or rel.parts[2] != "assets":
                errors.append(
                    f"{rel}: template file must reside under skills/<skill>/assets/ | Fix: move {rel} under skills/<skill>/assets/"
                )
            continue
        if (
            len(rel.parts) >= 3
            and rel.parts[0] == "skills"
            and rel.parts[2] == "assets"
            and md_file.name in FORBIDDEN_ASSET_NAMES
        ):
            errors.append(
                f"{rel}: forbidden filename {md_file.name} inside skill assets (use *.template.md) | Fix: rename {rel} to *.template.md"
            )
        checked += 1
        body = strip_fenced_blocks(md_file.read_text(encoding="utf-8"))
        body_no_code = strip_inline_code_paragraphs(body)
        for m in INLINE_LINK_RE.finditer(body_no_code):
            validate_target(md_file, rel, m.group(1), heading_cache, errors, root=root)
        for line in body_no_code.splitlines():
            rm = REF_DEF_RE.match(line)
            if rm:
                validate_target(md_file, rel, rm.group(2), heading_cache, errors, root=root)
    return checked


def _has_unmatched_outer_quote(val: str) -> bool:
    if not val or val[0] not in ('"', "'"):
        return False
    quote = val[0]
    i = 1
    while i < len(val):
        ch = val[i]
        if quote == '"' and ch == "\\" and i + 1 < len(val):
            i += 2
            continue
        if ch == quote:
            if quote == "'" and i + 1 < len(val) and val[i + 1] == "'":
                i += 2
                continue
            rest = val[i + 1 :].strip()
            return bool(rest and not rest.startswith("#"))
        i += 1
    return True


def check_asset_templates(candidates: list[Path], errors: list[str], root: Path = ROOT) -> None:
    for path in candidates:
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if len(rel.parts) < 4 or rel.parts[0] != "skills" or rel.parts[2] != "assets":
            continue
        suffix = path.suffix.lower()
        if suffix == ".json":
            try:
                decoded = json.loads(path.read_text(encoding="utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                errors.append(
                    f"{rel}: invalid JSON template ({exc}) | Fix: fix JSON syntax in {rel}"
                )
                continue
            if not isinstance(decoded, (dict, list)):
                errors.append(
                    f"{rel}: JSON template must decode to an object or array | Fix: wrap {rel} top-level value in {{...}} or [...]"
                )
        elif suffix in (".yml", ".yaml"):
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError as exc:
                errors.append(
                    f"{rel}: invalid UTF-8 YAML template ({exc}) | Fix: re-encode {rel} as valid UTF-8"
                )
                continue
            if not text.strip():
                errors.append(
                    f"{rel}: empty YAML template | Fix: populate {rel} with valid YAML or delete it"
                )
                continue
            block_indent: int | None = None
            for lineno, line in enumerate(text.splitlines(), 1):
                if re.match(r"^ *\t", line):
                    errors.append(
                        f"{rel}:{lineno}: tab indentation is forbidden in YAML | Fix: replace leading tabs with spaces in {rel}:{lineno}"
                    )
                    continue
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                indent = len(line) - len(line.lstrip(" "))
                if block_indent is not None:
                    if indent > block_indent:
                        continue
                    block_indent = None
                m = re.match(r"^ *(?:-\s+)?[A-Za-z0-9_.-]+:\s*(.*)$", line)
                if not m:
                    continue
                rest = m.group(1).strip()
                if rest in ("|", ">", "|-", ">-", "|+", ">+"):
                    block_indent = indent
                    continue
                if _has_unmatched_outer_quote(rest):
                    errors.append(
                        f"{rel}:{lineno}: unmatched outer quote in YAML value | Fix: close the matching quote in {rel}:{lineno}"
                    )


def check_skill_routing_and_eval_coverage(errors: list[str], root: Path = ROOT) -> None:
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return
    skill_names = sorted(
        p.name
        for p in skills_dir.iterdir()
        if p.is_dir() and not p.name.startswith(".") and (p / "SKILL.md").is_file()
    )
    if not skill_names:
        return

    agents_md = root / "AGENTS.md"
    if not agents_md.is_file():
        errors.append(
            "AGENTS.md: missing root AGENTS.md routing file | Fix: create AGENTS.md linking each skills/<name>/SKILL.md"
        )
    else:
        agents_text = agents_md.read_text(encoding="utf-8")
        for name in skill_names:
            target = f"skills/{name}/SKILL.md"
            if target not in agents_text:
                errors.append(
                    f"AGENTS.md: missing routing entry for '{name}' | Fix: add a routing entry linking {target} in AGENTS.md"
                )

    scenarios_file = root / "evals" / "scenarios.toml"
    if not scenarios_file.is_file():
        errors.append(
            "evals/scenarios.toml: missing replay scenarios file | Fix: create evals/scenarios.toml covering each skill"
        )
        return
    try:
        scenarios_data = tomllib.loads(scenarios_file.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        errors.append(
            f"evals/scenarios.toml: invalid TOML ({exc}) | Fix: fix TOML syntax in evals/scenarios.toml"
        )
        return
    covered: set[str] = set()
    for s in scenarios_data.get("scenario", []):
        if isinstance(s, dict):
            covered.update(str(sk) for sk in s.get("skills", []))
    for name in skill_names:
        if name not in covered:
            errors.append(
                f"evals/scenarios.toml: skill '{name}' has no replay scenario coverage | Fix: add at least one fidelity replay scenario referencing skills = [\"{name}\"] in evals/scenarios.toml"
            )


def check_hygiene(tracked: list[Path], errors: list[str], root: Path = ROOT) -> None:
    for path in tracked:
        rel = path.relative_to(root)
        if path.name == ".DS_Store" or "_backup" in path.name or "_old" in path.name:
            errors.append(
                f"{rel}: forbidden hygiene artifact tracked by git | Fix: run 'git rm {rel}' and remove local junk artifacts"
            )
    untracked = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--others", "--exclude-standard", "-z"],
        capture_output=True,
        check=True,
    )
    for raw in untracked.stdout.split(b"\x00"):
        if not raw:
            continue
        rel_str = raw.decode("utf-8")
        name = Path(rel_str).name
        if name == ".DS_Store" or "_backup" in name or "_old" in name:
            errors.append(
                f"{rel_str}: forbidden untracked hygiene artifact in working tree | Fix: delete {rel_str} from the working tree"
            )


def verify_repo(root: Path = ROOT) -> tuple[str, int, int, list[str]]:
    errors: list[str] = []
    root_version = read_root_version(errors, root=root)
    tracked = git_tracked_files(root=root)
    candidates = git_candidate_files(root=root)
    skill_count = check_skills_frontmatter(root_version, errors, root=root)
    md_count = check_markdown_and_templates(candidates, errors, root=root)
    check_asset_templates(candidates, errors, root=root)
    check_skill_routing_and_eval_coverage(errors, root=root)
    check_hygiene(tracked, errors, root=root)
    return root_version, skill_count, md_count, errors


def main() -> int:
    root_version, skill_count, md_count, errors = verify_repo(ROOT)

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1

    print(
        f"OK: v{root_version} — {skill_count} self-contained skills and {md_count} markdown files passed guard checks."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
