# Rambler Spells

> Every galactic algorithm is just one autoresearch contest away from getting practical.

An open-source collection of the **Top 4 ranked autoresearch contest spells**, distilled from Oli Freuler's notes, skills, and battle-tested workflows across CurveSmash Rambler (`8/8` `#1` campaign), Uraniborg Lab, `ecdsa.fail`, `provably.fast`, `pequalnp`, `research-gates`, and `fruit-of-the-loop`.

Everything here is stripped down to portable, secret-free, contest-agnostic operating protocols ready to paste into a fresh orchestrator chat or symlink as local agent skills.

## The Top 4 Spells

| Rank | Score | Spell | Core Mission | When to Cast |
| ---: | ---: | --- | --- | --- |
| **1** | 98/100 | [01 Floor & Burn](spells/01-floor-and-burn/SKILL.md) | Break plateaus with 3-column floor ledgers, Closing-the-Gap dual-track exploration, Rosetta shifts, and 1-hour toy falsifiers. | Starting a track, stuck at `<5%` gains, rival jump, or before killing a route. |
| **2** | 96/100 | [02 Refute, Not Review](spells/02-refute-not-review/SKILL.md) | Kill self-grading illusions with cold-read non-author refuters, 5-axis tamper mutants + Cost-Model Intent & RCI audit, shot autopsy, scope ledgers, and fail-closed gates. | Before claiming a win, trusting a green test, debugging regressions, or submitting. |
| **3** | 93/100 | [03 Mission Command Fleet](spells/03-mission-command-fleet/SKILL.md) | Scale one Rambler chat across tiers and providers with bottleneck grilling, disjoint disk handoffs, and false-positive recovery. | Running parallel workers, protecting frontier quota, or recovering stalled panes. |
| **4** | 90/100 | [04 Fruit of the Loop](spells/04-fruit-of-the-loop/SKILL.md) | Run bounded, literature-seeded, self-checkpointing campaigns with QD anti-amnesia archives and rebase-ready stacks. | Launching 8h/18h campaigns, mining papers, or defending moving leaderboards. |

## Repository Map

- [RANKING.md](RANKING.md) -- Scoring rubric, full ranking of all 10 evaluated pieces, why the Top 4 won, and what was deliberately excluded.
- [QUICK_CAST.md](QUICK_CAST.md) -- Copy-paste starter prompts (one All-in-One Rambler Opener plus four individual Quick-Cast blocks).
- [spells/01-floor-and-burn/SKILL.md](spells/01-floor-and-burn/SKILL.md) -- `rambler-floor-and-burn`
- [spells/02-refute-not-review/SKILL.md](spells/02-refute-not-review/SKILL.md) -- `rambler-refute-not-review`
- [spells/03-mission-command-fleet/SKILL.md](spells/03-mission-command-fleet/SKILL.md) -- `rambler-mission-command-fleet`
- [spells/04-fruit-of-the-loop/SKILL.md](spells/04-fruit-of-the-loop/SKILL.md) -- `rambler-fruit-of-the-loop`
- [scripts/verify_repo.py](scripts/verify_repo.py) -- Zero-dependency offline verifier (frontmatter, links, pure ASCII, no AI attribution, secret/PII scan, and tool selftests).
- [scripts/floor_ledger.py](scripts/floor_ledger.py) -- Executable Spell 01 engine (3-column Floor Ledger audit, Amdahl 0-cost ceiling, dominance-first gate, and >=3-scale toy-mirage slope check).
- [scripts/refute_gate.py](scripts/refute_gate.py) -- Executable Spell 02 engine (5-axis mutant ledger, contiguous zero-shim + all-modes gate, `cost_model_intent`, call-inclusive billing, `--receipt` `dir_sha256` binding, remote schema `required` check, cache/object/secret/ASCII/size/file-count scan).
- [scripts/rci_audit.py](scripts/rci_audit.py) -- Executable Intent-Focused RCI engine (Goal Intent Alignment, Cost-Model & Rule Spirit, End-to-End Reality, and multi-round RCI blocker/intent-gap convergence).
- [scripts/brief_lint.py](scripts/brief_lint.py) -- Executable Spell 03 clean-room brief linter (flags ops/branding clutter, safety-classifier triggers, deceptive obfuscation phrases, trailing `EOF`, and missing `PYTHONDONTWRITEBYTECODE=1` guards before worker dispatch).

## Install as Local Agent Skills

Symlink each spell under its exact frontmatter `name:` into your agent skills directory (example for `~/.agents/skills/` and `~/.claude/skills/`):

```sh
REPO="$(pwd)"
for target in ~/.agents/skills ~/.claude/skills; do
  mkdir -p "$target"
  for d in "$REPO"/spells/*; do
    name="$(awk -F': ' '/^name:/{print $2; exit}' "$d/SKILL.md")"
    ln -sfn "$d" "$target/$name"
  done
done
```

## Verify Offline

```sh
python3 scripts/verify_repo.py
```

## Provenance & Hygiene

- Built solely from distilled workflow patterns; **zero** API keys, tokens, wallet addresses, seed phrases, or personal identifiers are stored in this repository.
- Pure English, plain ASCII.
- Licensed under the [MIT License](LICENSE).
