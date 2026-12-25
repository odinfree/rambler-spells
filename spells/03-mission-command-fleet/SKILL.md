---
name: rambler-mission-command-fleet
description: Scale one orchestrator chat into a coordinated multi-provider, multi-tier agent fleet without melting frontier quota, colliding on files, racing on duplicate publications, starving shared locks, or stalling on false-positive provider filters. Combines bottleneck grilling, model-tier economics, authoritative publication reservations, clean-room scope separation, and hard confirmation gates. Use when running parallel workers across machines or providers, managing quota resets, or unsticking a multi-agent campaign.
---

# Spell 03: Mission Command Fleet

> Keep it simple. Name the single binding bottleneck, assign one disjoint owner, protect frontier quota, and keep state on disk.

Distilled from Mission Command and bottleneck-grilling workflows, `odinfree/antigravity-neon-herdr` (sections 5-6), `auto-autoresearch-pipeline`, Nomad (`nrun`) compute scheduling, and the 11-lane multi-provider fleet deep-grill (`FIELD_NOTES.md`).

## When to Cast

- Coordinating 2 or more concurrent workers across panes, machines, or AI providers.
- Managing multi-day campaigns where frontier model quota (weekly or 5-hour caps) is a scarce resource.
- Recovering when a worker hits quota limits, crashes, or trips a false-positive safety filter.
- When lanes feel busy but the leaderboard score has not moved.

## The 5-Part Protocol

### 1. The "What Is Holding Us Back?" Grilling Loop

Run this exact check at startup, whenever idle, and after every completed milestone:

1. Ask: **"What is the single binding bottleneck holding us back from the next step-change jump?"**
2. Fix it immediately if it takes `< 10 minutes`, OR delegate it to one explicit owner with a clear **artifact completion condition** (`Done when: <file/test/hash>`).
3. Grill stuck workers for measured evidence, not narration: exact command, real output, blocker, and next falsifier.
4. Never spawn duplicate clone lanes. Every active worker must own a distinct question, artifact region, or independent verification role.
5. **Pivot over sunk cost:** When honest call-inclusive re-billing erodes a candidate's net win below its risk-adjusted bar (or forces fragile assembly for marginal gain), pivot cleanly on disk instead of throwing more quota at it.

### 2. Role Separation & Model-Tier Economics

| Role | Recommended Tier | Responsibilities | Must NOT Do |
| --- | --- | --- | --- |
| **Orchestrator** | Frontier (high/xhigh) | Owns floor ledger, disjoint task boundaries, git/submissions, and stop/pivot calls. | Do not get trapped executing long grunt loops. |
| **Specialists / Refuters** | Frontier max/xhigh (mix tiers on routine follow-ons) | Representation shifts, proofs, architecture design, cold-read refutation. | Do not pin every lane to max/`xhigh` or run repetitive sweeps. |
| **Grunters** | Fast / lower-tier model | Mechanical sweeps, test harnesses, log extraction, formatting, routine edits. | Do not approve final architecture or sign off reviews. |
| **Heavy Compute** | Scheduled cluster (`nrun` / Nomad) or capped cloud GPU lane | Multi-GB or multi-minute CPU/GPU hunts, evaluations, builds. | Do not pile heavy jobs onto interactive coordinator hosts. |

Heavy compute & resource hygiene:
- Always declare realistic `--cores` and `--mem-mb` on scheduled jobs (`nrun`).
- **Verify unique run joinability BEFORE spending compute:** Every scheduled job must emit a unique `launch_id`, a preissued `runner_nonce` inside raw stdout, and a sealed `raw_log_sha256` (so two identical-hash runs never become ambiguous).
- **Shared-resource writer preference & queue-age alarm:** Disjoint file ownership does not prevent lock starvation. When timed measurement jobs need exclusive `build.lock` while shared builders keep arriving, enforce writer preference and alert if any waiter exceeds max queue age.
- Pin cloud GPU runs with explicit budgets, checkpoint directories, and mandatory teardown verification (stop only sessions you started; verify zero leftover owned sessions).
- Use `herdr-core` (`hc run --bg --keep --outlive-parent`) for persistent workers; remember caller env vars do not automatically cross `hc run`.
- **Proactive pre-integration refutation:** Run Spell 02 cold-read refutation on every standalone new lever *before* spending quota packaging multi-track submissions.

### 3. Disjoint Ownership, Authoritative Publication Locks & Disk Handoffs

1. **Partition by region, not overlapping techniques.** Assign each worker exclusive files, directories, or git worktrees.
2. **Single authoritative publication reservation (prevents cross-host duplicate posts):** Before any external submission/post, atomically reserve `(contest, canonical_target_id, core_digest)` -- where `core_digest` hashes ONLY the canonical core artifact (source/proof/patch + runtime assets), **excluding** prose, filenames, timestamps, logs, and receipts. Separate local SQLite DBs on two hosts will both win their own lock; use one authoritative lock service, treat unreachable as `HOLD`, and **never** auto-expire an ambiguous send without remote reconciliation.
3. **Canonical source vs deterministic compaction:** Under tight patch/archive byte caps, keep a clean, readable canonical source branch and generate compacted submissions deterministically with a full target/feature `cfg`-matrix compile check (never hand-edit compacted diffs directly).
4. **Durable disk handoffs:** Require every worker to write verified facts, exact file hashes, replay commands, and open questions to disk (`STATUS.md`, `REPORT.md`, or `handoffs/<CALLSIGN>.md`). Name the target host explicitly in every command or handoff note.
5. **Owner-question mailbox:** Reserve one append-only file (`handoffs/<CALLSIGN>.md` with timestamp, question, options, recommendation, deadline, and safe default) for genuine owner decisions.

### 4. Clean-Room Scope Separation & Provider-Failure Recovery

Automated safety classifiers can false-positive on legitimate engineering benchmarks. Never bypass real safety controls, and **never disguise projects inside fake renamed repos**.

1. **Separate pure engineering specs from ops/branding:** Give coding workers truthful, self-contained mathematical, compiler, or kernel specs with local test fixtures. Run `python3 -I -B scripts/brief_lint.py check --strict-ascii <BRIEF.txt>` to catch non-ASCII bytes, trailing heredoc `EOF`, missing bytecode guards, and un-negated deceptive phrasing (pass opt-in `--forbid-word` only when routing to sensitive providers).
2. **Check provider balance and rendered pane text 5-10 seconds after dispatch:** Never trust `state: live` alone. Inspect rendered output (`hc read <pane>`) to catch `Insufficient Balance`, `Add funds`, expired auth, paste-without-Enter drafts, workspace trust dialogs, immediate refusals, or silent downgrade banners.
   - **Stale cached sessions after CLI login/update:** Old PIDs keep stale auth state in memory. If a fresh shell usage check shows healthy quota while an existing pane reports exhausted credits, retire the stale PID and relaunch fresh.
   - **Wait for turn finalization before retiring signaling workers:** Confirm `status == done` and final checksums *before* killing a worker pane.
3. **Isolate contaminated panes instead of retrying in place:** Stop sending structural prompts to a flagged pane; inspect its last disk artifacts independently and resume cleanly in a fresh unflagged session off disk.
4. **Domain-fit routing & Zero-Eligible-Provider protocol:** When a provider refuses a domain by policy, route it to genuinely permitted parallel tracks. If **zero** eligible reviewers remain (all refused or quota-dead), do NOT fabricate a reviewer: log every attempt in `reviewer_attempts[]`, let the ledger derive **`UNREVIEWED`**, keep producing Kill Certificates and local falsifiers, and hold promotion/submission until an eligible reviewer returns (or the owner explicitly adjudicates).

### 5. Hard Confirmation Gates

Act autonomously on routine engineering (reading, prototyping, benchmarking, verifying, internal checkpoints), while always stopping for explicit owner sign-off before:

- Spending money or exceeding the approved compute/API budget.
- Sending external messages, public posts, or unauthorized public submissions.
- Touching credentials, OAuth flows, passwords, or wallet signing.
- Destructive infrastructure changes or overriding prior standing decisions.

## Anti-Patterns

- Using top-tier frontier reasoning models for both orchestration and every routine grunt edit until weekly quota melts.
- Retrying a flagged prompt repeatedly inside the same contaminated pane.
- Racing two hosts with separate local locks on the same submission (always hash canonical core artifacts and lock centrally).
- Running long timed jobs under a `measure.lock` -> `build.lock` hierarchy with no writer preference or queue-age alarm.
- Declaring a background task finished merely because the coordinator pane reports `idle` (verify artifacts and hashes on disk).

## Quick-Cast Invocation

```text
Cast Spell 03 (Mission Command Fleet) for {{CAMPAIGN_OR_REPO}}.
1. Run the bottleneck grill: name the single thing holding us back from the next step-change jump. Fix it now or assign one explicit owner with "Done when: <artifact>".
2. Split tiers cleanly: Orchestrator, Frontier Specialists/Refuters, fast Grunter subagents, and Heavy Compute (scheduled with realistic cores/mem, unique launch_id + runner_nonce joinability BEFORE launch, writer-preference locks + queue-age alarms, and mandatory teardown).
3. Give workers disjoint paths/worktrees, canonical-source vs deterministic cfg-matrix compaction, single authoritative publication reservation on (contest, target_id, core_digest), and durable disk handoffs (REPORT.md / handoffs/<CALLSIGN>.md).
4. Lint clean-room specs with brief_lint.py. Check provider balance and rendered pane text 5-10s after dispatch (never trust state: live alone). Isolate flagged panes; if zero eligible providers remain, derive UNREVIEWED from reviewer_attempts[] and hold promotion instead of fabricating a review.
5. Execute routine engineering autonomously; stop for owner sign-off on spend beyond budget, public posts/submissions, credentials, or destructive infra changes.
```

## Provenance

Distilled from:
- `odinfree/antigravity-neon-herdr` (`SKILL.md` sections 5-6)
- `odinfree/ecdsafail-super-collection` (`auto-autoresearch-pipeline`, `mission-command`)
- 11-lane multi-provider fleet deep-grill (`FIELD_NOTES.md`)
