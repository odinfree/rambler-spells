---
name: rambler-refute-not-review
description: Eliminate self-grading illusions, vacuous green tests, stale hashes, and failed submissions using zero-shared-context cold-read refutation, 5-axis hostile tamper mutants, paired same-input measurement with shot autopsy, a strict verification scope ledger, and a fail-closed pre-submit gate. Use before claiming any breakthrough, merging multi-lane work, debugging regressions, or submitting to a scored leaderboard.
---

# Spell 02: Refute, Not Review

> Never mark your own homework. A green check proves nothing until it kills deliberate mutants.

Distilled from Oli Freuler's Carbon adversarial refuter template, `research-gates` (`negative-control-suite`, `baseline-before-claim`, `standalone-spec-audit`, `verification-scope-ledger`, `clean-clone-release-gate`), `cs-neon-judge-gate` / `cs-adversarial-falsifier`, `haotang-derived/auto-autoresearch-pipeline`, `astra-research-lab`, `pnp-receipt-gate`, and `shot-autopsy`.

## When to Cast

- Before promoting any candidate, writing a "breakthrough" update, or claiming a new record.
- Whenever a test suite is green and you need to know whether it actually checks the real contract.
- When an edited candidate fails cases its parent passed, or numbers drift across builds.
- Before packaging or submitting any artifact to a public leaderboard or external verifier.

## The 5-Part Protocol

### 1. Zero-Shared-Context Cold-Read Non-Author Refuter

Never let the author lane grade its own proof, code, or benchmark numbers.

- Spawn a fresh, zero-history reviewer -- preferably from a **different model provider** or isolated subagent context.
- Point it directly at the **real directory** (e.g., `--add-dir /real/tree`). Never ask it to review a summary or copy; if a copy is unavoidable, include `sha256` and `mtime` for every file inside the packet.
- **Ask it to REFUTE, not review.** Name the specific weakness you suspect and demand:
  1. `severity` (`BLOCKER` | `MAJOR` | `MINOR`)
  2. `file:line`
  3. Concrete `failure_scenario` (exact input/condition that breaks the claim)
  4. `smallest_fix`
  5. `unverified_gaps` (what it could not check)
- Use a strict JSON schema (`--json-schema`) with every required field listed whenever output will be parsed by code.
- Treat `SUCCESS` + empty response as a **failure**, never a pass.
- **Resume, never re-ask:** Save the reviewer's conversation ID for follow-up rounds instead of resending full context packets.
- **True cross-vendor independence:** Record `author_provider` and `reviewer_provider` explicitly. If both share the same model family/vendor, tag the sign-off `PARTIAL_INDEPENDENCE` with a documented waiver reason -- never treat same-vendor review as full cross-vendor sign-off when another vendor is available.
- **Baseline-aware packets (no textbook strawmen):** Always give the refuter the real baseline files and exact measured baseline numbers. Never withhold baseline internals to "avoid bias" -- doing so causes the refuter to attack a textbook strawman instead of the real incumbent.
- **Cost-model & rule-intent audit (anti-gaming):** Explicitly ask the refuter whether any claimed win violates the **spirit** of the cost model -- offloading addressing, lookups, storage, or transfers to uncharged peripherals, passive-wire apertures, external shared ROMs, or wider-than-architecture pointers. Transparency/disclosure never waives protected cost-model rules.
- Send **no secrets, API keys, or private data** to external third-party reviewer vendors.

### 2. 5-Axis Hostile Tamper Mutants & Composition Gate (Anti-Vacuity)

A verifier earns trust only when deliberate corruptions fail closed (`rc != 0`). Inject at least one permanent failing mutant per axis:

1. **Math / constant perturbation:** Flip a sign, alter a threshold, or tweak a magic constant.
2. **Corner / degeneracy edge case:** Feed zero, identity, boundary width, skew input, or max-range value.
3. **Stub / shortcut bypass:** Replace an active computation with a hardcoded shortcut, cached answer, or hidden helper call.
4. **Hash / spec / envelope mismatch:** Mutate a pinned SHA-256, remove a required proof dependency, or exceed the size/timeout cap.
5. **End-to-end composition & call-inclusive billing:** Chain EVERY new or modified sub-kernel directly inside **one contiguous real multi-stage pipeline** (never test isolated kernel pairs or fall back to parent kernels, which hides twiddle/layout/ABI incompatibilities!), and run **every declared CLI/schema mode** (`default`, `ablation`, `diagnostics`, etc.) to `rc=0`. **Zero-shim chaining across non-trivial blocks:** Never insert Python/glue normalization, re-centering (`center_mod`), or range-clamping shims between chained compiled/assembly stages. Feed stage `k`'s raw bit output directly into stage `k+1`, test non-trivial multi-dimensional blocks (not only lane-0 / identity-twiddle cases), and verify full precomputed-table memory scaling across all distinct parameter tuples. Bill **`total(nb)` call-inclusively** -- prologue, epilogue, setup/twiddle loads, and ABI stack alignment at the smallest real `nb` -- NEVER `cost(2) - cost(1)` delta subtraction. Enforce conservative claim reserves (`>= 10x` rounding/tail uncertainty, never razor-thin `1e-8`).

- **Mutate every new runtime guard & hot fast path:** Every newly added runtime check in the verifier/evidence script (e.g., prologue overhead, sub-transform billing, row-sum reconciliation) must have its own **positive-violation mutant** proving that injecting a real violation flips the guard from `True` to `False` (catches sign/formula bugs inside the guard itself). Likewise, inject at least one mutant inside **every unrolled fast path** (and every non-trivial recursion/merge arity, such as `n_merges == 2` rather than only `n_merges == 1`) -- random full-range test inputs frequently route 100% of calls to the slow fallback, letting broken fast paths survive `rc == 0`.
- **Outward-rounded directional bounds:** Every published inequality must round **outward** against exact rational (`Fraction`) arithmetic -- **floor** for `>=` lower bounds and **ceil** for `<=` upper bounds. Rounding `2258.897739` up to `>= 2258.898` creates a false mathematical claim even when the underlying code is exact.

If any mutant slips past with `rc == 0`, or any new kernel is unchained, shimmed, or delta-billed, mark the verifier `VACUOUS` and suspend every score resting on it until fixed.

### 3. Paired Same-Input Measurement & Shot Autopsy

- Measure every candidate **paired directly against its exact parent** on identical inputs, seeds, machine, compiler flags, and verifier version.
- On shared or contended hosts, record **summed worker thread CPU time (`CLOCK_THREAD_CPUTIME_ID`)** alongside wall-clock medians and start/end load averages so scheduling noise cannot mask algorithmic wins or fake speedups.
- Have an **independent verifier lane** re-measure queued candidates on fresh shots before trusting the author's numbers. If the claimed gain is smaller than the paired standard error, re-measure at `4x` to `16x` sample count before counting it.
- Keep static counts, local proxies, and official evaluator scores strictly separated.
- **Shot autopsy (when a candidate fails cases its parent passed):**
  1. Stop tuning parameters or searching nonces immediately.
  2. Reconstruct the exact minimal failing input.
  3. Diff intermediate states against the parent to localize the **first divergence**.
  4. Fix the structural cause with surgical precision.
  5. Keep that exact failing input as a permanent regression test.

### 4. Verification Scope Ledger (Strict Status Separation)

Tag every reported claim or metric with five explicit fields:

| Metric / Claim | Instrument | Scope | Branch / SHA-256 | Status |
| --- | --- | --- | --- | --- |
| `<value>` | `<exact checker/tool>` | `<toy | subset | full>` | `<branch@hash>` | `<status>` |

Use only strict, non-overlapping statuses:
- `LIVE_ACCEPTED`: Confirmed by the official remote evaluator/leaderboard.
- `STAGED_AUDITED`: Passed full local/container gate + non-author `REVIEW_PASS.md`, not yet submitted.
- `LOCAL_MEASURED`: Measured on local real harness, pending independent refutation.
- `MODELLED`: Formula, proxy, or extrapolation only -- never cite as measured.
- `SUSPENDED`: Upstream dependency, hash, or verifier failed; propagate immediately to all dependants.
- `KILLED`: Falsified with a scoped Kill Certificate.

### 5. Intent-Focused RCI Loop & Fail-Closed Pre-Submit Gate

Run **Intent-Focused RCI (`Review -> Critique -> Improve`)** before any submission: verify the artifact actually serves the real goal, obeys the spirit of the cost model, closes every opened `BLOCKER` ID across strictly increasing non-author rounds, and leaves `intent_gaps_open == 0`. Validate the ledger with `python3 scripts/rci_audit.py audit <rci.json>`.

Then run `python3 scripts/refute_gate.py check <candidate_dir> --ledger <scope.json> --receipt <REVIEW_PASS.md>` and verify all five checks on a clean build before any public submission or publication release:

1. **Deterministic / clean-clone rebuild:** Build in a fresh directory and confirm binary/output parity (or dual-compiler/dual-arch parity when applicable).
2. **Resource envelope:** Enforce exact size limits (e.g., byte caps, archive diffs), memory caps, and strict wall-time timeouts matching the target evaluator.
3. **Standalone spec & forbidden-symbol scan:** Confirm zero disallowed imports, hidden fallbacks, network calls, or prohibited instructions.
4. **Secret / leak scan:** Scan the full packaged tree for API keys, credentials, absolute local paths, or unapproved drafts.
5. **Hash-bound non-author receipt & exact remote preflight:** Confirm `REVIEW_PASS.md` carries a bare `^VERDICT: PASS` line AND binds the exact computed `dir_sha256` of the staged directory being uploaded (catches stale-copy swap bugs immediately via `--receipt`), AND run the exact remote schema/preflight validator (strict JSON Schema `required` fields, `additionalProperties: false`, container memory/CPU/wall caps) before asking for final sign-off or submitting.

## Anti-Patterns

- Asking an author model "looks good?" in the same conversation that wrote the code.
- Treating a local proxy, dry run, or advisor opinion as official acceptance.
- Accepting empty stdout with exit code 0 from a CLI judge.
- Merging unverified leaves with ad-hoc "rescue edits" at integration time (use frozen compositions and re-verify the merged artifact).
- Silently overwriting a historical score when a verifier rule changes.
- Inserting a glue/normalization shim between chained stages in integration tests, testing only isolated kernel pairs, skipping declared CLI modes, or testing only trivial lane-0 / identity-twiddle blocks.
- Treating disclosure of an unbilled offload (passive-wire aperture, external shared ROM, uncharged remote lookup) as a waiver of protected cost-model rules.
- Uploading a staged directory whose `dir_sha256` was not checked directly against the `REVIEW_PASS.md` receipt.
- Shipping a new runtime guard without a positive-violation mutant proving it fails on bad input.
- Withholding real baseline internals from a cross-vendor refuter.

## Quick-Cast Invocation

```text
Cast Spell 02 (Refute, Not Review) on {{CANDIDATE_PATH}} (expected baseline: {{PARENT_OR_BASELINE}}).
1. Run a fresh, zero-shared-context non-author refuter pointing at the real directory with real baseline files/numbers supplied (no copies, summaries, or withheld baseline internals; resume by conversation ID for follow-ups). Record author_provider and reviewer_provider explicitly (tag same-vendor fallback as PARTIAL_INDEPENDENCE with a waiver reason). Ask it to REFUTE, not review, including a Cost-Model & Rule-Intent Audit (no uncharged offloads, passive-wire apertures, external shared ROMs, or disclosure-as-waiver). Suspected weakness: {{SUSPECTED_WEAKNESS}}. Demand severity, file:line, concrete failure_scenario, smallest_fix, and unverified_gaps.
2. Prove the verifier is non-vacuous with 5 hostile checks (math perturbation, corner/degeneracy, shortcut/stub bypass, hash/spec/envelope mismatch, AND one contiguous zero-shim chained end-to-end pipeline across non-trivial blocks using ONLY the billed new kernels with all declared modes rc=0 + call-inclusive total(nb) billing and >=10x reserve), plus a positive-violation mutant on every newly added runtime guard. Every mutant must exit non-zero.
3. Run paired same-input measurements against {{PARENT_OR_BASELINE}}. If any previously passing case fails, run shot autopsy (minimal input -> first divergence -> permanent regression).
4. Record every number in the Verification Scope Ledger with (instrument, scope, branch/sha256, status) strictly separating LIVE_ACCEPTED / STAGED_AUDITED / LOCAL_MEASURED / MODELLED / SUSPENDED / KILLED.
5. Pass `scripts/rci_audit.py audit <rci.json>` (all blockers closed, intent_gaps_open == 0) AND `scripts/refute_gate.py check <dir> --ledger <scope.json> --receipt <REVIEW_PASS.md>` (clean rebuild, envelope caps, exact remote schema/preflight validator, forbidden-symbol scan, leak scan, exact staged dir_sha256 match) before any upload.
```

## Provenance

Distilled from:
- Oli Freuler's Carbon adversarial refuter prompt template
- `odinfree/research-gates` (`negative-control-suite`, `baseline-before-claim`, `standalone-spec-audit`, `verification-scope-ledger`, `clean-clone-release-gate`)
- `odinfree/ecdsafail-super-collection` (`skills/curvesmash/cs-neon-judge-gate/`, `cs-adversarial-falsifier/`, `skills/haotang-derived/auto-autoresearch-pipeline/`)
- `odinfree/astra-research-lab`
- Local skills `pnp-receipt-gate` and `shot-autopsy`
