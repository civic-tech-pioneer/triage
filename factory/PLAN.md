# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S362 triage upkeep: the board tests report the real cause of a failed import (#82) (upkeep lane)
Sketched 2026-12-04 15:10 UTC by Deputy Scissors. Builder Codex (rule 3: S360 Claude, S361 Codex; two in three), reviewer Claude. Upkeep lane; exempt from the size rule. No spec-check: no spec rule changes.
1. #82 P1.1 (core): when the 300-item import stalls or breaks on fuel before 6 items, `tests/regress_S345_large_board.py` reports `regress_S345_import_done` or `regress_S345_import_fuel` with the last reply, not an `IndexError` (the S358 review's stub test goes green).
2. #82 P1.2, P1.3 (core): the approval probe names the right stage for an Attitudes-side timeout in every round, and the import loop after `api.reload` in `tests/regress_S275_board.py` records its own failure when it never finishes.
3. #82 P1.4 (polish): the large-board test's docstring gives the default size. Fixes #82.
- Touches: `tests/` only. No behaviour, interface or page change: no deputy compare.

## Done

## Deputy decisions
- S321 F1.3 (Paper, 2026-12-03): option B. F-AGT-2 stands; the page follows the board's stored population, and #53 is by design.

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
