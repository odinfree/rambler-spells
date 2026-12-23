#!/usr/bin/env python3
"""Executable Spell 01 engine: 3-column Floor Ledger, Amdahl 0-cost ceiling,
dominance-first gate, and >=3-scale toy-mirage slope check.

Pure stdlib, zero external dependencies, pure ASCII.
"""

from __future__ import annotations

import json
import math
import pathlib
import sys
import tempfile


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
    has_big_gap = False
    by_name: dict[str, dict] = {}
    for b in buckets:
        bname = str(b.get("name", ""))
        if not bname:
            errors.append("BUCKET_MISSING_NAME")
            continue
        if b.get("plugged") or b.get("method") == "subtraction":
            errors.append(f"SUBTRACTION_PLUG: bucket '{bname}' must be measured or proved, not plugged")
        share = float(b["share"])
        if not (0.0 <= share <= 1.0):
            errors.append(f"BAD_SHARE: bucket '{bname}' share={share} outside [0, 1]")
        share_sum += share
        measured = float(b["measured"])
        formula = float(b["formula"])
        floor = float(b["floor"])
        if floor > measured + 1e-9:
            errors.append(f"FLOOR_EXCEEDS_MEASURED: '{bname}' floor={floor} > measured={measured}")
        gap = max(0.0, measured - floor)
        if share > 0.50 and gap > 0.0:
            has_big_gap = True
        by_name[bname] = {
            "share": share,
            "measured": measured,
            "formula": formula,
            "floor": floor,
            "gap": gap,
        }

    if abs(share_sum - 1.0) > 0.005:
        errors.append(f"SHARE_SUM_DRIFT: sum={share_sum:.6f} (must be within 0.005 of 1.000)")

    lines.append(f"# Floor Ledger Audit: {name}")
    lines.append("")
    lines.append("| Bucket | Share | Measured | Formula | Certified Floor | Unowned Gap | Amdahl 0-Cost Delta | Target Gate |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |")

    for bname, info in by_name.items():
        s = info["share"]
        amdahl = math.log2(1.0 - s) if s < 1.0 else float("-inf")
        if target_delta is not None:
            td = float(target_delta)
            gate = "PASS_AMDAHL" if amdahl <= td else "KILL_AMDAHL"
        else:
            gate = "-"
        amdahl_str = f"{amdahl:+.4f} b" if math.isfinite(amdahl) else "-inf"
        lines.append(
            f"| {bname} | {s*100:5.2f}% | {info['measured']:.4g} | {info['formula']:.4g} | "
            f"{info['floor']:.4g} | {info['gap']:.4g} | {amdahl_str} | {gate} |"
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
        if pinfo["share"] < 0.20 and has_big_gap:
            errors.append(
                f"DOMINANCE_VIOLATION: proposed '{pname}' targets <20% bucket "
                f"({pinfo['share']*100:.2f}%) while a >50% bucket has unowned gap"
            )

    return errors, lines


def slope_data(spec: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    lines: list[str] = []

    name = str(spec.get("name", "unnamed"))
    points = spec.get("points")
    if not isinstance(points, list) or len(points) < 3:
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

        good_audit = {
            "name": "good",
            "target_delta_bits": -0.5,
            "proposed_targets": ["main"],
            "buckets": [
                {"name": "main", "share": 0.70, "measured": 10.0, "formula": 9.0, "floor": 4.0},
                {"name": "aux", "share": 0.30, "measured": 3.0, "formula": 3.0, "floor": 2.0},
            ],
        }
        errs, _ = audit_data(good_audit)
        if errs:
            print(f"SELFTEST FAIL (good_audit): {errs}")
            return 1

        # Tamper 1: Amdahl ceiling fail
        bad_amdahl = {
            "name": "amdahl",
            "target_delta_bits": -2.32,
            "proposed_targets": ["ntt"],
            "buckets": [
                {"name": "ntt", "share": 0.69, "measured": 69.0, "formula": 69.0, "floor": 20.0},
                {"name": "leaves", "share": 0.31, "measured": 31.0, "formula": 31.0, "floor": 10.0},
            ],
        }
        errs, _ = audit_data(bad_amdahl)
        if not any("KILL_AMDAHL" in e for e in errs):
            print(f"SELFTEST FAIL (bad_amdahl not caught): {errs}")
            return 1

        # Tamper 2: Dominance violation
        bad_dom = {
            "name": "dom",
            "target_delta_bits": -0.05,
            "proposed_targets": ["tiny"],
            "buckets": [
                {"name": "huge", "share": 0.90, "measured": 90.0, "formula": 90.0, "floor": 50.0},
                {"name": "tiny", "share": 0.10, "measured": 10.0, "formula": 10.0, "floor": 1.0},
            ],
        }
        errs, _ = audit_data(bad_dom)
        if not any("DOMINANCE_VIOLATION" in e for e in errs):
            print(f"SELFTEST FAIL (bad_dom not caught): {errs}")
            return 1

        # Tamper 3: Subtraction plug
        bad_plug = {
            "name": "plug",
            "buckets": [
                {"name": "a", "share": 0.60, "measured": 6.0, "formula": 6.0, "floor": 4.0},
                {"name": "b", "share": 0.40, "measured": 4.0, "formula": 4.0, "floor": 2.0, "method": "subtraction"},
            ],
        }
        errs, _ = audit_data(bad_plug)
        if not any("SUBTRACTION_PLUG" in e for e in errs):
            print(f"SELFTEST FAIL (bad_plug not caught): {errs}")
            return 1

        # Tamper 4: Toy mirage slope
        bad_slope = {
            "name": "gjl_mirage",
            "points": [
                {"label": "u78", "log2_scale": 6.29, "delta_vs_anchor": -8.8},
                {"label": "u202", "log2_scale": 7.66, "delta_vs_anchor": -8.2},
                {"label": "u810", "log2_scale": 9.66, "delta_vs_anchor": -7.0},
                {"label": "prod", "log2_scale": 62.1, "delta_vs_anchor": 61.1},
            ],
        }
        errs, _ = slope_data(bad_slope)
        if not any("TOY_MIRAGE" in e for e in errs):
            print(f"SELFTEST FAIL (bad_slope not caught): {errs}")
            return 1

        # Good slope
        good_slope = {
            "name": "real_win",
            "points": [
                {"label": "s1", "log2_scale": 8, "delta_vs_anchor": -4.0},
                {"label": "s2", "log2_scale": 10, "delta_vs_anchor": -6.0},
                {"label": "s3", "log2_scale": 12, "delta_vs_anchor": -8.0},
            ],
        }
        errs, _ = slope_data(good_slope)
        if errs:
            print(f"SELFTEST FAIL (good_slope): {errs}")
            return 1

        _ = tmp

    print("PASS: floor_ledger.py selftest (6/6 checks incl. 4 tamper kills).")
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
