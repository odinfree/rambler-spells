---
name: rambler-refute-not-review
description: Eliminate self-grading illusions, vacuous tests, stale hashes, and failed submissions using zero-shared-context cold-read refutation, evidence-bound 5-axis hostile mutants with specificity controls, live post-repin execution, paired AB/BA measurement with shot autopsy, provenance-closed scope ledgers, and retraction gating. Use before claiming any breakthrough, merging multi-lane work, debugging regressions, issuing a retraction, or submitting to a scored leaderboard.
---

# Spell 02: Refute, Not Review

> Never mark your own homework. A green check proves nothing until it kills real mutants post-repin AND stays silent on benign inputs.

Distilled from cold-read non-author refutation workflows, `research-gates`, `auto-autoresearch-pipeline`, `astra-research-lab`, `pnp-receipt-gate`, `shot-autopsy`, and the 11-lane multi-provider fleet deep-grill (`FIELD_NOTES.md`).

## When to Cast

- Before promoting any candidate, writing a "breakthrough" update, or claiming a new record.
- Whenever a test suite is green and you need to prove it actually checks the real contract.
- When an edited candidate fails cases its parent passed, or numbers drift across builds.
- **Before publishing any correction or retraction** (a wrong retraction arrives wearing the authority of an audit!).
- Before packaging or submitting any artifact to a public leaderboard or external verifier.

## The 5-Part Protocol

### 1. Zero-Shared-Context Cold-Read Non-Author Refuter

Never let the author lane grade its own proof, code, or benchmark numbers.

- Spawn a fresh, zero-history reviewer -- preferably from a **different model provider**.
- Point it directly at the **real directory** (`--add-dir /real/tree`) with the **real baseline files and measured numbers supplied** (never withhold baseline internals -- doing so causes textbook strawman refutations!).
- **Record `author_provider` and `reviewer_provider` explicitly.** If both share one vendor, tag `PARTIAL_INDEPENDENCE` with a written waiver reason. If **zero** reviewers succeed (all refused or quota-dead), record `reviewer_attempts[]` honestly -- the derived status is **`UNREVIEWED`**, which allows continued research and Kill Certificates but blocks promotion/submission.
- **Ask it to REFUTE, not review.** Demand: `severity` (`BLOCKER` | `MAJOR` | `MINOR`), `file:line`, concrete `failure_scenario`, `smallest_fix`, and `unverified_gaps`.
- **Single non-automatable signed attestation (`cost_model_intent`):** Rule-spirit exploits (uncharged offloads, scoring blind spots, subtle aliasing/uninit `unsafe` UB) live between the evaluator and the human rules. Require a non-author signed receipt citing exact `file:line` + artifact SHA-256 for every rule-spirit seam and every added `unsafe` block.
- Resume by conversation ID for follow-ups. Treat `SUCCESS` + empty response as a failure. Send **no secrets, API keys, or private data** to third-party vendors.

### 2. Evidence-Bound 5-Axis Mutants, Specificity & Live Execution

**Bare JSON booleans prove nothing.** Every mechanical claim (`rc`, `zero_shim`, guard failure) MUST bind to `{cmd, rc, log_path, log_sha256}` (checked by `refute_gate.py`) or be executed directly by `live_gate.py`:

1. **Math / constant perturbation:** Flip a sign, alter a threshold, or tweak a magic constant.
2. **Corner / degeneracy edge case:** Feed zero, identity, boundary width, skew input, or max-range value.
3. **Stub / shortcut bypass:** Replace an active computation with a hardcoded shortcut, cached answer, or hidden helper call.
4. **Hash / spec / envelope mismatch:** Mutate a pinned digest, drop a required dependency, or exceed a resource cap.
5. **End-to-end multi-stage composition & call-inclusive billing:** Chain EVERY new or modified component **zero-shim** in one contiguous pipeline (raw output of stage `k` fed straight into stage `k+1`, no glue normalization shims, testing non-trivial multi-dimensional blocks -- not just identity/trivial lanes). Bill full call-inclusive cost (`total(n)` at the smallest real `n`, never `cost(2) - cost(1)` delta subtraction).

Mandatory anti-vacuity rules (run `python3 -I -B scripts/live_gate.py mutants|controls`):
- **Live post-repin execution:** Pre-compile each mutant (`py_compile` / `clang -Werror -c`), auto-repin the manifest SHA-256 (except axis 4), and re-run the verifier. A functional mutant that passes `rc=0` post-repin is a `HASH_ONLY_VACUOUS_KILL`. Reject accidental `SyntaxError`/`ImportError`/`NameError`/`TypeError` crashes as kills.
- **Specificity control (not just sensitivity!):** Run at least one benign no-op mutant (comment/whitespace edit + manifest repin) and confirm it **still exits `rc=0`** (catches hidden secondary hash/mtime checks). On scanners, verify they stay silent on valid compressed/binary assets and benign look-alikes.
- **Control liveliness & Positive-Ablation Witness:** Verify every negative control could have fired (`live_rows / window_rows >= min_coverage`, `observed_uses > 0`), AND require at least one control where erasing the physical target actually moved the output (kills layout-alias controls!).
- **Calibrate your own mutant magnitude:** Perturb strictly *beyond* the guard's declared `eps` (never `== eps`) before calling a guard vacuous.
- **Mutate every new runtime guard:** Prove each new check flips `True -> False` on a real positive-violation mutant.
- **Exact-count self-excluded presence canary:** Assert `sentinel_hits == <exact expected int>` with the canary's own declaration excluded -- never `>= 1` and never `count == 0` alone.
- **No output truncation as evidence:** Never publish absence claims from `head`, `tail`, or truncated grep output.
- **Fresh-input invariance & tail-corpus checks:** For blind solvers or randomized verifiers, test unseen random inputs generated at audit time and include a white-box worst-case tail corpus (not just 1-3 uniform seeds).

If any mutant slips past with `rc == 0`, mark the verifier `VACUOUS` and suspend every score resting on it.

### 3. Paired Measurement, Joinability, Deadlock Hygiene & Shot Autopsy

- **Unique run-to-receipt join (`live_gate.py join`):** Before spending compute, ensure every launch carries a unique `launch_id`, a preissued `runner_nonce` stamped once into raw stdout, and a sealed `raw_log_sha256`. Reject duplicate digests even with fresh UUIDs. Recompute declared statistics (`worst` vs `median` vs `mean`) from raw pairs in exact `Decimal`.
- **Paired AB/BA measurement (`live_gate.py paired`):** Measure candidate vs exact parent directly (`subprocess`, `shell=False`, executable SHA-256 + argv + input SHA-256 bound before launch) in randomized AB/BA order with a matched control. Catch worst-pair regressions, jitter blowups, control drift, and warm-cache order bias.
- **Read-only audit immutability & isolation:** Run verifiers under `python3 -I -B`, `stdin=DEVNULL`, `shell=False`, explicit `timeout=`, optional `RLIMIT_AS`, strict `argparse` (exit 2 on unknown flags), and `importlib.util.spec_from_file_location` (never `sys.path.insert(0, ...)` across tracks). Split `golden_fixtures[]` (mounted read-only) from `generated_outputs[]` (stripped during tamper replays). Fail if a read-only audit modifies `dir_sha256` (`SELF_MUTATING_VERIFIER`).
- **Shot autopsy:** When a candidate fails cases its parent passed, stop tuning immediately -> reconstruct minimal failing input -> localize first divergence -> fix structural cause -> lock as permanent regression.
- **Retraction gating:** Gate every retraction or error-cause explanation with the same arithmetic/script receipt as a forward claim. Never broadcast an unverified causal story inside a correction.

### 4. Provenance-Closed Verification Scope Ledger

Tag every claim with `(id, value, instrument, scope, inputs[], status)`:

- `LIVE_ACCEPTED`: Verified final verdict from the official remote evaluator.
- `STAGED_AUDITED`: Passed full local/container gate + hash-bound non-author `REVIEW_PASS.md` (`--receipt` mandatory!).
- `LOCAL_MEASURED`: Measured on local real harness, pending independent refutation.
- `THIRD_PARTY`: Input produced by another lane and not independently reproduced.
- `UNREVIEWED`: Derived automatically when `reviewer_attempts[]` has `0` passing reads (blocks promotion, not research; degrades to `SUSPENDED` after N days without retry).
- `MODELLED`: Formula, proxy, or extrapolation only.
- `SUSPENDED`: Upstream dependency/hash/verifier failed; propagate to all dependants.
- `KILLED`: Falsified with a scoped Kill Certificate.

**Provenance closure:** A derived claim can NEVER outrank its weakest input (`STATUS_LAUNDERING`).

### 5. Fail-Closed Pre-Submit Gate

Run `python3 -I -B scripts/refute_gate.py check <candidate_dir> --ledger <scope.json> --receipt <REVIEW_PASS.md>` (or `patch <cand.patch> --base <git_dir>`) before any upload:

1. **Archive, binary & `SHA256SUMS.txt` integrity:** Configurable byte/file caps (`--max-bytes`, `--max-file-bytes`, `--max-files`), `--binary-glob` for legitimate compiled/binary artifacts (always hashed in `dir_sha256`, including `.so`/`.o`!), zero `__pycache__`/`.pyc`, and full `SHA256SUMS.txt` reconciliation.
2. **Leak, path & attribution scan:** Secret regexes (with narrow `PUBLIC_HEX:` exception + pinned public field primes), `/Users/` & `/home/` absolute path scan, AI attribution ban (with opt-in `--no-model-names <glob>` allowing required `^(Model|Harness):` disclosures).
3. **Cross-doc reconciliation & literal inequalities:** Resolve `<!--RECON src=... ptr=... eps=...-->` tags (supporting exact `{numerator, denominator}` fractions) and check scoped `Decimal` inequalities in summary tables.
4. **Fixed reserve taxonomy:** `reserve >= k * noise_uncertainty + sum(|unbilled_or_modelled_items|)` (`k ~ 2-3` for pure noise; `100%` face value for any load-bearing unbilled systematic).
5. **Unified-patch contract (`refute_gate.py patch`):** Verify byte cap, `git apply --check`, 3-way SHA match, `--forbid-path`, `--pin-line`, `--forbid-added-regex` (unsafe/UB patterns), and `--require-added-regex` (merged levers survived rebase/compaction).

## Anti-Patterns

- Trusting self-attested JSON booleans without `{cmd, rc, log_path, log_sha256}` or live replay.
- Reporting a `STAGED_AUDITED` claim without a hash-bound `--receipt` (or marking `validating`/`queued` as `LIVE_ACCEPTED`).
- Testing only mutant sensitivity with zero benign-input specificity checks.
- Using `head`/`tail` truncated output to prove absence.
- Publishing an unverified causal story inside a retraction.
- Letting test scripts silently overwrite frozen `results/*.json` or `dir_sha256` manifests.

## Quick-Cast Invocation

```text
Cast Spell 02 (Refute, Not Review) on {{CANDIDATE_PATH}} (baseline: {{PARENT_OR_BASELINE}}).
1. Run a zero-shared-context non-author refuter on the real directory with real baseline files/numbers supplied. Record author_provider/reviewer_provider (PARTIAL_INDEPENDENCE if same vendor; derived UNREVIEWED if 0 reviewers succeed). Demand severity, file:line, failure_scenario, smallest_fix, unverified_gaps, plus signed file:line cost_model_intent citations for rule-spirit and every added unsafe block.
2. Bind every mutant/guard/control to real execution logs ({cmd, rc, log_path, log_sha256}) and run live_gate.py mutants (clean read-only immutability, benign no-op specificity test, pre-compiled post-repin functional kills under python3 -I -B, stdin=DEVNULL, timeout).
3. Run live_gate.py controls (liveliness, positive-ablation witness, self-excluded exact-count canaries) and live_gate.py join/paired (unique launch_id + runner_nonce + raw_log_sha256, Decimal score replay, randomized AB/BA order).
4. Record every claim with provenance closure (no laundering THIRD_PARTY/MODELLED/UNREVIEWED upward), exact Decimal checks, and reserve >= k*u + sum(|unbilled_or_modelled|). Gate retractions with the same receipt bar as claims.
5. Pass refute_gate.py check --ledger <scope.json> --receipt <REVIEW_PASS.md> (or refute_gate.py patch) before any upload. Never treat truncated output as proof of absence.
```

## Provenance

Distilled from:
- `odinfree/research-gates` and `odinfree/astra-research-lab`
- `odinfree/ecdsafail-super-collection` (`auto-autoresearch-pipeline`, `cs-neon-judge-gate`, `cs-adversarial-falsifier`)
- Local skills `pnp-receipt-gate` and `shot-autopsy`
- 11-lane multi-provider fleet deep-grill (`FIELD_NOTES.md`)
