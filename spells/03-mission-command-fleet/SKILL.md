---
name: rambler-mission-command-fleet
description: Scale one orchestrator chat into a coordinated multi-provider, multi-tier agent fleet without melting frontier quota, colliding on files, or stalling on false-positive provider filters. Combines the "What is holding us back?" grilling loop, role/model-tier economics, disjoint ownership with durable disk handoffs, clean-room scope separation with false-positive recovery, and hard confirmation gates. Use when running parallel workers across machines or providers, managing quota resets, or unsticking a multi-agent campaign.
---

# Spell 03: Mission Command Fleet

> Keep it simple. Name the single binding bottleneck, assign one disjoint owner, protect frontier quota, and keep state on disk.

Distilled from Oli Freuler's Mission Command and bottleneck-grilling prompts, `Pro tip meta` model-tier notes, `odinfree/antigravity-neon-herdr` (sections 5-6), Oli's false-positive classifier takeover rule, `haotang-derived/auto-autoresearch-pipeline` role separation, and Nomad (`nrun`) compute scheduling rules.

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
5. **Pivot over sunk cost:** When honest call-inclusive re-billing erodes a candidate's net win below its risk-adjusted bar (or forces novel fragile assembly for marginal gain), pivot cleanly on disk instead of throwing more quota at it.
6. Repeat on every cycle. When a lane finishes and goes idle, point it straight at the next highest-leverage item on the bottleneck list.

### 2. Role Separation & Model-Tier Economics

Do not burn frontier reasoning quota on mechanical work. Separate roles cleanly:

| Role | Recommended Tier | Responsibilities | Must NOT Do |
| --- | --- | --- | --- |
| **Orchestrator** | Frontier (high/xhigh) | Owns floor ledger, disjoint task boundaries, git/submissions, and stop/pivot calls. | Do not get trapped executing long grunt loops. |
| **Specialists / Refuters** | Frontier max/xhigh (mix orchestrator/high tiers on routine follow-ons) | Representation shifts, proofs, architecture design, cold-read refutation. | Do not pin every lane to max/`xhigh` or run repetitive sweeps and log parsing. |
| **Grunters** | Fast / lower-tier model | Mechanical sweeps, test harnesses, log extraction, formatting, routine edits. | Do not approve final architecture or sign off reviews. |
| **Heavy Compute** | Scheduled cluster (`nrun` / Nomad) or bounded cloud GPU lane | Multi-GB or multi-minute CPU/GPU hunts, evaluations, builds. | Do not pile heavy jobs onto interactive coordinator hosts. |

Heavy compute hygiene:
- Always declare realistic `--cores` and `--mem-mb` on scheduled jobs (`nrun`).
- Pin cloud GPU runs with explicit budgets, checkpoint directories, and mandatory teardown verification (stop only sessions you started; verify zero leftover owned sessions).
- Use `herdr-core` (`hc run --bg --keep --outlive-parent`) when launching persistent workers that must survive parent exits, and remember caller environment variables do not automatically cross `hc run`.
- **Proactive pre-integration refutation:** Run Spell 02 cold-read refutation on every standalone new kernel/lever *before* spending quota packaging multi-track submissions.

### 3. Disjoint Ownership & Durable Disk Handoffs

1. **Partition by region, not overlapping techniques.** Assign each worker exclusive files, directories, or git worktrees so two agents never race on the same lines.
2. **Require durable disk handoffs before rotation or compaction.** Every worker writes verified facts, exact file hashes, replay commands, and open questions to disk (`STATUS.md`, `REPORT.md`, or `handoffs/<CALLSIGN>.md`).
3. **Owner-question mailbox:** Reserve one append-only file (`handoffs/<CALLSIGN>.md` with timestamp, question, options, recommendation, deadline, and safe default) for genuine owner decisions so routine 95% execution keeps moving without blocking.
4. **Cross-machine clarity:** Name the target host explicitly in every command or handoff note (no ambiguous "on the box").

### 4. Clean-Room Scope Separation & False-Positive Recovery

Automated safety classifiers on coding providers can false-positive on legitimate engineering benchmarks (cryptanalysis bounds, proof-of-work kernels, sandbox tooling). Never bypass real safety controls, and **never disguise projects inside fake renamed ("Truman Show") repos** -- modern models detect inconsistent renames and treat obfuscation itself as suspicious.

Instead, operate with honest engineering scope separation:

1. **Separate pure engineering specs from ops/branding:** Give coding workers truthful, self-contained mathematical, compiler, or kernel specs with local test fixtures. Keep contest branding, remote SSH/rental plumbing, and submission checklists in the coordinator/ops lane.
2. **Verify provider balance and rendered pane text 5-10 seconds after dispatch:** Never trust `state: live` alone. Read the rendered pane (`hc read <pane>`) to catch silent TUI billing/auth errors (e.g., `Insufficient Balance`, expired keys), paste-without-Enter drafts, workspace trust dialogs, immediate refusals, or silent downgrade banners (e.g., switched to a weaker model). Keep a verified fallback provider ready.
   - **Stale cached sessions after CLI login/update:** Running worker PIDs keep their old auth session in memory. If a fresh shell `usage` check shows healthy quota while existing panes still report `Out of AI credits` / auth errors, do **not** declare the account exhausted -- retire the stale PIDs and relaunch fresh processes (optionally resuming saved conversation IDs).
   - **Wait for turn finalization before retiring signaling workers:** Workers frequently send their completion message before writing the final manifest entry. Confirm `status == done` and run final checksum verification *before* `hc kill && hc rm`.
3. **Isolate contaminated panes instead of retrying in place:** Once a session history contains a flagged turn, retrying structural prompts in that same pane burns quota on repeated refusals.
   - Stop sending structural-design prompts to the flagged pane.
   - Reassign it only to its accepted narrow scope (such as independent arithmetic diff/hash checks), or retire it.
   - Inspect the files and artifacts produced right before interruption, verify them independently, and continue cleanly in a fresh unflagged session or provider off disk state.
4. **Domain-fit provider routing:** When a provider refuses a domain by policy (not a noisy wording false positive -- e.g., it declines cryptanalytic optimization or cost modeling even under plain technical framing), do NOT retry or try to disguise the context. Route that provider cleanly to genuinely permitted parallel tracks (e.g., proofs, compilers, defensive engineering) and run the refused track exclusively on eligible providers.

### 5. Hard Confirmation Gates

Act autonomously on routine engineering (reading, prototyping, benchmarking, verifying, internal checkpoints), while always stopping for explicit owner sign-off before:

- Spending money or exceeding the approved compute/API budget.
- Sending external messages, public posts, or unauthorized public submissions.
- Touching credentials, OAuth flows, passwords, or wallet signing.
- Destructive infrastructure changes or overriding prior standing decisions.

## Anti-Patterns

- Using top-tier frontier Opus/Astra/Neon XHigh for both orchestration and every routine subagent edit until weekly quota melts.
- Retrying a flagged prompt 5 times inside the same contaminated pane.
- Letting chat transcripts hold the only copy of verified numbers and hashes.
- Two workers editing the same file or sharing the same scratch directory without worktree isolation.
- Declaring a background task finished merely because the coordinator pane reports `idle` (verify artifacts on disk).

## Quick-Cast Invocation

```text
Cast Spell 03 (Mission Command Fleet) for {{CAMPAIGN_OR_REPO}}.
1. Run the bottleneck grill: name the single thing holding us back from the next step-change jump. Fix it now or assign one explicit owner with "Done when: <artifact>".
2. Split tiers cleanly: Orchestrator (owns ledger, boundaries, git, pivots), Frontier Specialists/Refuters (max/xhigh, cross-provider), Grunter subagents (fast/lower-tier for sweeps/harnesses/edits), and Heavy Compute (scheduled via nrun/Nomad or capped cloud lane with mandatory teardown).
3. Give every worker disjoint paths/worktrees and require durable disk handoffs (REPORT.md / handoffs/<CALLSIGN>.md with exact hashes and replay commands).
4. Use clean-room engineering specs (self-contained math/kernel + local fixture; keep contest ops in coordinator lane). Pre-check provider balance/auth and read rendered pane text 5-10s after dispatch (never trust `state: live` alone -- catch `Insufficient Balance`, unsent drafts, or silent downgrades). If a pane trips a false-positive filter, do NOT retry in place -- inspect its last disk artifacts, isolate or reassign it to narrow verification, and continue cleanly in a fresh pane off disk. Run proactive pre-integration refutation before multi-track packaging, and pivot off thin contingent gambles early.
5. Execute routine engineering autonomously; stop for owner sign-off on spend beyond budget, public posts/submissions, credentials, or destructive infra changes.
```

## Provenance

Distilled from:
- `odinfree/antigravity-neon-herdr` (`SKILL.md` sections 5-6)
- `odinfree/ecdsafail-super-collection` (`skills/haotang-derived/auto-autoresearch-pipeline/`, `skills/odinfree-campaign-skills/mission-command/`)
- Oli Freuler's Mission Command, model-tier economics, Nomad scheduling, and false-positive recovery notes
