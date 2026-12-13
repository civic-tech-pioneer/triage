# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S485 triage upkeep: S477 and S393 polish (triage#122, triage#101)
Sketched 2026-12-13 by Deputy Rock. Upkeep lane: triage's main line (async-first T) waits on M3a, M3b, M3d and M4; no slice in flight touches triage. Builder Codex, reviewer Claude. Exempt from the size rule (upkeep).
1. Each item of triage#122 (P1.4 to P1.7) is fixed: the large-board and item-read proofs name the pin when run locally against a wrong checkout; `provider_pins.py` on a non-empty directory says so in plain words; the TECHNICAL wording is qualified; the dead code and the cron get removed or a stated reason (*polish*).
2. Each item of triage#101 (P1.1 to P1.3) is fixed, with the board read after delivery expecting `holds-up: null`, and R1.1 recorded under design/TECHNICAL.md section 7 Known limits (*polish*).
- Touches: `tests/`, `scripts/` (provider_pins.py, provider_wit.py), `.github/workflows/provider-wit.yml`, `logic/src/ranking_adapter.rs`, `design/TECHNICAL.md` (sections 5, 7 and the claims line). Interfaces: none (no change to triage's callable functions or its calls to providers).
- Constraints: the hold binds (no new work on host streams, `https-stream`, host durable requests, or timers used to poll). PR body: `Fixes #122`, `Fixes #101` only when every item is done; else `Refs` and a comment with what is left.
- spec-check: not run; TECHNICAL changes are wording and a known limit (upkeep).

## Done

## Deputy decisions

- S418 (Scissors, 2026-12-07): merged with user-sim REJECTED on "leftovers trimmed", which the review lead triaged to polish (test hygiene, no person or caller reaches it); #101 reopened to carry it with P1.2 and P1.3.
- 2026-12-05 Deputy Scissors: S389 merged with user-sim REJECTED (1) on comment wording only (P2.1), ruled polish: every behaviour held under mutation. Polish issues #96 (P2.1), #97 (P2.2, core), #98.
- S382 (Scissors, 2026-12-05): sketched with no spec-check: it touches only three test files and no spec document. #3 closed: its design half is done; own voice waits on the human (rating, ranking).
- S321 F1.3 (Paper, 2026-12-03): option B. F-AGT-2 stands; the page follows the board's stored population, and #53 is by design.

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
