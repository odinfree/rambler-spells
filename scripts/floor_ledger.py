#!/usr/bin/env python3
"""Executable Spell 01 engine (v2.0):
- 3-column Floor Ledger audit with share-to-measured reconciliation
- Computed subtraction-plug check (total_measured vs sum(measured))
- Gap-share dominance gate (veto target iff another bucket owns >80% of total gap)
- Exact Decimal outward rounding, [lo, hi] enclosure, and metric_scope check
- Exact integer round-trip check (int_gates) with required provenance
- >=3-scale toy-mirage slope check with honest SCALE_UNBUILDABLE support

Pure stdlib, zero external dependencies, pure ASCII.
"""

from __future__ import annotations

from decimal import Decimal
import json
import math
import pathlib
import sys
import tempfile


def _dec(val) -> Decimal:
    return Decimal(str(val))


def audit_data(spec: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    lines: list[str] = []

    name = str(spec.get("name", "unnamed"))
    target_delta = spec.get("target_delta_bits")
    buckets = spec.get("buckets")
    proposed = spec.get("proposed_targets") or []

    if not isinstance(buckets, list) or not buckets:
        return ["MISSING_BUCKETS: spec.buckets must be a non-empty list"], []

    share_sum = 0.0
    total_measured = 0.0
    total_gap = 0.0
    by_name: dict[str, dict] = {}
    for b in buckets:
        bname = str(b.get("name", "")).strip()
        if not bname:
            errors.append("BUCKET_MISSING_NAME")
            continue
        if b.get("plugged") or b.get("method") == "subtraction":
            errors.append(
                f"SUBTRACTION_PLUG: bucket '{bname}' must be measured or proved, not plugged"
            )
        share = float(b["share"])
        if not (0.0 <= share <= 1.0):
            errors.append(f"BAD_SHARE: bucket '{bname}' share={share} outside [0, 1]")
        measured = float(b["measured"])
        formula = float(b["formula"])
        floor = float(b["floor"])
        if measured < 0.0:
            errors.append(f"BAD_MEASURED: bucket '{bname}' measured={measured} < 0")
        if floor > measured + 1e-9:
            errors.append(
                f"FLOOR_EXCEEDS_MEASURED: '{bname}' floor={floor} > measured={measured}"
            )
        gap = max(0.0, measured - floor)
        share_sum += share
        total_measured += measured
        total_gap += gap
        by_name[bname] = {
            "share": share,
            "measured": measured,
            "formula": formula,
            "floor": floor,
            "gap": gap,
        }

    if total_measured <= 0.0:
        errors.append(f"BAD_MEASURED_TOTAL: sum(measured)={total_measured} <= 0")
    else:
        for bname, info in by_name.items():
            actual_share = info["measured"] / total_measured
            if abs(info["share"] - actual_share) > 0.02:
                errors.append(
                    f"SHARE_MEASURED_MISMATCH: bucket '{bname}' declared share="
                    f"{info['share']:.4f} vs measured/total={actual_share:.4f} (tol 0.02)"
                )

    if spec.get("total_measured") is not None:
        declared_total = float(spec["total_measured"])
        denom = max(1e-12, abs(declared_total))
        if abs(total_measured - declared_total) / denom > 0.01:
            errors.append(
                f"SUBTRACTION_PLUG_DRIFT: sum(measured)={total_measured:.6g} vs "
                f"declared total_measured={declared_total:.6g} (>1% drift)"
            )

    if abs(share_sum - 1.0) > 0.005:
        errors.append(
            f"SHARE_SUM_DRIFT: sum={share_sum:.6f} (must be within 0.005 of 1.000)"
        )

    lines.append(f"# Floor Ledger Audit: {name}")
    lines.append("")
    lines.append(
        "| Bucket | Share | Measured | Formula | Certified Floor | Unowned Gap | "
        "Gap Share | Amdahl 0-Cost Delta | Target Gate |"
    )
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")

    for bname, info in by_name.items():
        s = info["share"]
        gshare = (info["gap"] / total_gap) if total_gap > 0.0 else 0.0
        amdahl = math.log2(1.0 - s) if s < 1.0 else float("-inf")
        if target_delta is not None:
            td = float(target_delta)
            gate = "PASS_AMDAHL" if amdahl <= td else "KILL_AMDAHL"
        else:
            gate = "-"
        amdahl_str = f"{amdahl:+.4f} b" if math.isfinite(amdahl) else "-inf"
        lines.append(
            f"| {bname} | {s*100:5.2f}% | {info['measured']:.4g} | {info['formula']:.4g} | "
            f"{info['floor']:.4g} | {info['gap']:.4g} | {gshare*100:5.2f}% | {amdahl_str} | {gate} |"
        )

    for pname in proposed:
        pname = str(pname)
        if pname not in by_name:
            errors.append(f"UNKNOWN_PROPOSED_TARGET: '{pname}'")
            continue
        pinfo = by_name[pname]
        if target_delta is not None:
            td = float(target_delta)
            amdahl = math.log2(1.0 - pinfo["share"]) if pinfo["share"] < 1.0 else float("-inf")
            if amdahl > td:
                errors.append(
                    f"KILL_AMDAHL: proposed '{pname}' (share={pinfo['share']*100:.2f}%) "
                    f"0-cost ceiling {amdahl:+.4f} b misses target {td:+.4f} b"
                )
        if total_gap > 0.0:
            max_other_name = ""
            max_other_gap = 0.0
            for k, info in by_name.items():
                if k == pname:
                    continue
                if info["gap"] > max_other_gap:
                    max_other_gap = info["gap"]
                    max_other_name = k
            if max_other_gap > 0.80 * total_gap:
                errors.append(
                    f"DOMINANCE_VIOLATION: proposed '{pname}' (gap={pinfo['gap']:.4g}) "
                    f"vetoed because '{max_other_name}' owns "
                    f"{(max_other_gap / total_gap) * 100:.2f}% (>80%) of total unowned gap"
                )

    # Optional Decimal outward rounding, enclosure, and metric_scope checks.
    enclosures = spec.get("enclosures")
    if enclosures is not None:
        if not isinstance(enclosures, list):
            errors.append("BAD_ENCLOSURES: spec.enclosures must be a list")
        else:
            for i, enc in enumerate(enclosures):
                if not isinstance(enc, dict):
                    errors.append(f"BAD_ENCLOSURE_ENTRY: enclosures[{i}] must be an object")
                    continue
                ename = str(enc.get("name", f"enclosures[{i}]"))
                lo = _dec(enc["exact_lo"]) if enc.get("exact_lo") is not None else None
                hi = _dec(enc["exact_hi"]) if enc.get("exact_hi") is not None else None
                if enc.get("published_lower") is not None and lo is not None:
                    pub_lo = _dec(enc["published_lower"])
                    if pub_lo > lo:
                        errors.append(
                            f"ROUND_UP_LOWER_BOUND: '{ename}' published_lower={pub_lo} > exact_lo={lo}"
                        )
                if enc.get("claim") is not None and lo is not None and hi is not None:
                    claim = _dec(enc["claim"])
                    if not (lo <= claim <= hi):
                        errors.append(
                            f"ENCLOSURE_VIOLATION: '{ename}' claim={claim} outside [{lo}, {hi}]"
                        )
                mscope = enc.get("metric_scope")
                if (
                    mscope is not None
                    and str(mscope) != "full_run"
                    and enc.get("delta_vs_baseline") is not None
                ):
                    errors.append(
                        f"METRIC_SCOPE_MIXING: '{ename}' metric_scope='{mscope}' "
                        "cannot carry a full-run delta_vs_baseline"
                    )

    # Optional exact integer round-trip checks.
    if "int_gates" in spec:
        int_gates = spec.get("int_gates")
        if not isinstance(int_gates, list) or not int_gates:
            errors.append("EMPTY_INT_GATES: int_gates must be a non-empty list when present")
        else:
            for i, g in enumerate(int_gates):
                if not isinstance(g, dict):
                    errors.append(f"BAD_INT_GATE: int_gates[{i}] must be an object")
                    continue
                gname = str(g.get("name", f"int_gates[{i}]"))
                source = str(g.get("source", "")).strip()
                if not source:
                    errors.append(
                        f"UNSOURCED_INT_GATE: '{gname}' lacks file:line or command provenance"
                    )
                lhs = g.get("lhs")
                if not isinstance(lhs, list) or len(lhs) != 2:
                    errors.append(f"BAD_INT_GATE_LHS: '{gname}' lhs must be [int, int]")
                    continue
                a = int(lhs[0])
                b = int(lhs[1])
                bar = int(g["bar"])
                if a * b > bar:
                    errors.append(
                        f"INT_ROUNDTRIP_VIOLATION: '{gname}' {a} * {b} = {a * b} > {bar}"
                    )
                if g.get("tight") is True and a * (b + 1) <= bar:
                    errors.append(
                        f"INT_ROUNDTRIP_NOT_TIGHT: '{gname}' {a} * ({b} + 1) = {a * (b + 1)} <= {bar}"
                    )

    return errors, lines


def slope_data(spec: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    lines: list[str] = []

    name = str(spec.get("name", "unnamed"))
    points = spec.get("points")
    unbuildable = str(spec.get("scale_unbuildable_reason", "")).strip()

    if not isinstance(points, list) or len(points) < 3:
        if unbuildable:
            lines.append(f"# Multi-Scale Slope Check: {name}")
            lines.append(f"- points: {len(points) if isinstance(points, list) else 0}")
            lines.append(f"- Status: SCALE_UNBUILDABLE ({unbuildable})")
            return [], lines
        return ["INSUFFICIENT_SCALES: need >= 3 scale points to detect toy mirages"], []

    pts = sorted(
        [(float(p["log2_scale"]), float(p["delta_vs_anchor"]), str(p.get("label", ""))) for p in points],
        key=lambda x: x[0],
    )
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    denom = sum((x - mx) ** 2 for x in xs)
    if denom <= 0.0:
        return ["DEGENERATE_SCALES: log2_scale values are identical"], []

    ols_slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom
    end_slope = (ys[-1] - ys[0]) / (xs[-1] - xs[0])

    lines.append(f"# Multi-Scale Slope Check: {name}")
    lines.append(f"- points: {len(pts)}")
    lines.append(f"- ols_slope (delta / bit log2_scale): {ols_slope:+.4f}")
    lines.append(f"- endpoint_slope: {end_slope:+.4f}")
    lines.append(f"- smallest scale ({pts[0][2] or xs[0]}): {ys[0]:+.4f}")
    lines.append(f"- largest scale ({pts[-1][2] or xs[-1]}): {ys[-1]:+.4f}")

    if ys[0] < 0.0 and (ols_slope > 0.0 or ys[-1] >= 0.0):
        errors.append(
            f"TOY_MIRAGE: small scale looked better ({ys[0]:+.4f}) "
            f"but slope={ols_slope:+.4f} and largest scale={ys[-1]:+.4f}"
        )
    elif ys[-1] > 0.0:
        errors.append(f"DOMINATED_AT_SCALE: largest scale delta={ys[-1]:+.4f} > 0")

    return errors, lines


def selftest() -> int:
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)

        # Good audit (consistent share/measured + enclosures + int_gates)
        good_audit = {
            "name": "good",
            "target_delta_bits": -0.5,
            "total_measured": 100.0,
            "proposed_targets": ["main"],
            "buckets": [
                {"name": "main", "share": 0.70, "measured": 70.0, "formula": 68.0, "floor": 20.0},
                {"name": "aux", "share": 0.30, "measured": 30.0, "formula": 30.0, "floor": 20.0},
            ],
            "enclosures": [
                {
                    "name": "headline",
                    "exact_lo": "2.622927914",
                    "exact_hi": "2.622928500",
                    "published_lower": "2.622927",
                    "claim": "2.622928000",
                    "metric_scope": "full_run",
                    "delta_vs_baseline": "-0.12",
                }
            ],
            "int_gates": [
                {"name": "budget_cap", "lhs": [973, 808838], "bar": 787000000, "source": "spec.md:12", "tight": True}
            ],
        }
        errs, _ = audit_data(good_audit)
        if errs:
            print(f"SELFTEST FAIL (good_audit): {errs}")
            return 1

        # Specificity test: 51% bucket already at floor must NOT veto a 19% bucket with real gap
        spec_dom = {
            "name": "gap_share_specificity",
            "target_delta_bits": -0.1,
            "proposed_targets": ["mid"],
            "buckets": [
                {"name": "big_at_floor", "share": 0.51, "measured": 51.0, "formula": 51.0, "floor": 51.0},
                {"name": "mid", "share": 0.19, "measured": 19.0, "formula": 19.0, "floor": 5.0},
                {"name": "rest", "share": 0.30, "measured": 30.0, "formula": 30.0, "floor": 28.0},
            ],
        }
        errs, _ = audit_data(spec_dom)
        if errs:
            print(f"SELFTEST FAIL (gap_share_specificity): {errs}")
            return 1

        # Tamper 1: SHARE_MEASURED_MISMATCH (old buggy fixture 0.70/0.30 vs 10/3)
        bad_share = {
            "name": "bad_share",
            "buckets": [
                {"name": "main", "share": 0.70, "measured": 10.0, "formula": 9.0, "floor": 4.0},
                {"name": "aux", "share": 0.30, "measured": 3.0, "formula": 3.0, "floor": 2.0},
            ],
        }
        if not any("SHARE_MEASURED_MISMATCH" in e for e in audit_data(bad_share)[0]):
            print("SELFTEST FAIL (SHARE_MEASURED_MISMATCH not caught)")
            return 1

        # Tamper 2: SUBTRACTION_PLUG_DRIFT
        bad_drift = {
            "name": "plug_drift",
            "total_measured": 100.0,
            "buckets": [
                {"name": "a", "share": 0.60, "measured": 54.0, "formula": 54.0, "floor": 20.0},
                {"name": "b", "share": 0.40, "measured": 36.0, "formula": 36.0, "floor": 20.0},
            ],
        }
        if not any("SUBTRACTION_PLUG_DRIFT" in e for e in audit_data(bad_drift)[0]):
            print("SELFTEST FAIL (SUBTRACTION_PLUG_DRIFT not caught)")
            return 1

        # Tamper 3: Amdahl ceiling fail
        bad_amdahl = {
            "name": "amdahl",
            "target_delta_bits": -2.32,
            "proposed_targets": ["ntt"],
            "buckets": [
                {"name": "ntt", "share": 0.69, "measured": 69.0, "formula": 69.0, "floor": 20.0},
                {"name": "leaves", "share": 0.31, "measured": 31.0, "formula": 31.0, "floor": 10.0},
            ],
        }
        if not any("KILL_AMDAHL" in e for e in audit_data(bad_amdahl)[0]):
            print("SELFTEST FAIL (KILL_AMDAHL not caught)")
            return 1

        # Tamper 4: Gap-share dominance violation (huge owns 40/49 = 81.6% > 80% of gap)
        bad_dom = {
            "name": "dom",
            "target_delta_bits": -0.05,
            "proposed_targets": ["tiny"],
            "buckets": [
                {"name": "huge", "share": 0.90, "measured": 90.0, "formula": 90.0, "floor": 50.0},
                {"name": "tiny", "share": 0.10, "measured": 10.0, "formula": 10.0, "floor": 1.0},
            ],
        }
        if not any("DOMINANCE_VIOLATION" in e for e in audit_data(bad_dom)[0]):
            print("SELFTEST FAIL (DOMINANCE_VIOLATION not caught)")
            return 1

        # Tamper 5: Subtraction plug
        bad_plug = {
            "name": "plug",
            "buckets": [
                {"name": "a", "share": 0.60, "measured": 6.0, "formula": 6.0, "floor": 4.0},
                {"name": "b", "share": 0.40, "measured": 4.0, "formula": 4.0, "floor": 2.0, "method": "subtraction"},
            ],
        }
        if not any("SUBTRACTION_PLUG" in e for e in audit_data(bad_plug)[0]):
            print("SELFTEST FAIL (SUBTRACTION_PLUG not caught)")
            return 1

        # Tamper 6: Decimal outward rounding, enclosure, and metric_scope mixing
        bad_enc = {
            "name": "enc_tampers",
            "buckets": [{"name": "a", "share": 1.0, "measured": 10.0, "formula": 10.0, "floor": 5.0}],
            "enclosures": [
                {"name": "rup", "exact_lo": "2.622927914", "exact_hi": "2.622929", "published_lower": "2.622928"},
                {"name": "out", "exact_lo": "1.0", "exact_hi": "2.0", "claim": "2.5"},
                {"name": "mix", "metric_scope": "substage", "delta_vs_baseline": "-2.9"},
            ],
        }
        eerrs = audit_data(bad_enc)[0]
        for tag in ("ROUND_UP_LOWER_BOUND", "ENCLOSURE_VIOLATION", "METRIC_SCOPE_MIXING"):
            if not any(tag in e for e in eerrs):
                print(f"SELFTEST FAIL ({tag} not caught): {eerrs}")
                return 1

        # Tamper 7: Integer round-trip off-by-one and unsourced bare literal
        bad_int = {
            "name": "int_tampers",
            "buckets": [{"name": "a", "share": 1.0, "measured": 10.0, "formula": 10.0, "floor": 5.0}],
            "int_gates": [
                {"name": "off1", "lhs": [973, 808839], "bar": 787000000, "source": "spec.md:12"},
                {"name": "nosrc", "lhs": [2, 3], "bar": 10, "source": ""},
            ],
        }
        ierrs = audit_data(bad_int)[0]
        for tag in ("INT_ROUNDTRIP_VIOLATION", "UNSOURCED_INT_GATE"):
            if not any(tag in e for e in ierrs):
                print(f"SELFTEST FAIL ({tag} not caught): {ierrs}")
                return 1

        # Tamper 8: Toy mirage slope
        bad_slope = {
            "name": "gjl_mirage",
            "points": [
                {"label": "u78", "log2_scale": 6.29, "delta_vs_anchor": -8.8},
                {"label": "u202", "log2_scale": 7.66, "delta_vs_anchor": -8.2},
                {"label": "u810", "log2_scale": 9.66, "delta_vs_anchor": -7.0},
                {"label": "prod", "log2_scale": 62.1, "delta_vs_anchor": 61.1},
            ],
        }
        if not any("TOY_MIRAGE" in e for e in slope_data(bad_slope)[0]):
            print("SELFTEST FAIL (TOY_MIRAGE not caught)")
            return 1

        # Good slope + honest SCALE_UNBUILDABLE
        good_slope = {
            "name": "real_win",
            "points": [
                {"label": "s1", "log2_scale": 8, "delta_vs_anchor": -4.0},
                {"label": "s2", "log2_scale": 10, "delta_vs_anchor": -6.0},
                {"label": "s3", "log2_scale": 12, "delta_vs_anchor": -8.0},
            ],
        }
        if slope_data(good_slope)[0]:
            print("SELFTEST FAIL (good_slope)")
            return 1

        unbuild_errs, unbuild_lines = slope_data(
            {"name": "unbuildable", "points": [], "scale_unbuildable_reason": "min legal degree is 64"}
        )
        if unbuild_errs or not any("SCALE_UNBUILDABLE" in l for l in unbuild_lines):
            print(f"SELFTEST FAIL (SCALE_UNBUILDABLE): {unbuild_errs} {unbuild_lines}")
            return 1

        _ = tmp

    print("PASS: floor_ledger.py selftest (13/13 checks incl. 11 tamper kills & gap-share specificity).")
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: floor_ledger.py <audit|slope|selftest> [spec.json]", file=sys.stderr)
        return 2
    cmd = sys.argv[1]
    if cmd == "selftest":
        return selftest()
    if len(sys.argv) < 3:
        print(f"Usage: floor_ledger.py {cmd} <spec.json>", file=sys.stderr)
        return 2
    spec = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="ascii"))
    if cmd == "audit":
        errors, lines = audit_data(spec)
    elif cmd == "slope":
        errors, lines = slope_data(spec)
    else:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        return 2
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
