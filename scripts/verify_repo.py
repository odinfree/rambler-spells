#!/usr/bin/env python3
"""Offline hygiene & self-verification suite for odinfree/rambler-spells (v2.0).

Checks:
1. All 4 expected spell directories and SKILL.md files exist, with valid YAML
   frontmatter (name, description), unique names, balanced fences, and a
   Quick-Cast section.
2. All relative Markdown links resolve to existing files in the repository.
3. Zero __pycache__ directories or *.pyc/*.pyo files anywhere in the tree.
4. All text files are pure ASCII, contain zero AI attribution lines, zero
   secrets/PII, zero private hostnames, and zero /Users/ or /home/ paths.
5. Git history has zero AI attribution and only *@users.noreply.github.com emails.
6. All 4 executable engines pass selftest under `python3 -I -B`, stdin=DEVNULL,
   timeout=30.
7. Specificity check: brief_lint.py passes our own QUICK_CAST.md and 4 SKILL.md docs.
"""

from __future__ import annotations

import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

EXPECTED_SPELLS = [
    "spells/01-floor-and-burn/SKILL.md",
    "spells/02-refute-not-review/SKILL.md",
    "spells/03-mission-command-fleet/SKILL.md",
    "spells/04-fruit-of-the-loop/SKILL.md",
]

REQUIRED_DOCS = [
    "README.md",
    "RANKING.md",
    "QUICK_CAST.md",
    "FIELD_NOTES.md",
    "LICENSE",
]

ENGINE_SCRIPTS = [
    "scripts/floor_ledger.py",
    "scripts/refute_gate.py",
    "scripts/live_gate.py",
    "scripts/brief_lint.py",
]

IGNORED_DIRS = {".git", ".lab-runs"}

# Split prefixes so this verifier does not self-match literal signatures.
SECRET_PATTERNS = [
    ("groq_key", re.compile(r"\b" + "gsk" + r"_[A-Za-z0-9]{20,}")),
    ("openai_or_anthropic_key", re.compile(r"\b" + "sk" + r"-[A-Za-z0-9_-]{20,}")),
    ("elicit_key", re.compile(r"\b" + "elk" + r"_live_[A-Za-z0-9_-]{16,}")),
    ("runpod_key", re.compile(r"\b" + "rpa" + r"_[A-Za-z0-9]{20,}")),
    ("yukon_key", re.compile(r"\b" + "ykn" + r"_[A-Za-z0-9]{20,}")),
    ("generic_apikey", re.compile(r"\b" + "apikey" + r"[-_][A-Za-z0-9_]{20,}", re.I)),
    ("starkscan_key", re.compile(r"\b" + "mzk" + r"_live_[A-Za-z0-9_]{16,}")),
    ("privy_secret", re.compile(r"\b" + "privy" + r"_app_secret_[A-Za-z0-9]{16,}")),
    ("context7_key", re.compile(r"\b" + "ctx7sk" + r"-[A-Za-z0-9-]{16,}")),
    ("mistral_key", re.compile(r"\b" + "mstrl" + r"_[A-Za-z0-9_]{16,}")),
    ("granola_key", re.compile(r"\b" + "grn" + r"_[A-Za-z0-9_]{20,}")),
    ("firecrawl_key", re.compile(r"\b" + "fc" + r"-[0-9a-f]{24,}")),
    ("hex_address_or_privkey", re.compile(r"\b0x[0-9a-fA-F]{40,}\b")),
    ("swiss_ahv", re.compile(r"\b756\.\d{4}\.\d{4}\.\d{2}\b")),
    ("polymarket_key", re.compile(r"\b" + "pmp" + r"_live_[A-Za-z0-9_]{16,}")),
    ("github_classic_pat", re.compile(r"\b" + "ghp" + r"_[A-Za-z0-9]{30,}")),
    ("github_fine_pat", re.compile(r"\b" + "github_pat" + r"_[A-Za-z0-9_]{22,}")),
    ("aws_access_key", re.compile(r"\b" + "AKIA" + r"[0-9A-Z]{16}\b")),
    ("hf_token", re.compile(r"\b" + "hf" + r"_[A-Za-z0-9]{30,}")),
    ("anthropic_key", re.compile(r"\b" + "sk-ant" + r"-[A-Za-z0-9_-]{20,}")),
]

PRIVATE_HOSTS_RE = re.compile(
    r"\b(" + "|".join(["iron" + "pillar", "anti" + "kythera", "urani" + "borg", "lycur" + "gus", "centu" + "rion", "salo" + "mon", "ka" + "ri"]) + r")\b",
    re.I,
)

ABS_PATH_RE = re.compile(r"(?:/" + r"Users/[A-Za-z0-9._-]+|/" + r"home/[A-Za-z0-9._-]+)")

AI_ATTRIB_PATTERNS = [
    re.compile(r"^\s*co-authored-by\s*:", re.I | re.M),
    re.compile(r"generated with\s+(claude|codex|gemini|chatgpt|copilot|cursor)", re.I),
]

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def iter_repo_files() -> list[pathlib.Path]:
    files: list[pathlib.Path] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = set(path.relative_to(ROOT).parts)
        if rel_parts & IGNORED_DIRS:
            continue
        files.append(path)
    return files


def check_no_pycache(errors: list[str]) -> None:
    for path in sorted(ROOT.rglob("*")):
        rel_parts = set(path.relative_to(ROOT).parts)
        if rel_parts & IGNORED_DIRS:
            continue
        if path.name == "__pycache__" or path.suffix in (".pyc", ".pyo"):
            errors.append(f"CACHE_ARTIFACT: {path.relative_to(ROOT)}")


def parse_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}
    block = text[4:end]
    data: dict[str, str] = {}
    for line in block.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        data[k.strip()] = v.strip()
    return data


def check_spells(errors: list[str]) -> list[str]:
    seen_names: set[str] = set()
    checked: list[str] = []
    for rel in EXPECTED_SPELLS:
        p = ROOT / rel
        if not p.is_file():
            errors.append(f"MISSING_SPELL: {rel}")
            continue
        text = p.read_text(encoding="utf-8")
        fm = parse_frontmatter(text)
        name = fm.get("name", "")
        desc = fm.get("description", "")
        if not name:
            errors.append(f"MISSING_FRONTMATTER_NAME: {rel}")
        elif not name.startswith("rambler-"):
            errors.append(f"BAD_SPELL_NAME_PREFIX: {name} in {rel} (expected rambler-*)")
        elif name in seen_names:
            errors.append(f"DUPLICATE_SPELL_NAME: {name} in {rel}")
        else:
            seen_names.add(name)
        if not desc or len(desc) < 20:
            errors.append(f"MISSING_OR_SHORT_DESCRIPTION: {rel}")
        if "## Quick-Cast Invocation" not in text:
            errors.append(f"MISSING_QUICK_CAST_SECTION: {rel}")
        fence_count = sum(1 for line in text.splitlines() if line.strip().startswith("```"))
        if fence_count % 2 != 0:
            errors.append(f"UNBALANCED_CODE_FENCE: {rel} ({fence_count} fences)")
        checked.append(name)
    return checked


def check_required_docs(errors: list[str]) -> None:
    for rel in REQUIRED_DOCS:
        if not (ROOT / rel).is_file():
            errors.append(f"MISSING_DOC: {rel}")


def check_links(errors: list[str]) -> int:
    count = 0
    md_files = [
        ROOT / r
        for r in REQUIRED_DOCS + EXPECTED_SPELLS
        if r.endswith(".md") and (ROOT / r).is_file()
    ]
    for md in md_files:
        text = md.read_text(encoding="utf-8")
        for match in LINK_RE.finditer(text):
            target = match.group(1).strip()
            if (
                not target
                or target.startswith("#")
                or target.startswith("http://")
                or target.startswith("https://")
                or target.startswith("mailto:")
            ):
                continue
            path_part = target.split("#", 1)[0]
            resolved = (md.parent / path_part).resolve()
            count += 1
            if not resolved.exists():
                errors.append(f"BROKEN_LINK: {md.relative_to(ROOT)} -> {target}")
    return count


def check_ascii_attrib_and_secrets(errors: list[str]) -> int:
    files = iter_repo_files()
    self_set = {
        (ROOT / "scripts/verify_repo.py").resolve(),
        (ROOT / "scripts/refute_gate.py").resolve(),
    }
    for p in files:
        if p.name == "__pycache__" or p.suffix in (".pyc", ".pyo"):
            continue
        raw = p.read_bytes()
        rel = p.relative_to(ROOT)
        try:
            text = raw.decode("ascii")
        except UnicodeDecodeError as exc:
            errors.append(f"NON_ASCII: {rel} at byte {exc.start}")
            continue
        for pat in AI_ATTRIB_PATTERNS:
            if pat.search(text):
                errors.append(f"AI_ATTRIBUTION: {rel} matched {pat.pattern!r}")
        if p.resolve() == pathlib.Path(__file__).resolve():
            continue
        if PRIVATE_HOSTS_RE.search(text):
            m = PRIVATE_HOSTS_RE.search(text)
            if not (rel.name == "README.md" and "Uraniborg Lab" in text and m.group(0).lower() == "uraniborg"):
                errors.append(f"PRIVATE_HOST_LEAK: {rel} matched '{m.group(0)}'")
        if p.resolve() not in self_set and ABS_PATH_RE.search(text):
            errors.append(f"ABS_PATH_LEAK: {rel}")
        if p.resolve() in self_set:
            continue
        for label, pat in SECRET_PATTERNS:
            if pat.search(text):
                errors.append(f"SECRET_OR_PII_HIT ({label}): {rel}")
    return len(files)


def check_git_history(errors: list[str]) -> None:
    if not (ROOT / ".git").exists():
        return
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "log", "-n", "30", "--format=%ae%n%ce%n%B%n---END---"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if proc.returncode != 0:
        errors.append("GIT_LOG_FAILED")
        return
    for pat in AI_ATTRIB_PATTERNS:
        if pat.search(proc.stdout):
            errors.append(f"GIT_COMMIT_AI_ATTRIBUTION: matched {pat.pattern!r}")
    emails = set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", proc.stdout))
    bad_emails = sorted(e for e in emails if not e.endswith("@users.noreply.github.com"))
    if bad_emails:
        errors.append(f"GIT_NON_NOREPLY_EMAIL: {bad_emails}")


def check_tool_selftests(errors: list[str]) -> None:
    for rel in ENGINE_SCRIPTS:
        p = ROOT / rel
        if not p.is_file():
            errors.append(f"MISSING_TOOL: {rel}")
            continue
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(p), "selftest"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if proc.returncode != 0:
            errors.append(
                f"TOOL_SELFTEST_FAILED: {rel} ({proc.stdout.strip()} {proc.stderr.strip()})"
            )


def check_brief_lint_specificity(errors: list[str]) -> None:
    bl = ROOT / "scripts/brief_lint.py"
    targets = [str(ROOT / r) for r in ["QUICK_CAST.md"] + EXPECTED_SPELLS if (ROOT / r).is_file()]
    proc = subprocess.run(
        [sys.executable, "-I", "-B", str(bl), "check", "--strict-ascii", *targets],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if proc.returncode != 0:
        errors.append(
            f"BRIEF_LINT_SPECIFICITY_FAILED: {proc.stdout.strip()} {proc.stderr.strip()}"
        )


def main() -> int:
    errors: list[str] = []
    check_no_pycache(errors)
    check_required_docs(errors)
    spell_names = check_spells(errors)
    link_count = check_links(errors)
    file_count = check_ascii_attrib_and_secrets(errors)
    check_git_history(errors)
    check_tool_selftests(errors)
    check_brief_lint_specificity(errors)

    if errors:
        print("FAIL: rambler-spells verification failed:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print(
        "PASS: rambler-spells v2.0 verified cleanly "
        f"({len(spell_names)} spells: {', '.join(spell_names)}; "
        f"{len(ENGINE_SCRIPTS)} engines selftested under -I -B; "
        f"{link_count} relative links OK; "
        f"{file_count} ASCII/hygiene/secret-scanned files OK)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
