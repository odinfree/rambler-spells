---
name: rambler-fruit-of-the-loop
description: Run a bounded, self-checkpointing, literature-seeded autoresearch loop that compounds knowledge across sessions, quota resets, and moving leaderboards. Combines a fixed wall-clock and budget contract, Elicit/arXiv/OpenAlex primary-source seeding, a Quality-Diversity anti-amnesia archive, checkpoint-before-pivot with rebase-ready stacks, and compounding skill distillation. Use for multi-hour autonomous campaigns (e.g., 8h or 18h runs) or when restarting a long research campaign cleanly.
---

# Spell 04: Fruit of the Loop

> Every galactic algorithm is just one autoresearch contest away from getting practical.

Distilled from Oli Freuler's 8h/18h deep autoresearch prompts, `fruit-of-the-loop`, `bitwonka-loop-engine`, `curvesmash-paper-lab/sakana-lab/BREAKTHROUGH_STACK.md` (Sakana AI-Scientist-v3 + ShinkaEvolve MAP-Elites QD archive), `elicit-research`, `arxiv-portable-research`, `research-gates` (`checkpoint-before-pivot`), and `leader-rebase-stack`.

## When to Cast

- Starting or resuming an autonomous multi-hour research campaign (e.g., 8-hour or 18-hour horizon).
- Mining papers (arXiv, IACR ePrint, OpenAlex, Elicit) for concrete algorithmic breakthroughs to port into code.
- Preventing amnesia across session restarts, context compactions, and quota resets.
- Competing on a moving leaderboard where rivals keep pushing new leaders while your stack is in flight.

## The 5-Part Protocol

### 1. Bounded Loop Contract

Before launching any cycle, pin five fields in the campaign's private repo:

1. **Objective & Exact Metric:** The real evaluator formula, validity contract, and target bar.
2. **Horizon:** Fixed wall-clock deadline (preserve the original deadline across resumes; never silently renew from a compaction or retry).
3. **Single Budget Ledger:** One authoritative rolling-24h cap across all metered APIs and paid compute shared across every host and lane. Reserve max exposure before launching; keep unknown costs reserved until settled.
4. **Coordinator Lock:** One authoritative coordinator per campaign owning shared state, git merges, and spending.
5. **The Core Cadence:**
   `question -> literature / first-principles -> falsifiable hypothesis -> smallest decisive experiment -> independent verify -> record -> follow-up questions`

State the objective, deadline, remaining budget, ownership, and live tools at startup, then execute. Do not claim unattended scheduling works unless a real heartbeat/scheduler is verified active.

### 2. Systematic Literature Seeding (De-Galactic Mining)

Mine primary literature for **portable mechanisms**, not paper counts or summaries:

- **Elicit systematic review:** Use for deep unresolved bottlenecks or when needing a cross-field perspective (high-recall search, thorough abstract/full-text screening, structured extraction). Check `GET /usage` first and reuse sessions; if Elicit returns `403`/quota error, fall back cleanly to `arXiv` LaTeX + `IACR ePrint` + `OpenAlex` + live CAS without stalling.
- **No prose-only brainstorms:** Ban unanchored "council" files with zero live tool calls. Require verbatim MCP/CAS/LaTeX receipts (exact paper ID + theorem/equation number + toy-instance execution output) for every claimed mechanism.
- **arXiv / IACR ePrint LaTeX source & citation trails:** Read the actual equations, assumptions, constants, and hidden bottlenecks in the source LaTeX (not just abstracts).
- **0-day preprint & rival-diff radar:** On active leaderboards, check new daily preprints and recent rival score jumps before each cycle so fresh breakthroughs are ported before rivals stabilize them.
- **De-galactic audit:** Separate asymptotic tricks (large galactic constants) from mechanisms that win at the contest's real input size.
- **Seed extraction:** Convert every promising lemma into one concrete card:
  - *Mechanism & primary source*
  - *Exact substitution into our pipeline*
  - *Optimistic net effect at contest parameters*
  - *Cheapest falsifier (`<= 60 min`)*

### 3. Quality-Diversity Archive & Anti-Amnesia Ledger

Avoid greedy hill-climbing that erases promising diverse lineages before they mature. Maintain compact persistent state inside the private campaign repo (e.g., `loops/<campaign>/`):

- `CONFIG.md` -- horizon, budget, evaluator, coordinator lock.
- `QUEUE.md` -- distinct pending questions deduplicated by mechanism.
- `FINDINGS.md` -- concise ranked digest of validated wins and live leads.
- `DEAD_ENDS.md` -- every failed attempt logged with ID, baseline, tested scope, failure mode (`UNSAT` | `TIMEOUT` | `BYTE_IDENTICAL` | `DOMINATED` | `OVERFIT`), and reopening condition. **Never record a timeout as impossibility.**
- **Quality-Diversity (MAP-Elites) buckets:** When exploring many variants (or running ShinkaEvolve / evolutionary loops), partition archive slots by structural behavior descriptors (e.g., `(algorithm_family, memory_regime, representation_class)`) so mature incumbents cannot evict young wall-breakers.

### 4. Checkpoint-Before-Pivot & Rebase-Ready Stack

1. **Checkpoint before every major pivot, refactor, or session exit:**
   - Clean commit + immutable git tag.
   - SHA-256 manifest of key artifacts and scripts.
   - Exact one-command replay recipe and current verified baseline score.
2. **Rebase-ready patch stack (for fast-moving leaderboards):**
   - Store independent wins as ordered, idempotent patches (`stack/NN-slug/`) that rebase cleanly onto whatever submission currently leads.
   - Re-score the current live leader before restacking so gains are always measured honestly.
   - Gate submissions on beating the live leader by an explicit margin *at submission time*.

### 5. Compounding Skill Distillation & Clean Closeout

- **Commit regularly to a private repo:** Push validated mechanisms, replay verifiers, and Kill Certificates throughout the campaign (author as owner only; zero AI co-author lines; zero secrets).
- **Distill wins into reusable skills:** After landing a breakthrough or surviving a painful failure mode, extract the general rule into a clean `SKILL.md` so the next contest starts from this contest's ceiling.
- **Closeout & remote verdict verification:** Never mark a submission `LIVE_ACCEPTED` while it sits in `validating`/`queued`. Wait for or fetch the final remote verdict; if rejected, copy the verbatim remote `rejectionReason` straight into `DEAD_ENDS.md` and turn every caught flaw into a permanent Spell 02 / `rci_audit.py` / `refute_gate.py` regression (including any cost-model intent violation, not just numeric bugs). At deadline, stop new dispatches, reconcile and tear down all owned paid resources/jobs, settle actual costs in the ledger, pause any scheduler, record `LIVE_ACCEPTED` vs `STAGED_AUDITED` vs `KILLED` results, and write the next-session resumption note.

## Anti-Patterns

- Running an unbounded "never stop" loop with no deadline, budget ledger, or closeout plan.
- Chasing paper counts instead of extracting one falsifiable mechanism tied to the floor ledger.
- Recording timeouts or OOMs as "mathematically impossible."
- Storing verified results only inside a chat thread instead of committing replayable artifacts to git.
- Copying old contest-specific constants into a new contest without verifying the contract matches.

## Quick-Cast Invocation

```text
Cast Spell 04 (Fruit of the Loop) on {{PROJECT_OR_CONTEST}} (repo: {{PRIVATE_REPO}}, horizon: {{HORIZON}}, rolling-24h budget: {{BUDGET}}).
1. Pin Config, single Budget Ledger, and Coordinator Lock first. Run the cadence: question -> literature/first-principles -> falsifiable hypothesis -> smallest decisive experiment -> independent verify -> record -> follow-ups.
2. Mine primary literature (Elicit after `GET /usage`, falling back to arXiv/ePrint LaTeX + OpenAlex + CAS on `403`/quota) for portable, non-galactic mechanisms. Ban prose-only brainstorms: require verbatim tool/theorem/CAS receipts tied to our Floor Ledger.
3. Keep anti-amnesia state on disk (QUEUE.md, FINDINGS.md, DEAD_ENDS.md with exact failure modes -- never log a timeout as impossibility) and partition diverse ideas in a QD archive so incumbents never evict young wall-breakers.
4. Before every pivot or handover, create an immutable checkpoint (commit + tag + SHA-256 manifest + replay command). On moving leaderboards, keep wins as rebaseable patches (stack/NN-slug/).
5. Commit validated findings, verifiers, and distilled reusable skills to {{PRIVATE_REPO}} regularly. Never mark `validating`/`queued` as accepted; verify final remote verdicts and log verbatim rejection reasons as Spell 02 regressions. At deadline, stop/reconcile owned jobs and paid resources and write a crisp closeout.
```

## Provenance

Distilled from:
- Local skill `fruit-of-the-loop` and `bitwonka-loop-engine` (`BitWonka/loop-engine`)
- `odinfree/curvesmash-paper-lab` (`sakana-lab/BREAKTHROUGH_STACK.md`)
- `odinfree/research-gates` (`checkpoint-before-pivot`)
- Local skills `elicit-research`, `arxiv-portable-research`, and `leader-rebase-stack`
- Oli Freuler's 8h/18h deep autoresearch campaign prompts
