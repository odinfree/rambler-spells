---
name: rambler-floor-and-burn
description: Break plateaus in scored autoresearch contests by combining live frontier triage, a reconciled 3-column floor ledger (Measured | Formula | Certified Floor) with gap-share dominance, Decimal outward rounding, Closing-the-Gap dual-track exploration (Defend + Burn), Rosetta representation shifts, and 1-hour toy-instance falsifiers with permanent Kill Certificates. Use before starting a contest track, when progress drops below 5% per iteration, when an unexplained rival jump lands, or before declaring any route dead.
---

# Spell 01: Floor & Burn

> Find the `-30%` to `-90%` discontinuity. Stop polishing a tapped-out incumbent.

Distilled from `odinfree-five-friends` (`floor-ledger`, `rebind-the-binder`, `shrink-the-kill-shadow`), `burn-the-house-down` (BTHD), `curvesmash-paper-lab/DOCTRINE.md` (Closing-the-Gap rule), `rosetta-translation`, `research-gates` (`dead-end-prohibition-goal`, `relax-then-ratchet`, `special-case-ladder`), `cs-frontier-archaeology`, and multi-provider fleet field notes (`FIELD_NOTES.md`).

## When to Cast

- Entering a new multi-track contest and deciding where compute produces the highest return.
- A track stalls into `< 5%` micro-tweaks while machinery grows more complex.
- Four consecutive attempts failed the same way under the same representation.
- A rival or runner-up posts a sudden score jump you cannot reproduce.
- Someone proposes declaring a mathematical or algorithmic route "dead."

Do NOT cast on a lane that is still making measured structural gains above 5% per cycle, or when the only bottleneck is clearly an unspent compute run on a proven design.

## The 5-Part Protocol

### 1. Portfolio & Frontier Triage (Before Coding)

1. Pull the live standings across **all** contest tracks via the live API/CLI (never stale cached notes!), not just the track currently open in your tab. Flag overtaken tracks immediately (`holder != us`), compare each track's live leader against its certified floor, and pivot away from tracks already near their ceiling.
2. Run **frontier archaeology** on recent runner-up jumps: diff each accepted jump against its exact predecessor, isolate the single mechanism that moved the score, and distinguish genuine architectural cuts from brute-force grinding or margin tuning.
3. Record exact baseline identifiers: contest rules, scoring formula, resource caps, commit/submission hash, and target bar.

### 2. 3-Column Floor Ledger & Gap-Share Dominance

Maintain one pinned floor ledger shared by every lane so nobody prices against conflicting bases. Enforce it fail-closed with `python3 -I -B scripts/floor_ledger.py audit <spec.json>` and `python3 -I -B scripts/floor_ledger.py slope <scales.json>`:

| Cost Bucket | Share | Measured | Formula | Certified Floor | Unowned Gap (`Measured - Floor`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `<bucket>` | `<pct>%` | `<num>` | `<num>` | `<num>` | `<num>` |

Rules:
- **A number obtained by subtraction is a plug, not a fact.** Reconcile `sum(measured)` directly against `total_measured` (never leave leftover runtime unexplained).
- **Reconcile declared `share` against `measured / sum(measured)`** (`tol <= 0.02`). Free-text shares let teams evade Amdahl kills.
- **Amdahl Ceiling Pre-Check:** Before building any replacement for a component with share `s`, compute the `0`-cost ceiling `log2(1 - s)`. If even a magically free component misses the target, kill the chase immediately.
- **Gap-share dominance rule:** Define `g_i = max(0, measured_i - certified_floor_i)`. Veto proposed target `t` iff `max_{i != t}(g_i) > 0.80 * sum(g_i)`. A 51% bucket already sitting at its floor loses its veto; a 70% bucket owning 95% of the remaining gap keeps its veto.
- **Outward `Decimal` rounding, `[lo, hi]` enclosure & `metric_scope`:** Lower bounds round strictly DOWN (`published_lower <= exact_lo` in `Decimal`, never half-even). Claims must satisfy `exact_lo <= claim <= exact_hi`. Never mix a `substage` cost into a `full_run` delta column.
- **Exact integer round-trip gates:** Check every derived discrete cap in exact Python `int` arithmetic (`a * b <= bar`, and when claimed tight, `a * (b + 1) > bar`) with explicit `file:line` or command provenance -- never bare literals.
- **Scored-Unit & 3-Scale Mirage Guard:** Price in the **exact scored unit** (total retired `Ir`, wall-clock, `Q*T`) and check `>= 3` scales so linear-in-`log(N)` blowups cannot masquerade as wins. When small toy scales cannot legally instantiate, record an explicit `SCALE_UNBUILDABLE` reason instead of faking a toy point.

### 3. Closing-the-Gap Dual-Track (Defend + Burn)

Run two distinct modes side by side. Never let an incumbent-fitted gate kill a nascent breakthrough on Build #1.

- **Defense lane:** Protects the verified leader and searches safe local optimizations inside the incumbent family.
- **Burn lane (structurally free):** Challenges the load-bearing assumption that keeps the leader stuck. Change at least two architecture dimensions (algorithm family, state representation, memory regime, or arithmetic/proof structure), including one major dimension.
- **Intent alignment (Burn vs Defense):** Never disguise `< 5%` defense polishing as a Burn breakthrough. Reconcile optimistic paper projections against actual assembled/measured costs honestly before scaling or promoting a stack.
- **Closing-the-Gap rule:** A brand-new architecture is almost never faster than a 100-iteration incumbent on its first build. Judge it by:
  1. **Optimistic paper floor:** Does the certified/optimistic lower bound clear the discontinuity bar (for example, `-30%` to `-60%` vs live #1)? If not, kill immediately.
  2. **Velocity:** Does each iteration keep closing the gap? Kill after 2 consecutive cycles with zero structural progress.
- **Dead-end prohibition goal:** State the burn lane's objective with an explicit prohibition banning the incumbent's saturated method and structural invariant. Keep a 1-line dead-end list of already-rejected routes from the first 60 minutes.

### 4. Rosetta Representation Shift (At a Wall)

When 4 attempts fail the same way (or a rival does something your encoding cannot explain), stop pushing harder in the current representation.

1. State the wall in two sentences with measured numbers and name the shared representation behind the failed attempts.
2. Search by **structure, not vocabulary**, for a **twin** field or formulation where the same problem is already solved or has stronger theorems. Collect hints that already behave as the twin predicts.
3. Write a 2-column **Rosetta Dictionary** mapping every object, operation, invariant, and result row between your baseline and the twin.
4. Name the **missing object** (a cell on your side that is empty or prohibitively costly).
5. Check the **wider setting** (`relax-then-ratchet` / `rebind-the-binder`): temporarily lift a binding secondary constraint to see what hidden costs the cap was forcing and whether a relaxed representation opens a new Pareto curve.
6. Re-read old global kill switches (`shrink-the-kill-shadow`): check whether a mechanism was banned due to an ancient bug that a modern detector now catches, and re-open shadowed classes one by one.
7. Run a 15-minute **Obstruction-Inversion Probe** on every blocked object before accepting a wall.
8. Price the **whole artifact** on paper before writing production code using explicit `uses * cost_per_use` on the real baseline seam (never invented scaling ratios like `1/k` or circular assumptions like `c <= 0.5`). Attach verbatim CAS/script/LaTeX receipts and run **two explicit self-break attempts** per candidate before promotion.

### 5. 1-Hour Toy-Instance Falsifier & Kill Certificates

Before investing heavy compute, GPU rentals, or low-level assembly:

1. Construct an exact small/toy instance with a **mandatory positive control** that reproduces the known shipped baseline telemetry bit-exactly.
2. **Cross-stage in-place preimage check:** Before wiring any state/quotient reuse across an in-place middle mutation `M`, assert `f_fwd(pre_M) == f_inv(post_M)` on 100 random inputs in scalar Python (two paths congruent mod `P` can still differ as integers over `Z`).
3. **Cost-model legality pre-check:** Confirm the mechanism obeys the spirit of the target cost model: every lookup or table fits inside each node's private address space or charges full remote network transfers, with zero uncharged peripherals or external shared ROMs.
4. Give the hypothesis `<= 60 minutes` to either show a positive net cut on the whole objective or hit a hard obstruction.
5. End every failed test with a **Kill Certificate** containing: exact mechanism tested, tested scope, measured evidence or exact obstruction, and an explicit **reopening condition**.

## Anti-Patterns

- **Micro-tweak theater:** Celebrating `-0.05%` register churn on a saturated incumbent as a breakthrough.
- **Proxy-metric illusions:** Celebrating fewer multiplications or 1 fewer prime when the actual scored unit gets worse.
- **Subtraction plugs & free-text shares:** Attributing leftover cost to an unmeasured bucket or tuning `share` independently of `measured`.
- **Float-rounded lower bounds & scope mixing:** Using half-even rounding on certified bounds or pasting a `substage` delta into a `full_run` table.
- **Over-broad kills:** Recording a single failed parameter point, timeout, or `SCALE_UNBUILDABLE` as impossibility of the whole family.

## Quick-Cast Invocation

```text
Cast Spell 01 (Floor & Burn) on {{CONTEST_OR_TRACK}}.
1. Pull live standings across all tracks, diff recent runner-up jumps, and flag tracks near their floor.
2. Build a 3-column Floor Ledger (Measured | Formula | Certified Floor) with share reconciled against measured/total. Run floor_ledger.py audit (Amdahl 0-cost check, gap-share dominance >80%, Decimal outward rounding, [lo, hi] enclosure, metric_scope, exact integer round-trip gates) and slope (>=3 scales, or explicit SCALE_UNBUILDABLE).
3. Split into a Defense lane (protect current #1) and a Burn lane banning {{SATURATED_METHOD}}. Judge new architectures by paper floor + gap-closing velocity (kill after 2 zero-progress cycles).
4. After 4 failed attempts (<5% progress), run a Rosetta 2-column dictionary, name the missing object, check relaxed secondary constraints, and run a 15-min Obstruction-Inversion Probe. Require uses * cost_per_use on the real baseline seam, verbatim CAS/script receipts, and 2 self-break attempts.
5. Validate every new idea with a <=60-min toy-instance falsifier + mandatory positive control (plus f_fwd(pre_M) == f_inv(post_M) before reusing state across in-place mutations). Output either a verified net cut or a scoped Kill Certificate with a reopening condition.
```

## Provenance

Distilled from:
- `odinfree/ecdsafail-super-collection` (`skills/odinfree-five-friends/`, `skills/odinfree-BTHD-full-send/`, `skills/curvesmash/cs-frontier-archaeology/`)
- `odinfree/curvesmash-paper-lab` (`DOCTRINE.md`)
- `odinfree/research-gates` (`dead-end-prohibition-goal`, `relax-then-ratchet`, `special-case-ladder`)
- Local skill `rosetta-translation`
- Multi-provider fleet deep-grill (`FIELD_NOTES.md`)
