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
  statuses, all 5 hostile axes (including zero-shim contiguous
  chained_end_to_end on non-trivial blocks with all declared modes rc=0),
  cost_model_intent (no uncharged offloads, transfers/builds billed, per-node
  memory within cap), mutated runtime guards, cross-vendor / baseline-aware
  review checks, call_inclusive_billing, and conservative reserve >= 10x
  uncertainty.
- Optional hash-bound receipt check (--receipt REVIEW_PASS.md) verifying a bare
  VERDICT: PASS line and exact dir_sha256 binding against candidate_dir.

Pure stdlib, zero external dependencies, pure ASCII.
"""

from __future__ import annotations

import hashlib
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

CACHE_NAMES = {"__pycache__", ".DS_Store"}
CACHE_SUFFIXES = {".pyc", ".pyo", ".o", ".so"}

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


def compute_dir_sha256(cand: pathlib.Path) -> str:
    """Compute sha256 over sorted (relpath + NUL + raw bytes), excluding cache artifacts."""
    h = hashlib.sha256()
    for p in sorted(cand.rglob("*")):
        rel_path = p.relative_to(cand)
        if any(part in CACHE_NAMES or part.startswith("._") for part in rel_path.parts):
            continue
        if p.suffix in CACHE_SUFFIXES or not p.is_file():
            continue
        rel = rel_path.as_posix()
        h.update(rel.encode("utf-8") + b"\0" + p.read_bytes())
    return h.hexdigest()


def check_receipt(cand: pathlib.Path, receipt_path: pathlib.Path) -> list[str]:
    errors: list[str] = []
    if not receipt_path.is_file():
        return [f"RECEIPT_MISSING: {receipt_path}"]
    text = receipt_path.read_text(encoding="ascii")
    if not re.search(r"^VERDICT:\s*PASS\b", text, re.M):
        errors.append(
            f"RECEIPT_MISSING_VERDICT_PASS: {receipt_path} lacks bare '^VERDICT: PASS' line"
        )
    digest = compute_dir_sha256(cand)
    if digest not in text:
        errors.append(
            f"RECEIPT_DIR_SHA256_MISMATCH: computed dir_sha256 {digest} not found in {receipt_path}"
        )
    return errors


def check_candidate(
    cand: pathlib.Path,
    max_bytes: int = 1_048_576,
    max_file_bytes: int = 65_536,
    ledger_path: pathlib.Path | None = None,
    max_files: int | None = None,
    receipt_path: pathlib.Path | None = None,
) -> list[str]:
    errors: list[str] = []
    if not cand.is_dir():
        return [f"NOT_A_DIR: {cand}"]

    total_bytes = 0
    file_count = 0
    for p in sorted(cand.rglob("*")):
        rel = p.relative_to(cand)
        if p.name in CACHE_NAMES or p.name.startswith("._") or p.suffix in CACHE_SUFFIXES:
            errors.append(f"CACHE_ARTIFACT: {rel}")
            continue
        if not p.is_file():
            continue
        file_count += 1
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
    if max_files is not None and file_count > max_files:
        errors.append(f"TOO_MANY_FILES: {file_count} > {max_files}")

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

    if receipt_path is not None:
        errors.extend(check_receipt(cand, receipt_path))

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
        if axis == "chained_end_to_end":
            if entry.get("zero_shim") is not True:
                errors.append(
                    "SHIMMED_CHAIN_TEST: chained_end_to_end must set zero_shim=true "
                    "(no glue/normalization shims between stages)"
                )
            if entry.get("non_trivial_blocks") is not True:
                errors.append(
                    "TRIVIAL_BLOCK_CHAIN_ONLY: chained_end_to_end must set non_trivial_blocks=true "
                    "(test beyond lane-0 / identity twiddles)"
                )
            if entry.get("contiguous_pipeline") is not True:
                errors.append(
                    "ISOLATED_PAIR_CHAIN_ONLY: chained_end_to_end must set contiguous_pipeline=true "
                    "(chain all billed kernels back-to-back in one pipeline, not isolated pairs)"
                )
            if entry.get("all_declared_modes_rc0") is not True:
                errors.append(
                    "UNTESTED_DECLARED_MODES: chained_end_to_end must set all_declared_modes_rc0=true "
                    "(every declared CLI/schema mode must exit rc=0)"
                )

    cm_intent = ledger.get("cost_model_intent")
    if not isinstance(cm_intent, dict):
        errors.append(
            "COST_MODEL_INTENT_VIOLATION: ledger must include cost_model_intent object"
        )
    else:
        for field in (
            "no_uncharged_offload",
            "all_transfers_and_build_billed",
            "per_node_memory_within_cap",
        ):
            if cm_intent.get(field) is not True:
                errors.append(
                    f"COST_MODEL_INTENT_VIOLATION: cost_model_intent.{field} must be true"
                )

    guards = ledger.get("runtime_guards")
    needs_release_guards = isinstance(claims, list) and any(
        str(c.get("status", "")) in ("STAGED_AUDITED", "LIVE_ACCEPTED") for c in claims
    )
    if needs_release_guards and (not isinstance(guards, list) or not guards):
        errors.append(
            "MISSING_RUNTIME_GUARD_MUTANTS: STAGED_AUDITED/LIVE_ACCEPTED ledgers require "
            "non-empty runtime_guards with positive-violation mutants"
        )
    if isinstance(guards, list):
        for i, g in enumerate(guards):
            if not isinstance(g, dict):
                errors.append(f"VACUOUS_RUNTIME_GUARD: runtime_guards[{i}] must be an object")
                continue
            gname = str(g.get("name", "")).strip()
            if not gname or int(g.get("violation_mutant_rc", 0)) == 0:
                errors.append(
                    f"VACUOUS_RUNTIME_GUARD: runtime_guards[{i}] ('{gname or 'unnamed'}') "
                    "did not fail on positive-violation mutant"
                )

    review = ledger.get("review") or {}
    if review.get("baseline_provided") is not True:
        errors.append(
            "BLIND_STRAWMAN_REVIEW: review.baseline_provided must be true "
            "(supply real baseline files/numbers to refuter)"
        )
    author_provider = str(review.get("author_provider", "")).strip()
    reviewer_provider = str(review.get("reviewer_provider", "")).strip()
    if not author_provider or not reviewer_provider:
        errors.append(
            "MISSING_REVIEW_PROVIDERS: review must declare author_provider and reviewer_provider"
        )
    elif author_provider.lower() == reviewer_provider.lower():
        waiver = str(review.get("cross_vendor_waiver_reason", "")).strip()
        if review.get("independence") != "PARTIAL_INDEPENDENCE" or not waiver:
            errors.append(
                "SAME_VENDOR_UNMARKED_SIGN_OFF: same-vendor review requires "
                "independence='PARTIAL_INDEPENDENCE' and non-empty cross_vendor_waiver_reason"
            )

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
        good_mutants = {a: {"rc": 1} for a in REQUIRED_AXES}
        good_mutants["chained_end_to_end"] = {
            "rc": 1,
            "zero_shim": True,
            "non_trivial_blocks": True,
            "contiguous_pipeline": True,
            "all_declared_modes_rc0": True,
        }
        good_cm_intent = {
            "no_uncharged_offload": True,
            "all_transfers_and_build_billed": True,
            "per_node_memory_within_cap": True,
        }
        good_ledger = root / "good_ledger.json"
        good_ledger.write_text(
            json.dumps(
                {
                    "claims": [{"name": "c", "status": "STAGED_AUDITED"}],
                    "hostile_mutants": good_mutants,
                    "cost_model_intent": good_cm_intent,
                    "runtime_guards": [
                        {"name": "prologue_envelope", "violation_mutant_rc": 1}
                    ],
                    "review": {
                        "author_provider": "anthropic",
                        "reviewer_provider": "google",
                        "baseline_provided": True,
                        "independence": "CROSS_VENDOR",
                    },
                    "billing": {
                        "call_inclusive": True,
                        "delta_subtraction_used": False,
                        "reserve_over_uncertainty": 20.0,
                    },
                }
            ),
            encoding="ascii",
        )
        good_receipt = root / "REVIEW_PASS.md"
        good_digest = compute_dir_sha256(good)
        good_receipt.write_text(
            f"# Review\n\nVERDICT: PASS\n\ndir_sha256: `{good_digest}`\n",
            encoding="ascii",
        )
        errs = check_candidate(good, ledger_path=good_ledger, receipt_path=good_receipt)
        if errs:
            print(f"SELFTEST FAIL (good): {errs}")
            return 1

        # Tamper 0: stale receipt dir_sha256 and missing VERDICT: PASS
        bad_receipt = root / "REVIEW_BAD.md"
        bad_receipt.write_text("Verdict: looks good\ndir_sha256: `0000`\n", encoding="ascii")
        rerrs = check_candidate(good, receipt_path=bad_receipt)
        for tag in ("RECEIPT_MISSING_VERDICT_PASS", "RECEIPT_DIR_SHA256_MISMATCH"):
            if not any(tag in e for e in rerrs):
                print(f"SELFTEST FAIL ({tag} not caught): {rerrs}")
                return 1

        # Good fallback: documented same-vendor PARTIAL_INDEPENDENCE review
        partial_ledger = {
            "claims": [{"name": "c", "status": "STAGED_AUDITED"}],
            "hostile_mutants": good_mutants,
            "cost_model_intent": good_cm_intent,
            "runtime_guards": [
                {"name": "prologue_envelope", "violation_mutant_rc": 1}
            ],
            "review": {
                "author_provider": "anthropic",
                "reviewer_provider": "anthropic",
                "baseline_provided": True,
                "independence": "PARTIAL_INDEPENDENCE",
                "cross_vendor_waiver_reason": "Other vendors quota-exhausted; logged waiver.",
            },
            "billing": {
                "call_inclusive": True,
                "delta_subtraction_used": False,
                "reserve_over_uncertainty": 20.0,
            },
        }
        perrs = check_ledger(partial_ledger)
        if perrs:
            print(f"SELFTEST FAIL (partial_independence): {perrs}")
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

        # Tamper 2: __pycache__ + .DS_Store + max_files overflow
        bad2 = root / "bad2"
        (bad2 / "__pycache__").mkdir(parents=True)
        (bad2 / ".DS_Store").write_text("x", encoding="ascii")
        (bad2 / "a.txt").write_text("ok", encoding="ascii")
        (bad2 / "b.txt").write_text("ok", encoding="ascii")
        b2c = check_candidate(bad2, max_files=1)
        if not any("CACHE_ARTIFACT: __pycache__" in e for e in b2c):
            print("SELFTEST FAIL (CACHE_ARTIFACT __pycache__ not caught)")
            return 1
        if not any("CACHE_ARTIFACT: .DS_Store" in e for e in b2c):
            print("SELFTEST FAIL (CACHE_ARTIFACT .DS_Store not caught)")
            return 1
        if not any("TOO_MANY_FILES" in e for e in b2c):
            print("SELFTEST FAIL (TOO_MANY_FILES not caught)")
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
            "MISSING_RUNTIME_GUARD_MUTANTS",
            "BLIND_STRAWMAN_REVIEW",
            "MISSING_REVIEW_PROVIDERS",
            "MISSING_CALL_INCLUSIVE_BILLING",
            "FORBIDDEN_DELTA_BILLING",
            "THIN_RESERVE",
        ):
            if not any(tag in e for e in berrs):
                print(f"SELFTEST FAIL ({tag} not caught): {berrs}")
                return 1

        # Tamper 4: shimmed/trivial chain + vacuous runtime guard + unmarked same-vendor sign-off
        bad_mutants = {a: {"rc": 1} for a in REQUIRED_AXES}
        bad_mutants["chained_end_to_end"] = {
            "rc": 1,
            "zero_shim": False,
            "non_trivial_blocks": False,
            "contiguous_pipeline": False,
            "all_declared_modes_rc0": False,
        }
        bad_ledger2 = {
            "claims": [{"name": "c", "status": "STAGED_AUDITED"}],
            "hostile_mutants": bad_mutants,
            "cost_model_intent": {
                "no_uncharged_offload": False,
                "all_transfers_and_build_billed": True,
                "per_node_memory_within_cap": True,
            },
            "runtime_guards": [{"name": "prologue_envelope", "violation_mutant_rc": 0}],
            "review": {
                "author_provider": "anthropic",
                "reviewer_provider": "anthropic",
                "baseline_provided": False,
                "independence": "FULL",
            },
            "billing": {
                "call_inclusive": True,
                "delta_subtraction_used": False,
                "reserve_over_uncertainty": 20.0,
            },
        }
        b2errs = check_ledger(bad_ledger2)
        for tag in (
            "SHIMMED_CHAIN_TEST",
            "TRIVIAL_BLOCK_CHAIN_ONLY",
            "ISOLATED_PAIR_CHAIN_ONLY",
            "UNTESTED_DECLARED_MODES",
            "COST_MODEL_INTENT_VIOLATION",
            "VACUOUS_RUNTIME_GUARD",
            "BLIND_STRAWMAN_REVIEW",
            "SAME_VENDOR_UNMARKED_SIGN_OFF",
        ):
            if not any(tag in e for e in b2errs):
                print(f"SELFTEST FAIL ({tag} not caught): {b2errs}")
                return 1

    print("PASS: refute_gate.py selftest (7/7 suites, 20/20 tamper checks).")
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print(
            "Usage: refute_gate.py <check|selftest> [candidate_dir] [--max-bytes N] "
            "[--max-file-bytes N] [--max-files N] [--ledger scope.json] [--receipt REVIEW_PASS.md]",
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
    max_files: int | None = None
    ledger_path: pathlib.Path | None = None
    receipt_path: pathlib.Path | None = None
    i = 3
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--max-bytes":
            max_bytes = int(sys.argv[i + 1])
            i += 2
        elif arg == "--max-file-bytes":
            max_file_bytes = int(sys.argv[i + 1])
            i += 2
        elif arg == "--max-files":
            max_files = int(sys.argv[i + 1])
            i += 2
        elif arg == "--ledger":
            ledger_path = pathlib.Path(sys.argv[i + 1])
            i += 2
        elif arg == "--receipt":
            receipt_path = pathlib.Path(sys.argv[i + 1])
            i += 2
        else:
            print(f"Unknown option: {arg}", file=sys.stderr)
            return 2

    errors = check_candidate(
        cand, max_bytes, max_file_bytes, ledger_path, max_files, receipt_path
    )
    if errors:
        print("FAIL: refute_gate.py found blocking issues:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"PASS: refute_gate.py cleared {cand}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
