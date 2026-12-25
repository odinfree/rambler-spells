#!/usr/bin/env python3
"""Executable Spell 02 static, patch, receipt, and evidence-bound ledger gate (v2.0).

Replaces bare self-attested JSON booleans with log-bound evidence checks and
absorbs the one non-automatable rule-spirit check (signed cost_model_intent
citations) from the retired rci_audit.py.

Subcommands:
- check <candidate_dir> [...]
- patch <cand.patch> --base <git_dir> [...]
- selftest

Pure stdlib, zero external dependencies, pure ASCII.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import fnmatch
from fractions import Fraction
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

VALID_STATUSES = {
    "LIVE_ACCEPTED",
    "STAGED_AUDITED",
    "LOCAL_MEASURED",
    "THIRD_PARTY",
    "UNREVIEWED",
    "MODELLED",
    "SUSPENDED",
    "KILLED",
}

STATUS_RANK = {
    "LIVE_ACCEPTED": 6,
    "STAGED_AUDITED": 5,
    "LOCAL_MEASURED": 4,
    "THIRD_PARTY": 3,
    "UNREVIEWED": 2,
    "MODELLED": 1,
    "SUSPENDED": 0,
    "KILLED": 0,
}

REQUIRED_AXES = [
    "math_perturbation",
    "corner_degeneracy",
    "shortcut_stub_bypass",
    "hash_spec_envelope",
    "chained_end_to_end",
]

CACHE_NAMES = {"__pycache__", ".DS_Store"}
CACHE_SUFFIXES = {".pyc", ".pyo"}
BINARY_OBJECT_SUFFIXES = {".so", ".o", ".dylib", ".a", ".dll", ".pyd"}

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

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

HEX_SECRET_RE = re.compile(r"\b0x[0-9a-fA-F]{40,}\b")
SECRET_CONTEXT_RE = re.compile(
    r"\b(priv\w*|secret\w*|mnemonic|seed|wif|wallet|api[_-]?key|token|auth|signer)\b",
    re.I,
)

# Pinned well-known public field primes / group orders (lowercase without 0x).
KNOWN_PUBLIC_HEX = {
    "fffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffc2f",  # secp256k1 p
    "fffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141",  # secp256k1 n
    "ffffffff00000001000000000000000000000000ffffffffffffffffffffffff",  # P-256 p
    "ffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551",  # P-256 n
    "73eda753299d7d483339d80809a1d80553bda402fffe5bfeffffffff00000001",  # BLS12-381 r
    "30644e72e131a029b85045b68181585d97816a916871ca8d3c208c16d87cfd47",  # BN254 p
    "30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001",  # BN254 r
}

ABS_PATH_RE = re.compile(r"(?:/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+)")

AI_ATTRIB_PATTERNS = [
    re.compile(r"^\s*co-authored-by\s*:", re.I | re.M),
    re.compile(r"generated with\s+(claude|codex|gemini|chatgpt|copilot|cursor)", re.I),
]

RAW_MODEL_NAME_RE = re.compile(
    r"\b(claude|opus|sonnet|gpt-[0-9a-z.-]+|codex|gemini|kimi|deepseek)\b",
    re.I,
)
DISCLOSURE_LINE_RE = re.compile(r"^\s*(model|harness)\s*:", re.I)

INEQ_RE = re.compile(
    r"(?<![A-Za-z0-9_./-])(-?\d+\.\d+)\s*(<=|>=|<|>)\s*(-?\d+\.\d+)(?![A-Za-z0-9_./-])"
)
NEGATION_CUE_RE = re.compile(
    r"\b(false|falsely|wrong|bug|mutant|tamper|counterexample|violat\w*|reject\w*)\b",
    re.I,
)
EXCLUDED_SECTION_RE = re.compile(
    r"^\s*#{1,6}\s+.*\b(findings|mutants|anti-patterns|dead-ends|kills?)\b",
    re.I,
)

RECON_RE = re.compile(
    r"<!--RECON\s+src=(\S+)\s+ptr=(\S+)\s+eps=(\S+)-->\s*([-\d.]+)\s*<!--/RECON-->"
)

PATCH_FILE_HEADER_RE = re.compile(r"^\+\+\+\s+(?:b/)?(.+)$")
PATCH_HUNK_RE = re.compile(r"^@@\s+-\d+(?:,\d+)?\s+\+(\d+)(?:,\d+)?\s+@@")


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compute_dir_sha256(cand: pathlib.Path) -> str:
    """Compute sha256 over sorted (relpath + NUL + raw bytes).

    Excludes only __pycache__, .DS_Store, ._*, .pyc, .pyo. Includes compiled
    binaries such as .so/.o so swapping a shipped binary always changes the hash.
    """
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


def _matches_any(rel_posix: str, globs: list[str] | tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatch(rel_posix, g) for g in globs)


def _eval_ineq(lhs: Decimal, op: str, rhs: Decimal) -> bool:
    if op == "<":
        return lhs < rhs
    if op == "<=":
        return lhs <= rhs
    if op == ">":
        return lhs > rhs
    if op == ">=":
        return lhs >= rhs
    return True


def _resolve_pointer(data, ptr: str):
    cur = data
    for tok in re.split(r"\.", ptr):
        while "[" in tok:
            head, rest = tok.split("[", 1)
            idx_str, tok = rest.split("]", 1)
            if head:
                cur = cur[head]
            cur = cur[int(idx_str)]
        if tok:
            cur = cur[tok]
    if isinstance(cur, dict) and "numerator" in cur and "denominator" in cur:
        frac = Fraction(int(cur["numerator"]), int(cur["denominator"]))
        return Decimal(frac.numerator) / Decimal(frac.denominator)
    return Decimal(str(cur))


def _scan_text_inequalities(rel_posix: str, text: str, is_json: bool) -> list[str]:
    errors: list[str] = []
    if is_json:
        for lineno, line in enumerate(text.splitlines(), 1):
            if NEGATION_CUE_RE.search(line):
                continue
            for m in INEQ_RE.finditer(line):
                try:
                    a, op, b = Decimal(m.group(1)), m.group(2), Decimal(m.group(3))
                except InvalidOperation:
                    continue
                if not _eval_ineq(a, op, b):
                    errors.append(
                        f"FALSE_INEQUALITY: {rel_posix}:{lineno} '{m.group(0)}'"
                    )
        return errors

    in_fence = False
    excluded_section = False
    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if stripped.startswith("#"):
            excluded_section = bool(EXCLUDED_SECTION_RE.match(stripped))
            continue
        if excluded_section or NEGATION_CUE_RE.search(line):
            continue
        if not stripped.startswith("|"):
            continue
        no_code = re.sub(r"`[^`]*`", "", line)
        for m in INEQ_RE.finditer(no_code):
            try:
                a, op, b = Decimal(m.group(1)), m.group(2), Decimal(m.group(3))
            except InvalidOperation:
                continue
            if not _eval_ineq(a, op, b):
                errors.append(
                    f"FALSE_INEQUALITY: {rel_posix}:{lineno} '{m.group(0)}'"
                )
    return errors


def _scan_recon_tags(cand: pathlib.Path, rel_posix: str, text: str) -> list[str]:
    errors: list[str] = []
    for m in RECON_RE.finditer(text):
        src_rel, ptr, eps_s, val_s = m.group(1), m.group(2), m.group(3), m.group(4)
        src_path = cand / src_rel
        if not src_path.is_file():
            errors.append(
                f"CROSS_DOC_MISSING_SOURCE: {rel_posix} references missing '{src_rel}'"
            )
            continue
        try:
            data = json.loads(src_path.read_text(encoding="utf-8"))
            want = _resolve_pointer(data, ptr)
            got = Decimal(val_s)
            eps = Decimal(eps_s)
        except Exception as exc:
            errors.append(
                f"CROSS_DOC_DRIFT: {rel_posix} failed to resolve {src_rel}:{ptr} ({exc})"
            )
            continue
        if abs(got - want) > eps:
            errors.append(
                f"CROSS_DOC_DRIFT: {rel_posix} {src_rel}:{ptr} got={got} want={want} (eps={eps})"
            )
    return errors


def _check_sha256sums(cand: pathlib.Path) -> list[str]:
    sums_path = cand / "SHA256SUMS.txt"
    if not sums_path.is_file():
        return []
    errors: list[str] = []
    listed: set[str] = set()
    for lineno, raw_line in enumerate(sums_path.read_text(encoding="ascii").splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            errors.append(f"SHA256SUM_BAD_LINE: SHA256SUMS.txt:{lineno}")
            continue
        expected_hex, rel_s = parts[0].lower(), parts[1].lstrip("*")
        listed.add(rel_s)
        target = cand / rel_s
        if not target.is_file():
            errors.append(f"SHA256SUM_MISSING_FILE: {rel_s}")
            continue
        actual = sha256_file(target)
        if actual != expected_hex:
            errors.append(
                f"SHA256SUM_MISMATCH: {rel_s} expected={expected_hex} actual={actual}"
            )
    for p in sorted(cand.rglob("*")):
        rel_path = p.relative_to(cand)
        if any(part in CACHE_NAMES or part.startswith("._") for part in rel_path.parts):
            continue
        if p.suffix in CACHE_SUFFIXES or not p.is_file():
            continue
        rel_s = rel_path.as_posix()
        if rel_s == "SHA256SUMS.txt":
            continue
        if rel_s not in listed:
            errors.append(f"UNLISTED_FILE: {rel_s} not in SHA256SUMS.txt")
    return errors


def check_receipt(target: pathlib.Path, receipt_path: pathlib.Path) -> list[str]:
    errors: list[str] = []
    if not receipt_path.is_file():
        return [f"RECEIPT_MISSING: {receipt_path}"]
    text = receipt_path.read_text(encoding="ascii")
    if not re.search(r"^VERDICT:\s*PASS\b", text, re.M):
        errors.append(
            f"RECEIPT_MISSING_VERDICT_PASS: {receipt_path} lacks bare '^VERDICT: PASS' line"
        )
    digest = compute_dir_sha256(target) if target.is_dir() else sha256_file(target)
    if digest not in text:
        label = "dir_sha256" if target.is_dir() else "sha256"
        errors.append(
            f"RECEIPT_DIR_SHA256_MISMATCH: computed {label} {digest} not found in {receipt_path}"
        )
    return errors


def check_candidate(
    cand: pathlib.Path,
    max_bytes: int = 1_048_576,
    max_file_bytes: int = 0,
    ledger_path: pathlib.Path | None = None,
    max_files: int | None = None,
    receipt_path: pathlib.Path | None = None,
    binary_globs: list[str] | tuple[str, ...] = (),
    allow_non_ascii: bool = False,
    no_model_names_globs: list[str] | tuple[str, ...] = (),
) -> list[str]:
    errors: list[str] = []
    if not cand.is_dir():
        return [f"NOT_A_DIR: {cand}"]

    total_bytes = 0
    file_count = 0
    for p in sorted(cand.rglob("*")):
        rel = p.relative_to(cand)
        rel_posix = rel.as_posix()
        if any(part in CACHE_NAMES or part.startswith("._") for part in rel.parts) or p.suffix in CACHE_SUFFIXES:
            errors.append(f"CACHE_ARTIFACT: {rel_posix}")
            continue
        if not p.is_file():
            continue
        file_count += 1
        size = p.stat().st_size
        total_bytes += size
        if max_file_bytes > 0 and size > max_file_bytes:
            errors.append(f"FILE_TOO_LARGE: {rel_posix} ({size} > {max_file_bytes})")

        is_binary_allowed = _matches_any(rel_posix, binary_globs)
        if p.suffix in BINARY_OBJECT_SUFFIXES and not is_binary_allowed:
            errors.append(
                f"UNDECLARED_BINARY_ARTIFACT: {rel_posix} (declare with --binary-glob to ship)"
            )
            continue
        if is_binary_allowed:
            continue

        raw = p.read_bytes()
        if allow_non_ascii:
            text = raw.decode("utf-8", errors="replace")
        else:
            try:
                text = raw.decode("ascii")
            except UnicodeDecodeError as exc:
                errors.append(f"NON_ASCII: {rel_posix} at byte {exc.start}")
                continue

        for pat in AI_ATTRIB_PATTERNS:
            if pat.search(text):
                errors.append(f"AI_ATTRIBUTION: {rel_posix}")
        if _matches_any(rel_posix, no_model_names_globs):
            for lineno, line in enumerate(text.splitlines(), 1):
                if DISCLOSURE_LINE_RE.match(line):
                    continue
                if RAW_MODEL_NAME_RE.search(line):
                    errors.append(f"MODEL_NAME_LEAK: {rel_posix}:{lineno}")
        for label, pat in SECRET_PATTERNS:
            if pat.search(text):
                errors.append(f"SECRET_HIT ({label}): {rel_posix}")

        lines = text.splitlines()
        for idx, line in enumerate(lines):
            for m in HEX_SECRET_RE.finditer(line):
                hex_body = m.group(0)[2:].lower()
                if hex_body in KNOWN_PUBLIC_HEX:
                    continue
                window = "\n".join(lines[max(0, idx - 2) : min(len(lines), idx + 3)])
                if "PUBLIC_HEX:" in line and not SECRET_CONTEXT_RE.search(window):
                    continue
                errors.append(f"SECRET_HIT (hex_secret): {rel_posix}:{idx + 1}")
                break

        if ABS_PATH_RE.search(text):
            errors.append(f"ABS_PATH_LEAK: {rel_posix}")

        if p.suffix == ".md":
            errors.extend(_scan_text_inequalities(rel_posix, text, is_json=False))
            errors.extend(_scan_recon_tags(cand, rel_posix, text))
        elif p.name == "submission.json":
            errors.extend(_scan_text_inequalities(rel_posix, text, is_json=True))

    if max_bytes > 0 and total_bytes > max_bytes:
        errors.append(f"ARCHIVE_TOO_LARGE: {total_bytes} > {max_bytes}")
    if max_files is not None and file_count > max_files:
        errors.append(f"TOO_MANY_FILES: {file_count} > {max_files}")

    errors.extend(_check_sha256sums(cand))

    sub_json = cand / "submission.json"
    if sub_json.is_file():
        try:
            data = json.loads(sub_json.read_text(encoding="utf-8"))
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
        errors.extend(
            check_ledger(
                json.loads(ledger_path.read_text(encoding="ascii")),
                base_dir=ledger_path.parent,
                receipt_present=receipt_path is not None,
            )
        )

    if receipt_path is not None:
        errors.extend(check_receipt(cand, receipt_path))

    return errors


def _check_evidence(entry: dict, label: str, base_dir: pathlib.Path | None) -> list[str]:
    errors: list[str] = []
    ev = entry.get("evidence")
    if not isinstance(ev, dict):
        return [f"MISSING_EVIDENCE_BINDING: {label} lacks evidence {{cmd, rc, log_path, log_sha256}}"]
    cmd = str(ev.get("cmd", "")).strip()
    log_path_s = str(ev.get("log_path", "")).strip()
    log_sha = str(ev.get("log_sha256", "")).strip().lower()
    if not cmd or "rc" not in ev or not log_path_s or not HEX64_RE.match(log_sha):
        return [
            f"MISSING_EVIDENCE_BINDING: {label} evidence must include non-empty cmd, "
            "int rc, log_path, and 64-hex log_sha256"
        ]
    lp = pathlib.Path(log_path_s)
    if not lp.is_absolute() and base_dir is not None:
        lp = base_dir / lp
    if not lp.is_file():
        return [f"MISSING_EVIDENCE_LOG: {label} log file '{lp}' not found"]
    actual = sha256_file(lp)
    if actual != log_sha:
        errors.append(
            f"LOG_SHA256_MISMATCH: {label} expected={log_sha} actual={actual}"
        )
    return errors


def check_ledger(
    ledger: dict,
    base_dir: pathlib.Path | None = None,
    receipt_present: bool = False,
) -> list[str]:
    errors: list[str] = []
    claims = ledger.get("claims")
    has_release_claim = False
    claims_by_id: dict[str, dict] = {}

    if not isinstance(claims, list) or not claims:
        errors.append("LEDGER_EMPTY_CLAIMS")
    else:
        for i, c in enumerate(claims):
            cid = str(c.get("id") or c.get("name") or f"claims[{i}]")
            claims_by_id[cid] = c
            st = str(c.get("status", ""))
            if st not in VALID_STATUSES:
                errors.append(f"LEDGER_BAD_STATUS: claims[{i}] status='{st}'")
            if st in ("STAGED_AUDITED", "LIVE_ACCEPTED"):
                has_release_claim = True
            if st == "LIVE_ACCEPTED" and not c.get("remote_verdict_verified"):
                errors.append(
                    f"LEDGER_PREMATURE_ACCEPT: claims[{i}] lacks remote_verdict_verified=true"
                )

        # Provenance closure over inputs[]
        for cid, c in claims_by_id.items():
            inputs = c.get("inputs") or []
            if not inputs:
                continue
            c_status = str(c.get("status", ""))
            if c_status not in STATUS_RANK:
                continue
            c_rank = STATUS_RANK[c_status]
            is_kill = c_status == "KILLED" or str(c.get("derivation", "")).lower() == "kill"
            in_ranks: list[int] = []
            for inp in inputs:
                inp_id = str(inp)
                if inp_id not in claims_by_id:
                    errors.append(f"DANGLING_INPUT: claim '{cid}' references unknown input '{inp_id}'")
                    continue
                inp_st = str(claims_by_id[inp_id].get("status", ""))
                if inp_st in STATUS_RANK:
                    if is_kill and inp_st == "KILLED":
                        continue
                    in_ranks.append(STATUS_RANK[inp_st])
            if in_ranks and not is_kill and c_rank > min(in_ranks):
                errors.append(
                    f"STATUS_LAUNDERING: claim '{cid}' ({c_status}) outranks weakest input"
                )

    if has_release_claim and not receipt_present:
        errors.append(
            "STAGED_WITHOUT_RECEIPT: STAGED_AUDITED/LIVE_ACCEPTED ledgers require --receipt REVIEW_PASS.md"
        )

    mutants = ledger.get("hostile_mutants") or {}
    for axis in REQUIRED_AXES:
        entry = mutants.get(axis)
        if not isinstance(entry, dict):
            errors.append(f"MISSING_MUTANT_AXIS: {axis}")
            continue
        errors.extend(_check_evidence(entry, f"hostile_mutants.{axis}", base_dir))
        if int(entry.get("rc", 0)) == 0:
            errors.append(f"VACUOUS_MUTANT_AXIS: {axis} exited rc=0")
        if axis == "chained_end_to_end":
            if entry.get("zero_shim") is not True:
                errors.append("SHIMMED_CHAIN_TEST: chained_end_to_end must set zero_shim=true")
            if entry.get("non_trivial_blocks") is not True:
                errors.append(
                    "TRIVIAL_BLOCK_CHAIN_ONLY: chained_end_to_end must set non_trivial_blocks=true"
                )

    spec_ctrl = ledger.get("specificity_control")
    if not isinstance(spec_ctrl, dict):
        errors.append(
            "MISSING_SPECIFICITY_CONTROL: ledger must include specificity_control with rc=0 and evidence"
        )
    else:
        errors.extend(_check_evidence(spec_ctrl, "specificity_control", base_dir))
        if int(spec_ctrl.get("rc", 1)) != 0:
            errors.append("SPECIFICITY_CONTROL_FAILED: specificity_control must exit rc=0")

    guards = ledger.get("runtime_guards")
    if has_release_claim and (not isinstance(guards, list) or not guards):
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
            errors.extend(_check_evidence(g, f"runtime_guards[{i}]", base_dir))
            if not gname or int(g.get("violation_mutant_rc", 0)) == 0:
                errors.append(
                    f"VACUOUS_RUNTIME_GUARD: runtime_guards[{i}] ('{gname or 'unnamed'}') "
                    "did not fail on positive-violation mutant"
                )

    # Signed cost_model_intent (single non-automatable rule-spirit check kept from rci_audit.py)
    cm_intent = ledger.get("cost_model_intent")
    if has_release_claim or cm_intent is not None:
        if not isinstance(cm_intent, dict):
            errors.append(
                "MISSING_COST_MODEL_CITATIONS: release ledgers require cost_model_intent "
                "with non-author citations"
            )
        else:
            cites = cm_intent.get("citations")
            valid_cites = isinstance(cites, list) and len(cites) > 0 and all(
                isinstance(c, dict)
                and str(c.get("file_line", "")).strip()
                and HEX64_RE.match(str(c.get("artifact_sha256", "")).strip().lower())
                and str(c.get("note", "")).strip()
                for c in cites
            )
            if not valid_cites or cm_intent.get("signed_by_non_author") is not True:
                errors.append(
                    "MISSING_COST_MODEL_CITATIONS: cost_model_intent requires "
                    "signed_by_non_author=true and citations[{file_line, artifact_sha256, note}]"
                )

    # Derived UNREVIEWED & cross-vendor review
    review = ledger.get("review") or {}
    if review.get("baseline_provided") is not True:
        errors.append(
            "BLIND_STRAWMAN_REVIEW: review.baseline_provided must be true "
            "(supply real baseline files/numbers to refuter)"
        )
    attempts = review.get("reviewer_attempts")
    has_passing_attempt = True
    if isinstance(attempts, list):
        has_passing_attempt = any(
            isinstance(a, dict) and str(a.get("status", "")).upper() == "PASS"
            for a in attempts
        )
    if not has_passing_attempt:
        if has_release_claim:
            errors.append(
                "UNREVIEWED_PROMOTION: reviewer_attempts has 0 PASS entries; "
                "derived status is UNREVIEWED and cannot promote to STAGED_AUDITED/LIVE_ACCEPTED"
            )
    else:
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

    # Fixed reserve taxonomy: reserve >= k * noise_uncertainty + sum(|unbilled_or_modelled|)
    billing = ledger.get("billing") or {}
    if billing.get("call_inclusive") is not True:
        errors.append("MISSING_CALL_INCLUSIVE_BILLING: billing.call_inclusive must be true")
    if billing.get("delta_subtraction_used") is True:
        errors.append("FORBIDDEN_DELTA_BILLING: billing.delta_subtraction_used must be false")
    if "reserve" in billing:
        reserve = float(billing["reserve"])
        noise_u = float(billing.get("noise_uncertainty", 0.0))
        k = float(billing.get("k", 2.0))
        raw_items = billing.get("unbilled_or_modelled_items") or []
        if isinstance(raw_items, list):
            unbilled_sum = sum(
                abs(float(x["bound"] if isinstance(x, dict) else x)) for x in raw_items
            )
        else:
            unbilled_sum = abs(float(raw_items))
        required = k * noise_u + unbilled_sum
        if reserve < required:
            errors.append(
                f"INSUFFICIENT_RESERVE: reserve={reserve} < k*u + unbilled={required} "
                f"(k={k}, u={noise_u}, unbilled={unbilled_sum})"
            )
    else:
        ratio = float(billing.get("reserve_over_uncertainty", 0.0))
        if ratio < 2.0:
            errors.append(
                f"INSUFFICIENT_RESERVE: reserve_over_uncertainty={ratio} < 2.0"
            )

    return errors


def check_patch(
    patch_path: pathlib.Path,
    base_dir: pathlib.Path,
    max_bytes: int = 1_048_576,
    receipt_path: pathlib.Path | None = None,
    forbid_paths: list[str] = (),
    pin_lines: list[str] = (),
    forbid_added_regex: list[str] = (),
    require_added_regex: list[str] = (),
) -> list[str]:
    errors: list[str] = []
    if not patch_path.is_file():
        return [f"PATCH_MISSING: {patch_path}"]
    if not base_dir.is_dir():
        return [f"BASE_DIR_MISSING: {base_dir}"]

    raw = patch_path.read_bytes()
    if max_bytes > 0 and len(raw) > max_bytes:
        errors.append(f"PATCH_TOO_LARGE: {len(raw)} > {max_bytes}")

    if receipt_path is not None:
        errors.extend(check_receipt(patch_path, receipt_path))

    text = raw.decode("utf-8", errors="replace")
    touched: set[str] = set()
    added_lines: list[str] = []
    for line in text.splitlines():
        if line.startswith("+++ "):
            m = PATCH_FILE_HEADER_RE.match(line)
            if m and m.group(1) != "/dev/null":
                touched.add(m.group(1).strip())
        elif line.startswith("+") and not line.startswith("+++ "):
            added_lines.append(line[1:])

    for fpath in sorted(touched):
        if _matches_any(fpath, forbid_paths):
            errors.append(f"FORBIDDEN_PATH_TOUCHED: {fpath}")

    joined_added = "\n".join(added_lines)
    for pat_s in forbid_added_regex:
        pat = re.compile(pat_s)
        for aline in added_lines:
            if pat.search(aline):
                errors.append(f"FORBIDDEN_ADDED_PATTERN: /{pat_s}/ matched '{aline.strip()[:80]}'")
                break

    for pat_s in require_added_regex:
        if not re.search(pat_s, joined_added):
            errors.append(f"DROPPED_MERGE_LEVER: required pattern /{pat_s}/ absent from added lines")

    with tempfile.TemporaryDirectory() as td:
        work = pathlib.Path(td) / "base"
        shutil.copytree(base_dir, work)
        chk = subprocess.run(
            ["git", "apply", "--check", str(patch_path.resolve())],
            cwd=str(work),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=30,
            shell=False,
        )
        if chk.returncode != 0:
            errors.append(f"PATCH_APPLY_FAILED: {chk.stderr.strip()[:200]}")
            return errors
        app = subprocess.run(
            ["git", "apply", str(patch_path.resolve())],
            cwd=str(work),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=30,
            shell=False,
        )
        if app.returncode != 0:
            errors.append(f"PATCH_APPLY_FAILED: {app.stderr.strip()[:200]}")
            return errors

        for spec in pin_lines:
            parts = spec.split(":", 2)
            if len(parts) != 3:
                errors.append(f"BAD_PIN_LINE_SPEC: {spec} (expected FILE:LINE:SUBSTR)")
                continue
            rel_f, line_s, substr = parts
            lineno = int(line_s)
            fp = work / rel_f
            if not fp.is_file():
                errors.append(f"PINNED_LINE_SHIFTED: {rel_f} missing post-apply")
                continue
            flines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
            if lineno < 1 or lineno > len(flines) or substr not in flines[lineno - 1]:
                errors.append(
                    f"PINNED_LINE_SHIFTED: {rel_f}:{lineno} does not contain {substr!r}"
                )

    return errors


def _mk_ev(root: pathlib.Path, name: str, rc: int = 1) -> dict:
    lp = root / f"{name}.log"
    lp.write_text(f"cmd output for {name}, rc={rc}\n", encoding="ascii")
    return {
        "cmd": f"python3 -I -B test_{name}.py",
        "rc": rc,
        "log_path": lp.name,
        "log_sha256": sha256_file(lp),
    }


def selftest() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)

        # Good candidate with .bin allowed, PUBLIC_HEX, RECON, SHA256SUMS, evidence-bound ledger + receipt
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
                    ],
                    "claims": [{"score": {"numerator": 85384133, "denominator": 1000000}}],
                }
            ),
            encoding="ascii",
        )
        (good / "proof.md").write_text(
            "# Proof\n\n"
            "| Metric | Value |\n| --- | --- |\n"
            "| Score | <!--RECON src=submission.json ptr=claims[0].score eps=0-->85.384133<!--/RECON--> |\n"
            "| Bound | 85.384133 < 86.000000 |\n\n"
            "Modulus: 0xfffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffc2f\n"
            "Vector: 0x1234567890abcdef1234567890abcdef1234567890abcdef # PUBLIC_HEX: fixture\n",
            encoding="ascii",
        )
        (good / "blob.bin").write_bytes(b"\x00\xff\x80\x01")
        sums_lines = [
            f"{sha256_file(good / fn)}  {fn}"
            for fn in ("blob.bin", "proof.md", "submission.json")
        ]
        (good / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="ascii")

        good_mutants = {
            a: {"rc": 1, "evidence": _mk_ev(root, f"m_{a}", 1)} for a in REQUIRED_AXES
        }
        good_mutants["chained_end_to_end"].update(
            {"zero_shim": True, "non_trivial_blocks": True}
        )
        good_spec_ctrl = {"rc": 0, "evidence": _mk_ev(root, "spec_ctrl", 0)}
        good_cm = {
            "signed_by_non_author": True,
            "citations": [
                {
                    "file_line": "proof.md:3",
                    "artifact_sha256": compute_dir_sha256(good),
                    "note": "Checked table bound and cost scope.",
                }
            ],
        }
        good_ledger = root / "good_ledger.json"
        good_ledger.write_text(
            json.dumps(
                {
                    "claims": [{"id": "c1", "status": "STAGED_AUDITED"}],
                    "hostile_mutants": good_mutants,
                    "specificity_control": good_spec_ctrl,
                    "cost_model_intent": good_cm,
                    "runtime_guards": [
                        {
                            "name": "prologue_envelope",
                            "violation_mutant_rc": 1,
                            "evidence": _mk_ev(root, "guard1", 1),
                        }
                    ],
                    "review": {
                        "author_provider": "anthropic",
                        "reviewer_provider": "google",
                        "baseline_provided": True,
                        "reviewer_attempts": [{"provider": "google", "status": "PASS"}],
                    },
                    "billing": {
                        "call_inclusive": True,
                        "delta_subtraction_used": False,
                        "reserve": 0.002,
                        "noise_uncertainty": 0.0005,
                        "k": 2.0,
                        "unbilled_or_modelled_items": [],
                    },
                }
            ),
            encoding="ascii",
        )
        good_receipt = root / "REVIEW_PASS.md"
        good_receipt.write_text(
            f"# Review\n\nVERDICT: PASS\n\ndir_sha256: `{compute_dir_sha256(good)}`\n",
            encoding="ascii",
        )
        errs = check_candidate(
            good,
            ledger_path=good_ledger,
            receipt_path=good_receipt,
            binary_globs=["*.bin"],
        )
        if errs:
            print(f"SELFTEST FAIL (good): {errs}")
            return 1

        # Specificity: .so mutation MUST change compute_dir_sha256
        so_dir = root / "so_dir"
        so_dir.mkdir()
        (so_dir / "kernel.so").write_bytes(b"ELF_V1")
        h1 = compute_dir_sha256(so_dir)
        (so_dir / "kernel.so").write_bytes(b"ELF_V2")
        h2 = compute_dir_sha256(so_dir)
        if h1 == h2:
            print("SELFTEST FAIL (.so swap did not change dir_sha256)")
            return 1
        if not any("UNDECLARED_BINARY_ARTIFACT" in e for e in check_candidate(so_dir)):
            print("SELFTEST FAIL (UNDECLARED_BINARY_ARTIFACT not caught)")
            return 1
        if check_candidate(so_dir, binary_globs=["*.so"]):
            print("SELFTEST FAIL (declared --binary-glob *.so rejected)")
            return 1

        # Valid UNREVIEWED research ledger (0 passing attempts, non-release claim)
        unrev = {
            "claims": [{"id": "k1", "status": "UNREVIEWED"}],
            "hostile_mutants": good_mutants,
            "specificity_control": good_spec_ctrl,
            "review": {
                "baseline_provided": True,
                "reviewer_attempts": [
                    {"provider": "openai", "status": "REFUSED"},
                    {"provider": "google", "status": "QUOTA_DEAD"},
                ],
            },
            "billing": {"call_inclusive": True, "reserve": 0.01, "noise_uncertainty": 0.001},
        }
        if check_ledger(unrev, base_dir=root, receipt_present=False):
            print("SELFTEST FAIL (valid UNREVIEWED research ledger rejected)")
            return 1

        # Tamper 1: STAGED_WITHOUT_RECEIPT + UNREVIEWED_PROMOTION + STATUS_LAUNDERING + INSUFFICIENT_RESERVE
        bad_ledger = {
            "claims": [
                {"id": "ext", "status": "THIRD_PARTY"},
                {"id": "derived", "status": "STAGED_AUDITED", "inputs": ["ext"]},
            ],
            "hostile_mutants": {a: {"rc": 1} for a in REQUIRED_AXES},
            "review": {
                "baseline_provided": False,
                "reviewer_attempts": [{"provider": "openai", "status": "QUOTA_DEAD"}],
            },
            "billing": {
                "call_inclusive": True,
                "reserve": 0.001,
                "noise_uncertainty": 0.0001,
                "unbilled_or_modelled_items": [{"name": "sys", "bound": 0.016}],
            },
        }
        berrs = check_ledger(bad_ledger, base_dir=root, receipt_present=False)
        for tag in (
            "STAGED_WITHOUT_RECEIPT",
            "STATUS_LAUNDERING",
            "MISSING_EVIDENCE_BINDING",
            "MISSING_SPECIFICITY_CONTROL",
            "MISSING_RUNTIME_GUARD_MUTANTS",
            "MISSING_COST_MODEL_CITATIONS",
            "BLIND_STRAWMAN_REVIEW",
            "UNREVIEWED_PROMOTION",
            "INSUFFICIENT_RESERVE",
        ):
            if not any(tag in e for e in berrs):
                print(f"SELFTEST FAIL ({tag} not caught): {berrs}")
                return 1

        # Tamper 2: LOG_SHA256_MISMATCH
        bad_log_mut = dict(good_mutants)
        bad_ev = dict(good_mutants["math_perturbation"]["evidence"])
        bad_ev["log_sha256"] = "0" * 64
        bad_log_mut["math_perturbation"] = {"rc": 1, "evidence": bad_ev}
        bl_errs = check_ledger(
            {
                "claims": [{"id": "c1", "status": "LOCAL_MEASURED"}],
                "hostile_mutants": bad_log_mut,
                "specificity_control": good_spec_ctrl,
                "review": {
                    "author_provider": "anthropic",
                    "reviewer_provider": "google",
                    "baseline_provided": True,
                },
                "billing": {"call_inclusive": True, "reserve": 0.01, "noise_uncertainty": 0.001},
            },
            base_dir=root,
        )
        if not any("LOG_SHA256_MISMATCH" in e for e in bl_errs):
            print(f"SELFTEST FAIL (LOG_SHA256_MISMATCH not caught): {bl_errs}")
            return 1

        # Tamper 3: ABS_PATH_LEAK, hex SECRET_HIT, FALSE_INEQUALITY, CROSS_DOC_DRIFT, UNLISTED_FILE, SHA256SUM_MISMATCH, MODEL_NAME_LEAK
        bad_cand = root / "bad_cand"
        bad_cand.mkdir()
        (bad_cand / "submission.json").write_text(
            json.dumps({"claims": [{"score": 90.0}]}), encoding="ascii"
        )
        (bad_cand / "proof.md").write_text(
            "Path: /" + "Users/alice/work\n"
            "Key: 0xabcdef1234567890abcdef1234567890abcdef123456\n"
            "Model: TestModel\n"
            "Uses claude inside prose.\n"
            "| Bad | 88.245615 < 85.000000 |\n"
            "| Drift | <!--RECON src=submission.json ptr=claims[0].score eps=0-->85.0<!--/RECON--> |\n",
            encoding="ascii",
        )
        (bad_cand / "stray.txt").write_text("oops", encoding="ascii")
        (bad_cand / "SHA256SUMS.txt").write_text(
            f"{'f' * 64}  proof.md\n{sha256_file(bad_cand / 'submission.json')}  submission.json\n",
            encoding="ascii",
        )
        cerrs = check_candidate(bad_cand, no_model_names_globs=["proof.md"])
        for tag in (
            "ABS_PATH_LEAK",
            "SECRET_HIT (hex_secret)",
            "MODEL_NAME_LEAK",
            "FALSE_INEQUALITY",
            "CROSS_DOC_DRIFT",
            "SHA256SUM_MISMATCH",
            "UNLISTED_FILE",
        ):
            if not any(tag in e for e in cerrs):
                print(f"SELFTEST FAIL ({tag} not caught): {cerrs}")
                return 1

        # Tamper 4: patch subcommand positive + negative controls
        base = root / "git_base"
        base.mkdir()
        (base / "lib.rs").write_text("fn a() {}\nfn b() {}\nfn anchor() {}\n", encoding="ascii")
        good_patch = root / "good.patch"
        good_patch.write_text(
            "--- a/lib.rs\n+++ b/lib.rs\n"
            "@@ -1,3 +1,4 @@\n"
            " fn a() {}\n"
            " fn b() {}\n"
            " fn anchor() {}\n"
            "+fn kept_lever() {}\n",
            encoding="ascii",
        )
        pr_ok = root / "PATCH_PASS.md"
        pr_ok.write_text(f"VERDICT: PASS\nsha256: {sha256_file(good_patch)}\n", encoding="ascii")
        perrs = check_patch(
            good_patch,
            base,
            receipt_path=pr_ok,
            forbid_paths=["verifier/*"],
            pin_lines=["lib.rs:3:anchor"],
            forbid_added_regex=[r"cast_mut"],
            require_added_regex=[r"kept_lever"],
        )
        if perrs:
            print(f"SELFTEST FAIL (good_patch): {perrs}")
            return 1

        bad_patch = root / "bad.patch"
        bad_patch.write_text(
            "--- a/lib.rs\n+++ b/lib.rs\n"
            "@@ -1,3 +1,4 @@\n"
            "+// shifted\n"
            " fn a() {}\n"
            " fn b() {}\n"
            " fn anchor() {}\n"
            "--- a/verifier/core.rs\n+++ b/verifier/core.rs\n"
            "@@ -0,0 +1 @@\n"
            "+let p = v.as_ptr().cast_mut();\n",
            encoding="ascii",
        )
        # Ensure verifier/core.rs exists for clean apply test
        (base / "verifier").mkdir()
        (base / "verifier" / "core.rs").write_text("", encoding="ascii")
        bperrs = check_patch(
            bad_patch,
            base,
            forbid_paths=["verifier/*"],
            pin_lines=["lib.rs:3:anchor"],
            forbid_added_regex=[r"cast_mut"],
            require_added_regex=[r"kept_lever"],
        )
        for tag in (
            "FORBIDDEN_PATH_TOUCHED",
            "FORBIDDEN_ADDED_PATTERN",
            "DROPPED_MERGE_LEVER",
            "PINNED_LINE_SHIFTED",
        ):
            if not any(tag in e for e in bperrs):
                print(f"SELFTEST FAIL ({tag} not caught): {bperrs}")
                return 1

    print("PASS: refute_gate.py selftest (v2.0: 8/8 suites, 22/22 tamper checks & specificity).")
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print(
            "Usage:\n"
            "  refute_gate.py check <candidate_dir> [--max-bytes N] [--max-file-bytes N] "
            "[--max-files N] [--ledger scope.json] [--receipt REVIEW_PASS.md] "
            "[--binary-glob GLOB] [--allow-non-ascii] [--no-model-names GLOB]\n"
            "  refute_gate.py patch <cand.patch> --base <git_dir> [--max-bytes N] "
            "[--receipt REVIEW.md] [--forbid-path GLOB] [--pin-line FILE:LINE:SUBSTR] "
            "[--forbid-added-regex RE] [--require-added-regex RE]\n"
            "  refute_gate.py selftest",
            file=sys.stderr,
        )
        return 2

    cmd = sys.argv[1]
    if cmd == "selftest":
        return selftest()

    if cmd == "check":
        if len(sys.argv) < 3:
            print("Usage: refute_gate.py check <candidate_dir> [...]", file=sys.stderr)
            return 2
        cand = pathlib.Path(sys.argv[2])
        max_bytes = 1_048_576
        max_file_bytes = 0
        max_files: int | None = None
        ledger_path: pathlib.Path | None = None
        receipt_path: pathlib.Path | None = None
        binary_globs: list[str] = []
        allow_non_ascii = False
        no_model_names_globs: list[str] = []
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
            elif arg == "--binary-glob":
                binary_globs.append(sys.argv[i + 1])
                i += 2
            elif arg == "--allow-non-ascii":
                allow_non_ascii = True
                i += 1
            elif arg == "--no-model-names":
                no_model_names_globs.append(sys.argv[i + 1])
                i += 2
            else:
                print(f"Unknown option: {arg}", file=sys.stderr)
                return 2
        errors = check_candidate(
            cand,
            max_bytes=max_bytes,
            max_file_bytes=max_file_bytes,
            ledger_path=ledger_path,
            max_files=max_files,
            receipt_path=receipt_path,
            binary_globs=binary_globs,
            allow_non_ascii=allow_non_ascii,
            no_model_names_globs=no_model_names_globs,
        )
        label = str(cand)
    elif cmd == "patch":
        if len(sys.argv) < 3:
            print("Usage: refute_gate.py patch <cand.patch> --base <git_dir> [...]", file=sys.stderr)
            return 2
        patch_path = pathlib.Path(sys.argv[2])
        base_dir: pathlib.Path | None = None
        max_bytes = 1_048_576
        receipt_path = None
        forbid_paths: list[str] = []
        pin_lines: list[str] = []
        forbid_added: list[str] = []
        require_added: list[str] = []
        i = 3
        while i < len(sys.argv):
            arg = sys.argv[i]
            if arg == "--base":
                base_dir = pathlib.Path(sys.argv[i + 1])
                i += 2
            elif arg == "--max-bytes":
                max_bytes = int(sys.argv[i + 1])
                i += 2
            elif arg == "--receipt":
                receipt_path = pathlib.Path(sys.argv[i + 1])
                i += 2
            elif arg == "--forbid-path":
                forbid_paths.append(sys.argv[i + 1])
                i += 2
            elif arg == "--pin-line":
                pin_lines.append(sys.argv[i + 1])
                i += 2
            elif arg == "--forbid-added-regex":
                forbid_added.append(sys.argv[i + 1])
                i += 2
            elif arg == "--require-added-regex":
                require_added.append(sys.argv[i + 1])
                i += 2
            else:
                print(f"Unknown option: {arg}", file=sys.stderr)
                return 2
        if base_dir is None:
            print("Missing required --base <git_dir>", file=sys.stderr)
            return 2
        errors = check_patch(
            patch_path,
            base_dir,
            max_bytes=max_bytes,
            receipt_path=receipt_path,
            forbid_paths=forbid_paths,
            pin_lines=pin_lines,
            forbid_added_regex=forbid_added,
            require_added_regex=require_added,
        )
        label = str(patch_path)
    else:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        return 2

    if errors:
        print("FAIL: refute_gate.py found blocking issues:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"PASS: refute_gate.py cleared {label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
