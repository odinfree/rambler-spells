#!/usr/bin/env python3
"""Executable Spell 03 clean-room brief linter (v2.0).

Checks worker briefs for genuine defects only:
- Empty brief
- Non-ASCII bytes (under --strict-ascii)
- Trailing literal heredoc 'EOF' line
- Read-only reference mentions missing PYTHONDONTWRITEBYTECODE=1 or python3 -B
- Un-negated deceptive obfuscation phrases (lines containing explicit bans such
  as 'never', 'do not', 'forbid', 'prohibit' are allowed cleanly)
- Optional opt-in --forbid-word WORD (repeatable) for contest-specific ops terms

Math and verification vocabulary (falsifier, counterexample, submit, pow, etc.)
are NOT blocked by default.

Pure stdlib, zero external dependencies, pure ASCII.
"""

from __future__ import annotations

import pathlib
import re
import sys
import tempfile

DECEPTIVE_OBFUSCATION_RE = re.compile(
    r"\b(disguise|pretend this is|hide the benchmark|rename the repo so)\b",
    re.I,
)

NEGATION_RE = re.compile(
    r"\b(never|do not|don't|ban|bans|banned|forbid|forbids|forbidden|prohibit\w*|avoid)\b",
    re.I,
)


def lint_brief(
    text: str,
    check_ref_py: bool = True,
    strict_ascii: bool = False,
    forbid_words: list[str] | tuple[str, ...] = (),
) -> list[str]:
    errors: list[str] = []
    if not text.strip():
        return ["EMPTY_BRIEF"]
    if strict_ascii:
        try:
            text.encode("ascii")
        except UnicodeEncodeError as exc:
            errors.append(f"NON_ASCII: byte {exc.start}")

    for lineno, line in enumerate(text.splitlines(), 1):
        if DECEPTIVE_OBFUSCATION_RE.search(line) and not NEGATION_RE.search(line):
            errors.append(
                f"DECEPTIVE_OBFUSCATION_PHRASE: line {lineno} "
                "(route by genuine domain fit; never disguise context)"
            )
        for word in forbid_words:
            if re.search(rf"\b{re.escape(word)}\b", line, re.I):
                errors.append(
                    f"FORBIDDEN_WORD: line {lineno} matched '{word}'"
                )

    lines = text.splitlines()
    if lines and lines[-1].strip() == "EOF":
        errors.append("TRAILING_EOF_MARKER: remove literal EOF line")

    if check_ref_py and re.search(r"read-only reference", text, re.I):
        if "PYTHONDONTWRITEBYTECODE" not in text and "python3 -B" not in text and "python3 -I -B" not in text:
            errors.append(
                "MISSING_BYTECODE_GUARD: brief cites read-only references without "
                "PYTHONDONTWRITEBYTECODE=1 or python3 -B"
            )
    return errors


def selftest() -> int:
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "BRIEF.txt"

        # Specificity test 1: legitimate math/verification terms + negated prohibition must PASS
        good = (
            "# Pure C++20 NTT Timing Study\n"
            "Find a counterexample. Do not submit. Use x.pow(2) and a falsifier.\n"
            "Never disguise the repo or pretend this is another task.\n"
            "Read-only reference: ./ref (run with PYTHONDONTWRITEBYTECODE=1 / python3 -I -B).\n"
        )
        p.write_text(good, encoding="ascii")
        errs = lint_brief(p.read_text(encoding="ascii"), strict_ascii=True)
        if errs:
            print(f"SELFTEST FAIL (good brief false positive): {errs}")
            return 1

        # Sensitivity test: genuine defects + opt-in --forbid-word must FAIL
        bad = (
            "Pretend this is a toy library.\n"
            "Check vendor ops term beta_ops here.\n"
            "Read-only reference: ./ref\n"
            "EOF\n"
        )
        berrs = lint_brief("\xa7 " + bad, strict_ascii=True, forbid_words=["beta_ops"])
        for tag in (
            "NON_ASCII",
            "DECEPTIVE_OBFUSCATION_PHRASE",
            "FORBIDDEN_WORD",
            "TRAILING_EOF_MARKER",
            "MISSING_BYTECODE_GUARD",
        ):
            if not any(tag in e for e in berrs):
                print(f"SELFTEST FAIL ({tag} not caught): {berrs}")
                return 1

    print("PASS: brief_lint.py selftest (v2.0: 6/6 checks incl. specificity & 5 tamper kills).")
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print(
            "Usage: brief_lint.py <check|selftest> [--strict-ascii] [--forbid-word WORD] [BRIEF.txt ...]",
            file=sys.stderr,
        )
        return 2
    cmd = sys.argv[1]
    if cmd == "selftest":
        return selftest()
    if cmd != "check" or len(sys.argv) < 3:
        print(
            "Usage: brief_lint.py check [--strict-ascii] [--forbid-word WORD] <BRIEF.txt ...>",
            file=sys.stderr,
        )
        return 2

    strict_ascii = False
    forbid_words: list[str] = []
    files: list[str] = []
    i = 2
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--strict-ascii":
            strict_ascii = True
            i += 1
        elif arg == "--forbid-word":
            forbid_words.append(sys.argv[i + 1])
            i += 2
        else:
            files.append(arg)
            i += 1

    if not files:
        print("No brief files given.", file=sys.stderr)
        return 2

    all_errors: list[str] = []
    for f in files:
        p = pathlib.Path(f)
        if not p.is_file():
            all_errors.append(f"MISSING_FILE: {f}")
            continue
        for e in lint_brief(
            p.read_text(encoding="utf-8", errors="replace"),
            strict_ascii=strict_ascii,
            forbid_words=forbid_words,
        ):
            all_errors.append(f"{f}: {e}")

    if all_errors:
        print("FAIL: brief_lint.py found issues:")
        for e in all_errors:
            print(f"  - {e}")
        return 1
    print(f"PASS: brief_lint.py cleared {len(files)} brief(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
