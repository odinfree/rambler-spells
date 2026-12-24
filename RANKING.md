# Ranking of Autoresearch Contest Notes, Skills & Workflows

This ranking evaluates the notes, skills, doctrines, and campaign workflows across Oli Freuler's local skill stores (`~/.agents/skills/`, `~/.gemini/config/plugins/migrated-settings/skills/`), private/public repos (`ecdsafail-super-collection`, `curvesmash-paper-lab`, `research-gates`, `astra-research-lab`, `antigravity-neon-herdr`), and campaign scratch notes, specifically for running an autonomous research contest like **CurveSmash Rambler** (`yukon.org/curvesmash`, `ecdlp.live`, `ecdsa.fail`, `provably.fast`, `pequalnp`).

## Scoring Rubric (100 Points Total)

Each contender was scored on four equally weighted criteria (25 points each):

1. **Non-Incremental Score Leverage (25):** Does it produce step-change discontinuities (`-30%` to `-90%`) and prevent wasted compute on saturated buckets?
2. **Cross-Contest Transferability (25):** Does it work out of the box across cryptanalysis, compilers, GPU kernels, Lean proofs, and algorithm contests without hard-coding one contest's ABI?
3. **Battle-Proven Evidence (25):** Is it backed by real leaderboard results (CurveSmash `8/8` `#1`, `ecdsa.fail`, `provably.fast`, `pequalnp`) rather than untested theory?
4. **Operational Castability (25):** Can a fresh orchestrator chat execute it immediately with minimal setup ceremony and zero fragile infrastructure dependencies?

## Full Ranking (10 Evaluated Contenders)

| Rank | Contender | Score | Breakdown (Lev / Xfer / Evid / Cast) | Verdict |
| ---: | --- | ---: | --- | --- |
| **1** | [Spell 01: Floor & Burn](spells/01-floor-and-burn/SKILL.md) | **98** | 25 / 25 / 25 / 23 | **TOP 4 (Selected)** -- Merges 3-column `floor-ledger`, BTHD, Closing-the-Gap rule, `rosetta-translation`, `dead-end-prohibition-goal`, `relax-then-ratchet`, and 1-hour toy falsifier. |
| **2** | [Spell 02: Refute, Not Review](spells/02-refute-not-review/SKILL.md) | **96** | 23 / 25 / 25 / 23 | **TOP 4 (Selected)** -- Merges cold-read non-author refuter (Carbon/Neon pattern), 5-axis tamper mutants + Cost-Model Intent & RCI audit, paired measurement + `shot-autopsy`, scope ledger, and fail-closed release gate. |
| **3** | [Spell 03: Mission Command Fleet](spells/03-mission-command-fleet/SKILL.md) | **93** | 22 / 24 / 24 / 23 | **TOP 4 (Selected)** -- Merges bottleneck-grilling loop, model-tier quota economics, disjoint worktrees + disk handoffs, `antigravity-neon-herdr`, clean-room false-positive recovery, and Nomad scheduling. |
| **4** | [Spell 04: Fruit of the Loop](spells/04-fruit-of-the-loop/SKILL.md) | **90** | 22 / 24 / 22 / 22 | **TOP 4 (Selected)** -- Merges 8h/18h bounded loop contract, Elicit/arXiv LaTeX mining, QD/MAP-Elites anti-amnesia ledger, `checkpoint-before-pivot`, and `leader-rebase-stack`. |
| 5 | Sakana `AI-Scientist-v3` + `ShinkaEvolve` QD Stack | 84 | 23 / 20 / 23 / 18 | **Folded into Spells 01 & 04.** High novelty power in CurveSmash (`Chuchichaeschtli`), but requires dedicated host setup (`ironpillar`/cluster), so its QD archive and wake-sleep principles were distilled rather than shipped as a standalone infra dependency. |
| 6 | Kaiyi Zhang 13-Stage `research-gates` | 83 | 22 / 23 / 21 / 17 | **Distilled into Spells 01, 02, 04.** Strongest formal anti-vacuity and prohibition-goal discipline in the corpus (`goal_lint.py`, `scope_audit.py`, `checkpoint_gate.py`). The full 13-stage ceremony is heavier than needed for fast contest loops; the highest-leverage gates are embedded directly in Spells 01, 02, and 04. |
| 7 | The Five Friends (`odinfree-five-friends`) | 81 | 22 / 19 / 24 / 16 | **Partially folded into Spell 01.** `floor-ledger` is the backbone of Spell 01, with `rebind-the-binder` and `shrink-the-kill-shadow` woven into Step 4. `exhume-fossil-twins` and `toll-collector` stay specialist plays for mature multi-tree circuit boards. |
| 8 | `leader-rebase-stack` + `shadow-harvest` | 78 | 19 / 19 / 22 / 18 | **Folded into Spells 01 & 04.** Essential when rivals constantly land rows on shared/leased boards (`pequalnp`, `ecdsa.fail`), but secondary to core breakthrough discovery and refutation. |
| 9 | Calibrated Static Cost Proxy & `lambda-exchange-desk` | 74 | 20 / 15 / 22 / 17 | **Specialist companion (not Top 4).** Extremely high ROI when official evaluation takes minutes or trades failure rate for gate count, but too domain-specific for a universal Top 4. |
| 10 | Typed Triage (`Jev`/`TypeSafe`) & Cloud GPU Wrappers (`colab-lane`/`Vast.ai`) | 71 | 15 / 20 / 18 / 18 | **Supporting tools inside Spells 03 & 04.** Strong force multipliers for cheap classification and capped GPU bursts, but not strategic contest doctrines on their own. |

## Why These Exact 4 Won

A Rambler-style autoresearch contest fails in exactly four predictable ways:

1. **You optimize the wrong thing** (polishing `< 20%` buckets or killing a new algorithm on Build #1) -> solved by **Spell 01 (Floor & Burn)**.
2. **You fool yourself** (self-graded checks, vacuous tests, unmeasured extrapolations, failed submissions) -> solved by **Spell 02 (Refute, Not Review)**.
3. **You stall the fleet** (melting frontier quota on grunt edits, colliding on files, retrying in filter-flagged panes) -> solved by **Spell 03 (Mission Command Fleet)**.
4. **You lose compounding memory** (forgetting dead ends, missing paper seeds, dropping state across resets or moving leaders) -> solved by **Spell 04 (Fruit of the Loop)**.

Together, the four spells form a complete closed loop: **find the discontinuity -> prove it cannot lie -> scale the fleet cleanly -> compound across resets.**

## What Was Deliberately Excluded

- **All secrets, credentials, and personal data:** Live API keys, tokens, SSH/VNC credentials, wallet private/public addresses, seed phrases, passwords, and personal IDs present in raw scratch notes were strictly excluded.
- **Unrelated domains:** Non-contest product drafts, brand color palettes, social-media scripts, ecosystem vocabulary lists, and personal admin notes.
- **Single-contest hard-coded constants:** Curve-, prime-, or qubit-count-specific magic numbers from one board (`Q=660..798`, specific prime moduli, or exact archive byte limits) were generalized into clean contract placeholders so every spell transfers cleanly.
