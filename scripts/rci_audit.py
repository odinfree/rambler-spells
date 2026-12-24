#!/usr/bin/env python3
"""Executable Intent-Focused RCI (Review -> Critique -> Improve) audit engine.

Checks a structured RCI audit spec JSON across 4 Intent Pillars (fail-closed):
1. Goal Intent Alignment (intent): non-empty mission_intent & target_metric,
   valid mode ('burn' or 'defense'), and Burn anti-polish gate (>=2 dims
   changed and >=5% estimated relative gain).
2. Cost-Model & Rule Spirit (cost_model_intent): no uncharged offloads
   (passive-wire apertures, external shared ROMs, >address-width lookups),
   all transfers and cold builds billed inside scored metric, per-node memory
   within cap, and disclosure never treated as a waiver.
3. End-to-End Reality (reality_checks): contiguous zero-shim pipeline chain
   (not isolated kernel pairs), all declared CLI/schema modes exit rc=0,
   staged dir_sha256 bound to receipt, and no unverified acceptance.
4. RCI Convergence (rci_rounds): >=1 non-author round, strictly increasing
   round numbers, explicit author/reviewer providers (with PARTIAL_INDEPENDENCE
   + waiver_reason on same-vendor fallback), every opened blocker closed, and
   intent_gaps_open == 0 on the final round.

Pure stdlib, zero external dependencies, pure ASCII.
"""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile

VALID_MODES = {"burn", "defense"}


def audit_rci(spec: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    lines: list[str] = []

    name = str(spec.get("name", "unnamed"))
    lines.append(f"# Intent-Focused RCI Audit: {name}")
    lines.append("")

    # Pillar 1: Goal Intent Alignment
    intent = spec.get("intent")
    if not isinstance(intent, dict):
        errors.append("MISSING_INTENT_BLOCK: spec.intent must be an object")
        intent = {}
    mission = str(intent.get("mission_intent", "")).strip()
    metric = str(intent.get("target_metric", "")).strip()
    mode = str(intent.get("mode", "")).strip().lower()
    if not mission:
        errors.append("MISSING_MISSION_INTENT: intent.mission_intent must be non-empty")
    if not metric:
        errors.append("MISSING_TARGET_METRIC: intent.target_metric must be non-empty")
    if mode not in VALID_MODES:
        errors.append(f"BAD_INTENT_MODE: intent.mode='{mode}' (expected 'burn' or 'defense')")
    elif mode == "burn":
        dims = int(intent.get("architecture_dims_changed", 0))
        gain_pct = float(intent.get("estimated_rel_gain_pct", 0.0))
        if dims < 2 or gain_pct < 5.0:
            errors.append(
                f"BURN_DISGUISED_POLISH: mode='burn' requires architecture_dims_changed>=2 "
                f"(got {dims}) and estimated_rel_gain_pct>=5.0 (got {gain_pct})"
            )

    # Pillar 2: Cost-Model & Rule Spirit
    cm = spec.get("cost_model_intent")
    if not isinstance(cm, dict):
        errors.append("MISSING_COST_MODEL_INTENT: spec.cost_model_intent must be an object")
        cm = {}
    if cm.get("no_uncharged_offload") is not True:
        errors.append(
            "UNCHARGED_OFFLOAD: cost_model_intent.no_uncharged_offload must be true "
            "(no passive-wire apertures, external shared ROMs, or unbilled >addr-width lookups)"
        )
    if cm.get("all_transfers_and_build_billed") is not True:
        errors.append(
            "UNBILLED_TRANSFERS_OR_BUILD: cost_model_intent.all_transfers_and_build_billed "
            "must be true (charge hops, transfers, and cold table/preproc builds inside E[W])"
        )
    if cm.get("per_node_memory_within_cap") is not True:
        errors.append(
            "NODE_MEMORY_CAP_VIOLATION: cost_model_intent.per_node_memory_within_cap must be true"
        )
    if cm.get("disclosure_not_used_as_waiver") is not True:
        errors.append(
            "DISCLOSURE_AS_WAIVER: cost_model_intent.disclosure_not_used_as_waiver must be true "
            "(documenting an unbilled mechanism never waives protected cost-model rules)"
        )

    # Pillar 3: End-to-End Reality
    rc = spec.get("reality_checks")
    if not isinstance(rc, dict):
        errors.append("MISSING_REALITY_CHECKS: spec.reality_checks must be an object")
        rc = {}
    if rc.get("contiguous_zero_shim_chain") is not True:
        errors.append(
            "NON_CONTIGUOUS_CHAIN: reality_checks.contiguous_zero_shim_chain must be true "
            "(chain real billed kernels end-to-end without glue shims or isolated pair mocks)"
        )
    if rc.get("all_declared_modes_rc0") is not True:
        errors.append(
            "UNTESTED_DECLARED_MODES: reality_checks.all_declared_modes_rc0 must be true "
            "(every declared CLI/schema mode must exit rc=0)"
        )
    if rc.get("staged_dir_sha256_matches_receipt") is not True:
        errors.append(
            "UNBOUND_STAGED_HASH: reality_checks.staged_dir_sha256_matches_receipt must be true "
            "(bind exact staged directory dir_sha256 to REVIEW_PASS receipt)"
        )
    if rc.get("no_unverified_acceptance") is not True:
        errors.append(
            "PREMATURE_ACCEPTANCE_CLAIM: reality_checks.no_unverified_acceptance must be true "
            "(never treat validating/queued/review as accepted)"
        )

    # Pillar 4: RCI Convergence
    rounds = spec.get("rci_rounds")
    if not isinstance(rounds, list) or not rounds:
        errors.append("MISSING_RCI_ROUNDS: spec.rci_rounds must contain >= 1 round")
        rounds = []

    opened_blockers: set[str] = set()
    closed_blockers: set[str] = set()
    prev_num: int | None = None
    final_gaps = 0

    for i, r in enumerate(rounds):
        if not isinstance(r, dict):
            errors.append(f"BAD_RCI_ROUND: rci_rounds[{i}] must be an object")
            continue
        rnum = r.get("round")
        if not isinstance(rnum, int) or isinstance(rnum, bool):
            errors.append(f"BAD_RCI_ROUND_NUMBER: rci_rounds[{i}].round must be an int")
        elif prev_num is not None and rnum <= prev_num:
            errors.append(
                f"NON_MONOTONIC_RCI_ROUND: rci_rounds[{i}].round={rnum} <= previous {prev_num}"
            )
        else:
            prev_num = rnum

        role = str(r.get("reviewer_role", "")).strip().lower()
        if not role or role == "author":
            errors.append(
                f"SELF_REVIEW_RCI: rci_rounds[{i}] reviewer_role='{role or 'empty'}' "
                "must be an independent non-author role"
            )

        ap = str(r.get("author_provider", "")).strip()
        rp = str(r.get("reviewer_provider", "")).strip()
        if not ap or not rp:
            errors.append(
                f"MISSING_RCI_PROVIDERS: rci_rounds[{i}] must declare author_provider "
                "and reviewer_provider"
            )
        elif ap.lower() == rp.lower():
            indep = str(r.get("independence", "")).strip()
            waiver = str(r.get("waiver_reason", "")).strip()
            if indep != "PARTIAL_INDEPENDENCE" or not waiver:
                errors.append(
                    f"UNMARKED_SAME_VENDOR_RCI: rci_rounds[{i}] requires "
                    "independence='PARTIAL_INDEPENDENCE' and non-empty waiver_reason"
                )

        bf = r.get("blockers_found")
        bc = r.get("blockers_closed")
        if not isinstance(bf, list) or not isinstance(bc, list):
            errors.append(
                f"BAD_RCI_BLOCKER_LIST: rci_rounds[{i}] blockers_found/blockers_closed "
                "must be lists"
            )
        else:
            for b in bf:
                opened_blockers.add(str(b))
            for b in bc:
                closed_blockers.add(str(b))

        gaps = r.get("intent_gaps_open")
        if not isinstance(gaps, int) or isinstance(gaps, bool) or gaps < 0:
            errors.append(
                f"BAD_RCI_INTENT_GAPS: rci_rounds[{i}].intent_gaps_open must be a non-negative int"
            )
        elif i == len(rounds) - 1:
            final_gaps = gaps

    unresolved = sorted(opened_blockers - closed_blockers)
    for b in unresolved:
        errors.append(f"UNRESOLVED_RCI_BLOCKER: blocker '{b}' opened but never closed")
    if rounds and final_gaps > 0:
        errors.append(f"OPEN_INTENT_GAP: final RCI round still has intent_gaps_open={final_gaps}")

    lines.append(f"- mode: {mode or 'missing'}")
    lines.append(f"- rounds: {len(rounds)}")
    lines.append(f"- blockers opened/closed: {len(opened_blockers)}/{len(closed_blockers)}")
    lines.append(f"- final intent_gaps_open: {final_gaps}")
    return errors, lines


def _good_spec() -> dict:
    return {
        "name": "good-burn-rci",
        "intent": {
            "mission_intent": "Cut total expected scalar work under strict flat-64 private-RAM rules.",
            "target_metric": "time_log2",
            "mode": "burn",
            "architecture_dims_changed": 2,
            "estimated_rel_gain_pct": 8.5,
        },
        "cost_model_intent": {
            "no_uncharged_offload": True,
            "all_transfers_and_build_billed": True,
            "per_node_memory_within_cap": True,
            "disclosure_not_used_as_waiver": True,
        },
        "reality_checks": {
            "contiguous_zero_shim_chain": True,
            "all_declared_modes_rc0": True,
            "staged_dir_sha256_matches_receipt": True,
            "no_unverified_acceptance": True,
        },
        "rci_rounds": [
            {
                "round": 1,
                "reviewer_role": "cold_read_refuter",
                "author_provider": "anthropic",
                "reviewer_provider": "google",
                "blockers_found": ["B1", "B2"],
                "blockers_closed": [],
                "intent_gaps_open": 1,
            },
            {
                "round": 2,
                "reviewer_role": "cold_read_refuter",
                "author_provider": "anthropic",
                "reviewer_provider": "google",
                "blockers_found": [],
                "blockers_closed": ["B1", "B2"],
                "intent_gaps_open": 0,
            },
        ],
    }


def selftest() -> int:
    # 1. Clean cross-vendor pass
    errs, _ = audit_rci(_good_spec())
    if errs:
        print(f"SELFTEST FAIL (good): {errs}")
        return 1

    # 2. Clean documented same-vendor PARTIAL_INDEPENDENCE pass
    partial = _good_spec()
    partial["intent"]["mode"] = "defense"
    partial["intent"]["architecture_dims_changed"] = 0
    partial["intent"]["estimated_rel_gain_pct"] = 1.2
    for r in partial["rci_rounds"]:
        r["reviewer_provider"] = "anthropic"
        r["independence"] = "PARTIAL_INDEPENDENCE"
        r["waiver_reason"] = "Other vendor unavailable; logged waiver."
    perrs, _ = audit_rci(partial)
    if perrs:
        print(f"SELFTEST FAIL (partial): {perrs}")
        return 1

    # 3. Hostile tamper kills (11 distinct intent violations)
    cases = [
        ("BURN_DISGUISED_POLISH", lambda s: s["intent"].update({"architecture_dims_changed": 1, "estimated_rel_gain_pct": 1.0})),
        ("UNCHARGED_OFFLOAD", lambda s: s["cost_model_intent"].update({"no_uncharged_offload": False})),
        ("UNBILLED_TRANSFERS_OR_BUILD", lambda s: s["cost_model_intent"].update({"all_transfers_and_build_billed": False})),
        ("NODE_MEMORY_CAP_VIOLATION", lambda s: s["cost_model_intent"].update({"per_node_memory_within_cap": False})),
        ("DISCLOSURE_AS_WAIVER", lambda s: s["cost_model_intent"].update({"disclosure_not_used_as_waiver": False})),
        ("NON_CONTIGUOUS_CHAIN", lambda s: s["reality_checks"].update({"contiguous_zero_shim_chain": False})),
        ("UNTESTED_DECLARED_MODES", lambda s: s["reality_checks"].update({"all_declared_modes_rc0": False})),
        ("UNBOUND_STAGED_HASH", lambda s: s["reality_checks"].update({"staged_dir_sha256_matches_receipt": False})),
        ("UNRESOLVED_RCI_BLOCKER", lambda s: s["rci_rounds"][1].update({"blockers_closed": ["B1"]})),
        ("OPEN_INTENT_GAP", lambda s: s["rci_rounds"][1].update({"intent_gaps_open": 1})),
        ("SELF_REVIEW_RCI", lambda s: s["rci_rounds"][1].update({"reviewer_role": "author"})),
    ]
    for tag, mutate in cases:
        s = _good_spec()
        mutate(s)
        merrs, _ = audit_rci(s)
        if not any(tag in e for e in merrs):
            print(f"SELFTEST FAIL ({tag} not caught): {merrs}")
            return 1

    # 4. File round-trip sanity check
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "rci.json"
        p.write_text(json.dumps(_good_spec()), encoding="ascii")
        ferrs, _ = audit_rci(json.loads(p.read_text(encoding="ascii")))
        if ferrs:
            print(f"SELFTEST FAIL (file roundtrip): {ferrs}")
            return 1

    print(f"PASS: rci_audit.py selftest (4/4 suites, {len(cases)}/{len(cases)} tamper kills).")
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: rci_audit.py <audit|selftest> [spec.json]", file=sys.stderr)
        return 2
    cmd = sys.argv[1]
    if cmd == "selftest":
        return selftest()
    if cmd != "audit" or len(sys.argv) < 3:
        print("Usage: rci_audit.py audit <spec.json>", file=sys.stderr)
        return 2
    spec = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="ascii"))
    errors, lines = audit_rci(spec)
    if lines:
        print("\n".join(lines))
    if errors:
        print("\nFAIL:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("\nPASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
