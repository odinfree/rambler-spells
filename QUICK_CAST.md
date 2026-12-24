# Quick-Cast Prompts

Copy-paste blocks for launching or unsticking an autoresearch contest chat. Replace `{{...}}` placeholders before sending.

## All-In-One Rambler Opener

```text
Contest: {{CONTEST_URL}} (focus: {{TRACK_OR_ALL_TRACKS}})
Private repo: {{PRIVATE_REPO}} | Horizon: {{HORIZON}} | Rolling-24h budget: {{BUDGET}}

Operate strictly under the 4 Rambler Spells:
1. FLOOR & BURN: Pull live standings across all tracks, diff recent runner-up jumps, and build a 3-column Floor Ledger (Measured | Formula | Certified Floor) with share%. Run the Amdahl 0-cost ceiling pre-check before building, price in the exact scored unit across >=3 scales (never MUL/proxy/single-scale mirages), and reject edits to <20% buckets while a >80% bucket dominates. Run a Defense lane beside a Burn lane banning {{SATURATED_METHOD}}. Judge new architectures on paper floor + gap-closing velocity (kill after 2 zero-progress cycles). After 4 failed attempts (<5% gain), run a Rosetta 2-column dictionary + 15-min Obstruction-Inversion Probe. Ban invented ratios: require uses * cost_per_use, verbatim CAS/script receipts, and 2 self-break attempts. Test new ideas with a <=60-min toy-instance falsifier + positive control; record scoped Kill Certificates with reopening conditions.
2. REFUTE, NOT REVIEW: Never self-grade. Run a zero-shared-context non-author refuter on the real directory with real baseline files/numbers supplied (never withhold baseline internals), tagging author_provider/reviewer_provider (mark same-vendor fallback PARTIAL_INDEPENDENCE with waiver reason), asked to REFUTE (severity, file:line, failure_scenario, smallest_fix, unverified_gaps) -- proactively on standalone sub-kernels BEFORE multi-track packaging, including a Cost-Model & Rule-Intent Audit (no uncharged offloads, passive-wire apertures, external shared ROMs, or disclosure-as-waiver). Prove every verifier non-vacuous with 5 hostile checks (math perturbation, corner/degeneracy, stub/shortcut, hash/spec/envelope mismatch, AND one contiguous zero-shim chained end-to-end pipeline across non-trivial blocks running ONLY the billed new kernels with all declared modes rc=0 + call-inclusive total(nb) billing and >=10x reserve), plus a positive-violation mutant on every newly added runtime guard. Run Intent-Focused RCI (`scripts/rci_audit.py`) and bind exact staged `dir_sha256` (`scripts/refute_gate.py --receipt REVIEW_PASS.md`) + exact remote schema/preflight before sign-off. Measure paired against parent; run shot autopsy on any regression; separate LIVE_ACCEPTED / STAGED_AUDITED / LOCAL_MEASURED / MODELLED / SUSPENDED / KILLED.
3. MISSION COMMAND FLEET: On every cycle ask "What is holding us back?" and fix or assign one explicit owner ("Done when: <artifact>"). Separate Orchestrator, Frontier Specialists/Refuters, fast Grunter subagents, and Heavy Compute (nrun/Nomad or capped cloud lane with teardown). Keep paths disjoint and require durable disk handoffs (REPORT.md / handoffs/). Give coding workers clean-room specs; pre-check provider balance and inspect rendered pane text 5-10s after dispatch (never trust `state: live` alone -- catch Insufficient Balance, unsent drafts, downgrades); isolate any flagged pane and resume cleanly off disk in a fresh pane. Pivot early off thin contingent gambles.
4. FRUIT OF THE LOOP: Pin Config, single Budget Ledger, and Coordinator Lock first. Mine primary sources (Elicit after GET /usage, falling back to arXiv/ePrint LaTeX + OpenAlex + CAS on 403/quota) -- ban prose-only brainstorms without verbatim tool receipts. Keep QUEUE.md, FINDINGS.md, and DEAD_ENDS.md on disk (never log a timeout as impossibility), partition diverse lineages in a QD archive, checkpoint (commit + tag + SHA-256) before every pivot, verify final remote verdicts (never treat validating/queued as accepted; convert verbatim rejections into Spell 02 regressions), and commit validated wins + reusable skills to {{PRIVATE_REPO}} regularly.

Autonomous on routine engineering. Stop and ask me before spending beyond {{BUDGET}}, public posts/submissions, credential actions, or destructive infra changes.
```

## Individual Quick-Cast Blocks

### Cast 01: Floor & Burn

```text
Cast Spell 01 (Floor & Burn) on {{CONTEST_OR_TRACK}}.
Build the live 3-column Floor Ledger (Measured | Formula | Certified Floor), run the Amdahl 0-cost ceiling pre-check, price in the exact scored unit across >=3 scales, and diff recent runner-up jumps. Protect the incumbent in Defense while launching a Burn lane banning {{SATURATED_METHOD}}. If 4 attempts stalled (<5% gain), produce a Rosetta 2-column dictionary + missing object + 15-min Obstruction-Inversion Probe. Ban invented ratios: require uses * cost_per_use, verbatim CAS/script receipts, and 2 self-break attempts. Falsify every new idea in <=60 min on a toy instance with a positive control, or emit a scoped Kill Certificate.
```

### Cast 02: Refute, Not Review

```text
Cast Spell 02 (Refute, Not Review) on {{CANDIDATE_PATH}} vs parent {{PARENT_OR_BASELINE}}.
Use a fresh zero-shared-context non-author refuter pointing at the real directory with real baseline files/numbers supplied (proactively on standalone sub-kernels BEFORE multi-track packaging; tag author_provider/reviewer_provider and mark same-vendor fallback PARTIAL_INDEPENDENCE with waiver reason). Include a Cost-Model & Rule-Intent Audit (no uncharged offloads, passive-wire apertures, external shared ROMs, or disclosure-as-waiver). Demand severity, file:line, failure_scenario, smallest_fix, and unverified_gaps. Verify 5 hostile checks (math perturbation, corner/degeneracy, shortcut bypass, hash/spec/envelope mismatch, AND one contiguous zero-shim chained end-to-end pipeline across non-trivial blocks using ONLY billed new kernels with all declared modes rc=0 + call-inclusive total(nb) billing and >=10x reserve), plus a positive-violation mutant on every newly added runtime guard. Run `scripts/rci_audit.py audit <rci.json>` and `scripts/refute_gate.py check <dir> --ledger <scope.json> --receipt <REVIEW_PASS.md>` plus exact remote schema/preflight before sign-off. Log paired measurements in a Verification Scope Ledger separating LIVE_ACCEPTED / STAGED_AUDITED / LOCAL_MEASURED / MODELLED / SUSPENDED / KILLED.
```

### Cast: Intent-Focused RCI Audit

```text
Run an Intent-Focused RCI (Review -> Critique -> Improve) audit on {{CANDIDATE_PATH}} with mission intent: {{MISSION_INTENT}}.
1. Goal intent: is this genuinely Burn (>=2 architecture dims changed, >=5% gain) or Defense? Reconcile paper projections against measured code honestly.
2. Cost-model & rule spirit: check for uncharged offloads (passive-wire apertures, external shared ROMs, >address-width lookups), unbilled transfers or cold builds, and node memory caps. Disclosure never waives protected rules.
3. End-to-end reality: confirm one contiguous zero-shim pipeline chain (no isolated pair mocks), every declared CLI/schema mode exiting rc=0, exact staged dir_sha256 matched to REVIEW_PASS.md, and zero unverified acceptance claims.
4. Convergence: loop Review -> Critique -> Improve with a non-author reviewer until every opened BLOCKER is closed and intent_gaps_open == 0. Enforce fail-closed via `python3 scripts/rci_audit.py audit <rci.json>` and `python3 scripts/refute_gate.py check <dir> --ledger <scope.json> --receipt <REVIEW_PASS.md>`.
```

### Cast 03: Mission Command Fleet

```text
Cast Spell 03 (Mission Command Fleet) on {{CAMPAIGN_OR_REPO}}.
Grill the fleet: what single bottleneck is holding us back right now? Fix it or assign one disjoint owner with "Done when: <artifact>". Split roles to protect frontier quota (Orchestrator / Frontier Specialists & Refuters / fast Grunters / scheduled Heavy Compute). Require durable disk handoffs. Pre-check provider balance and inspect rendered pane text 5-10s after dispatch (never trust state: live alone -- catch Insufficient Balance, unsent drafts, downgrades); isolate any flagged pane and resume cleanly off disk in a fresh pane. Pivot early off thin contingent gambles.
```

### Cast 04: Fruit of the Loop

```text
Cast Spell 04 (Fruit of the Loop) on {{PROJECT_OR_CONTEST}} (repo: {{PRIVATE_REPO}}, horizon: {{HORIZON}}, rolling-24h budget: {{BUDGET}}).
Pin Config, Budget Ledger, and Coordinator Lock. Mine primary literature (Elicit after GET /usage, falling back to arXiv/ePrint LaTeX + OpenAlex + CAS on 403/quota) -- ban prose-only brainstorms without verbatim tool receipts. Maintain QUEUE.md, FINDINGS.md, DEAD_ENDS.md, and a QD archive so incumbents never evict young wall-breakers. Checkpoint (commit + tag + SHA-256) before pivots, push regularly, verify final remote verdicts (never treat validating/queued as accepted), log verbatim rejections as Spell 02 regressions, and write a clean closeout at the deadline.
```
