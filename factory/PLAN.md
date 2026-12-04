# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S355 triage upkeep: the 300-item proof and the approval probe (#76) (upkeep lane)
Sketched 2026-12-04 13:20 UTC by Deputy Rock. Builder Codex (rule 3: S353 Claude), reviewer Claude. Upkeep lane; exempt from the size rule. rating#68 (S351) fixed the fuel cause, so the 300-item run can now pass.
1. #76 P1.1: `tests/regress_S345_large_board.py 300` runs on the real programs in CI (a slow job is fine) against rating main, and passes: import, `get` under both lenses, a rating confirmed on Attitudes that shows in the next `get` (F-RAT-2, F-RNK-2 at 300 items).
2. #76 P1.3: a Chromium probe shows that a Create board waiting for approvals keeps its notice across a reload and is made once the person approves on the Attitudes page.
- Touches: `tests/`, `.github/workflows/` (the slow job and the rating ref), TECHNICAL 7 (the fuel limit line is no longer a limit). No behaviour change, no interface change. Fixes #76.
- No page change: no deputy compare.

## Done

## Deputy decisions
- S321 F1.3 (Paper, 2026-12-03): option B. F-AGT-2 stands; the page follows the board's stored population, and #53 is by design.

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
