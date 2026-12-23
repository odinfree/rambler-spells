#!/usr/bin/env python3
"""Executable Spell 02 pre-submit & composition gate.

Checks candidate directories for common remote-preflight killers:
- __pycache__ / *.pyc artifacts
- Non-ASCII text files
- AI attribution lines
- Accidental secrets / tokens
- Total and per-file byte caps
- submission.json experiments[*].input_schema missing "required" when
  additionalProperties is false
- Optional Verification Scope Ledger (--ledger scope.json) enforcing valid
  statuses and all 5 hostile axes (including chained_end_to_end,
  call_inclusive_billing, and conservative reserve >= 10x uncertainty).

Pure stdlib, zero external dependencies, pure ASCII.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
import tempfile

VALID_STATUSES = {
    "LIVE_ACCEPTED",
    "STAGED_AUDITED",
    "LOCAL_MEASURED",
    "MODELLED",
    "SUSPENDED",
    "KILLED",
}

REQUIRED_AXES = [
    "math_perturbation",
    "corner_degeneracy",
    "shortcut_stub_bypass",
    "hash_spec_envelope",
    "chained_end_to_end",
]

SECRET_PATTERNS = [
    ("groq_key", re.compile(r"\b" + "gsk" + r"_[A-Za-z0-9]{20,}")),
    ("openai_or_anthropic_key", re.compile(r"\b" + "sk" + r"-[A-Za-z0-9_-]{20,}")),
    ("anthropic_key", re.compile(r"\b" + "sk-ant" + r"-[A-Za-z0-9_-]{20,}")),
    ("github_classic_pat", re.compile(r"\b" + "ghp" + r"_[A-Za-z0-9]{30,}")),
    ("github_fine_pat", re.compile(r"\b" + "github_pat" + r"_[A-Za-z0-9_]{22,}")),
    ("aws_access_key", re.compile(r"\b" + "AKIA" + r"[0-9A-Z]{16}\b")),
    ("hf_token", re.compile(r"\b" + "hf" + r"_[A-Za-z0-9]{30,}")),
    ("elicit_key", re.compile(r"\b" + "elk" + r"_live_[A-Za-z0-9_-]{16,}")),
    ("runpod_key", re.compile(r"\b" + "rpa" + r"_[A-Za-z0-9]{20,}")),
    ("yukon_key", re.compile(r"\b" + "ykn" + r"_[A-Za-z0-9]{20,}")),
]

AI_ATTRIB_PATTERNS = [
    re.compile(r"^\s*co-authored-by\s*:", re.I | re.M),
    re.compile(r"generated with\s+(claude|codex|gemini|chatgpt|copilot|cursor)", re.I),
]


def check_candidate(
    cand: pathlib.Path,
    max_bytes: int = 1_048_576,
    max_file_bytes: int = 65_536,
    ledger_path: pathlib.Path | None = None,
) -> list[str]:
    errors: list[str] = []
    if not cand.is_dir():
        return [f"NOT_A_DIR: {cand}"]

    total_bytes = 0
    for p in sorted(cand.rglob("*")):
        rel = p.relative_to(cand)
        if p.name == "__pycache__" or p.suffix == ".pyc":
            errors.append(f"CACHE_ARTIFACT: {rel}")
            continue
        if not p.is_file():
            continue
        size = p.stat().st_size
        total_bytes += size
        if size > max_file_bytes:
            errors.append(f"FILE_TOO_LARGE: {rel} ({size} > {max_file_bytes})")
        raw = p.read_bytes()
        try:
            text = raw.decode("ascii")
        except UnicodeDecodeError as exc:
            errors.append(f"NON_ASCII: {rel} at byte {exc.start}")
            continue
        for pat in AI_ATTRIB_PATTERNS:
            if pat.search(text):
                errors.append(f"AI_ATTRIBUTION: {rel}")
        for label, pat in SECRET_PATTERNS:
            if pat.search(text):
                errors.append(f"SECRET_HIT ({label}): {rel}")

    if total_bytes > max_bytes:
        errors.append(f"ARCHIVE_TOO_LARGE: {total_bytes} > {max_bytes}")

    sub_json = cand / "submission.json"
    if sub_json.is_file():
        try:
            data = json.loads(sub_json.read_text(encoding="ascii"))
        except Exception as exc:
            errors.append(f"INVALID_SUBMISSION_JSON: {exc}")
        else:
            for i, exp in enumerate(data.get("experiments") or []):
                schema = exp.get("input_schema")
                if isinstance(schema, dict):
                    if schema.get("additionalProperties") is False and "required" not in schema:
                        errors.append(
                            f"SCHEMA_MISSING_REQUIRED: experiments[{i}].input_schema "
                            "has additionalProperties=false without required"
                        )

    if ledger_path is not None:
        errors.extend(check_ledger(json.loads(ledger_path.read_text(encoding="ascii"))))

    return errors


def check_ledger(ledger: dict) -> list[str]:
    errors: list[str] = []
    claims = ledger.get("claims")
    if not isinstance(claims, list) or not claims:
        errors.append("LEDGER_EMPTY_CLAIMS")
    else:
        for i, c in enumerate(claims):
            st = str(c.get("status", ""))
            if st not in VALID_STATUSES:
                errors.append(f"LEDGER_BAD_STATUS: claims[{i}] status='{st}'")
            if st == "LIVE_ACCEPTED" and not c.get("remote_verdict_verified"):
                errors.append(f"LEDGER_PREMATURE_ACCEPT: claims[{i}] lacks remote_verdict_verified=true")

    mutants = ledger.get("hostile_mutants") or {}
    for axis in REQUIRED_AXES:
        entry = mutants.get(axis)
        if not isinstance(entry, dict):
            errors.append(f"MISSING_MUTANT_AXIS: {axis}")
            continue
        if int(entry.get("rc", 0)) == 0:
            errors.append(f"VACUOUS_MUTANT_AXIS: {axis} exited rc=0")

    billing = ledger.get("billing") or {}
    if billing.get("call_inclusive") is not True:
        errors.append("MISSING_CALL_INCLUSIVE_BILLING: billing.call_inclusive must be true")
    if billing.get("delta_subtraction_used") is True:
        errors.append("FORBIDDEN_DELTA_BILLING: billing.delta_subtraction_used must be false")
    reserve_ratio = float(billing.get("reserve_over_uncertainty", 0.0))
    if reserve_ratio < 10.0:
        errors.append(
            f"THIN_RESERVE: reserve_over_uncertainty={reserve_ratio} < 10.0"
        )

    return errors


def selftest() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)

        # Good candidate + ledger
        good = root / "good"
        good.mkdir()
        (good / "submission.json").write_text(
            json.dumps(
                {
                    "experiments": [
                        {
                            "input_schema": {
                                "type": "object",
                                "properties": {"quick": {"type": "boolean"}},
                                "required": ["quick"],
                                "additionalProperties": False,
                            }
                        }
                    ]
                }
            ),
            encoding="ascii",
        )
        good_ledger = root / "good_ledger.json"
        good_ledger.write_text(
            json.dumps(
                {
                    "claims": [{"name": "c", "status": "STAGED_AUDITED"}],
                    "hostile_mutants": {a: {"rc": 1} for a in REQUIRED_AXES},
                    "billing": {
                        "call_inclusive": True,
                        "delta_subtraction_used": False,
                        "reserve_over_uncertainty": 20.0,
                    },
                }
            ),
            encoding="ascii",
        )
        errs = check_candidate(good, ledger_path=good_ledger)
        if errs:
            print(f"SELFTEST FAIL (good): {errs}")
            return 1

        # Tamper 1: missing required in input_schema
        bad1 = root / "bad1"
        bad1.mkdir()
        (bad1 / "submission.json").write_text(
            json.dumps(
                {
                    "experiments": [
                        {
                            "input_schema": {
                                "type": "object",
                                "properties": {"quick": {"type": "boolean"}},
                                "additionalProperties": False,
                            }
                        }
                    ]
                }
            ),
            encoding="ascii",
        )
        if not any("SCHEMA_MISSING_REQUIRED" in e for e in check_candidate(bad1)):
            print("SELFTEST FAIL (SCHEMA_MISSING_REQUIRED not caught)")
            return 1

        # Tamper 2: __pycache__
        bad2 = root / "bad2"
        (bad2 / "__pycache__").mkdir(parents=True)
        if not any("CACHE_ARTIFACT" in e for e in check_candidate(bad2)):
            print("SELFTEST FAIL (CACHE_ARTIFACT not caught)")
            return 1

        # Tamper 3: missing axis 5 + delta billing + premature LIVE_ACCEPTED
        bad_ledger = {
            "claims": [{"name": "c", "status": "LIVE_ACCEPTED", "remote_verdict_verified": False}],
            "hostile_mutants": {a: {"rc": 1} for a in REQUIRED_AXES[:-1]},
            "billing": {"call_inclusive": False, "delta_subtraction_used": True, "reserve_over_uncertainty": 0.1},
        }
        berrs = check_ledger(bad_ledger)
        for tag in (
            "LEDGER_PREMATURE_ACCEPT",
            "MISSING_MUTANT_AXIS",
            "MISSING_CALL_INCLUSIVE_BILLING",
            "FORBIDDEN_DELTA_BILLING",
            "THIN_RESERVE",
        ):
            if not any(tag in e for e in berrs):
                print(f"SELFTEST FAIL ({tag} not caught): {berrs}")
                return 1

    print("PASS: refute_gate.py selftest (4/4 suites, 7/7 tamper checks).")
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print(
            "Usage: refute_gate.py <check|selftest> [candidate_dir] [--max-bytes N] "
            "[--max-file-bytes N] [--ledger scope.json]",
            file=sys.stderr,
        )
        return 2
    cmd = sys.argv[1]
    if cmd == "selftest":
        return selftest()
    if cmd != "check" or len(sys.argv) < 3:
        print("Usage: refute_gate.py check <candidate_dir> [...]", file=sys.stderr)
        return 2

    cand = pathlib.Path(sys.argv[2])
    max_bytes = 1_048_576
    max_file_bytes = 65_536
    ledger_path: pathlib.Path | None = None
    i = 3
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--max-bytes":
            max_bytes = int(sys.argv[i + 1])
            i += 2
        elif arg == "--max-file-bytes":
            max_file_bytes = int(sys.argv[i + 1])
            i += 2
        elif arg == "--ledger":
            ledger_path = pathlib.Path(sys.argv[i + 1])
            i += 2
        else:
            print(f"Unknown option: {arg}", file=sys.stderr)
            return 2

    errors = check_candidate(cand, max_bytes, max_file_bytes, ledger_path)
    if errors:
        print("FAIL: refute_gate.py found blocking issues:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"PASS: refute_gate.py cleared {cand}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
