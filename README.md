# Rambler Spells

> Every galactic algorithm is just one autoresearch contest away from getting practical.

An open-source collection (v2.0) of the **Top 4 ranked autoresearch contest spells**, distilled from battle-tested workflows across CurveSmash Rambler, Uraniborg Lab, `ecdsa.fail`, `provably.fast`, `pequalnp`, `research-gates`, and `fruit-of-the-loop` -- and stress-tested by an **11-lane, 2-round multi-provider fleet deep-grill** across Anthropic, OpenAI, and Google frontier agents (see [FIELD_NOTES.md](FIELD_NOTES.md)).

Everything here is stripped down to portable, secret-free, contest-agnostic operating protocols and **5 zero-dependency stdlib engines** that execute real artifacts instead of trusting self-attested JSON booleans.

## The Top 4 Spells

| Rank | Score | Spell | Core Mission | When to Cast |
| ---: | ---: | --- | --- | --- |
| **1** | 98/100 | [01 Floor & Burn](spells/01-floor-and-burn/SKILL.md) | Break plateaus with reconciled 3-column floor ledgers, gap-share dominance, `Decimal` outward rounding, Closing-the-Gap dual-track exploration, Rosetta shifts, and 1-hour toy falsifiers. | Starting a track, stuck at `<5%` gains, rival jump, or before killing a route. |
| **2** | 96/100 | [02 Refute, Not Review](spells/02-refute-not-review/SKILL.md) | Kill self-grading illusions with cold-read non-author refuters, live post-repin 5-axis mutants + specificity controls, positive-ablation witnesses, provenance-closed ledgers, and retraction gating. | Before claiming a win, trusting a green test, debugging regressions, retracting, or submitting. |
| **3** | 93/100 | [03 Mission Command Fleet](spells/03-mission-command-fleet/SKILL.md) | Scale one Rambler chat across tiers and providers with bottleneck grilling, central publication locks, writer-preference scheduling, zero-eligible-reviewer handling, and clean-room recovery. | Running parallel workers, protecting frontier quota, or recovering stalled panes. |
| **4** | 90/100 | [04 Fruit of the Loop](spells/04-fruit-of-the-loop/SKILL.md) | Run bounded, literature-seeded, self-checkpointing campaigns with QD anti-amnesia archives, anti-self-destruction scan scripts, retraction receipts, and rebase-ready stacks. | Launching 8h/18h campaigns, mining papers, or defending moving leaderboards. |

## Repository Map

- [RANKING.md](RANKING.md) -- Scoring rubric, full ranking of all 10 evaluated pieces, why the Top 4 won, and what was deliberately excluded.
- [FIELD_NOTES.md](FIELD_NOTES.md) -- Findings from the 11-lane, 2-round multi-provider fleet deep-grill that drove v2.0.
- [QUICK_CAST.md](QUICK_CAST.md) -- Copy-paste starter prompts (one All-in-One Rambler Opener plus four individual Quick-Cast blocks).
- [spells/01-floor-and-burn/SKILL.md](spells/01-floor-and-burn/SKILL.md) -- `rambler-floor-and-burn`
- [spells/02-refute-not-review/SKILL.md](spells/02-refute-not-review/SKILL.md) -- `rambler-refute-not-review`
- [spells/03-mission-command-fleet/SKILL.md](spells/03-mission-command-fleet/SKILL.md) -- `rambler-mission-command-fleet`
- [spells/04-fruit-of-the-loop/SKILL.md](spells/04-fruit-of-the-loop/SKILL.md) -- `rambler-fruit-of-the-loop`
- [scripts/floor_ledger.py](scripts/floor_ledger.py) -- Spell 01 engine (`audit`, `slope`, `selftest`): share-to-measured reconciliation, subtraction-plug drift, gap-share dominance (`>80%`), Amdahl ceiling, `Decimal` outward rounding / `[lo, hi]` enclosures / `metric_scope`, exact `int_gates`, and `>=3`-scale slope (`SCALE_UNBUILDABLE`).
- [scripts/refute_gate.py](scripts/refute_gate.py) -- Spell 02 static/patch/receipt/ledger engine (`check`, `patch`, `selftest`): evidence-bound `{cmd, rc, log_path, log_sha256}` checks, mandatory `--receipt` for release, signed `cost_model_intent` citations (absorbed from retired `rci_audit.py`), provenance closure (`THIRD_PARTY` / derived `UNREVIEWED`), `k*u + sum(|unbilled|)` reserve taxonomy, binary-aware `dir_sha256` (includes `.so`/`.o`), `SHA256SUMS.txt`, `<!--RECON-->` cross-doc reconciliation, scoped `Decimal` inequalities, secret/`PUBLIC_HEX:` + abs-path scans, and unified-patch contract checks.
- [scripts/live_gate.py](scripts/live_gate.py) -- Spell 02 runtime engine (`mutants`, `controls`, `join`, `paired`, `selftest`): live post-repin mutant execution with read-only immutability and benign no-op specificity checks, control liveliness + positive-ablation witness + self-excluded exact-count canaries, unique `launch_id`/`runner_nonce`/`raw_log_sha256` join + `Decimal` score replay, and randomized AB/BA paired tail/jitter/drift gating.
- [scripts/brief_lint.py](scripts/brief_lint.py) -- Spell 03 clean-room brief linter (`check`, `selftest`): zero false positives on math/verification terms; catches non-ASCII, trailing `EOF`, missing bytecode guards, un-negated deceptive phrasing, and opt-in `--forbid-word` ops terms.
- [scripts/verify_repo.py](scripts/verify_repo.py) -- Zero-dependency offline verifier (frontmatter, links, zero `__pycache__`, pure ASCII, zero AI attribution / private hostnames / abs paths / secrets, noreply-only git log, all 4 engine selftests under `python3 -I -B`, and `brief_lint.py` specificity check on our own docs).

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
python3 -I -B scripts/verify_repo.py
```

## Provenance & Hygiene

- Built solely from distilled workflow patterns; **zero** API keys, tokens, wallet addresses, seed phrases, private hostnames, or personal identifiers are stored in this repository.
- Pure English, plain ASCII.
- Licensed under the [MIT License](LICENSE).
