# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S364 triage upkeep: the approval probe blames the right side, and the board tests' last loose ends (#85) (upkeep lane)
Sketched 2026-12-04 15:40 UTC by Deputy Scissors. Builder Codex (rule 3: S362 Codex, S363 Claude), reviewer Claude. Upkeep lane; exempt from the size rule. No spec-check: no spec rule changes. This closes the chain of review polish on these three test files (#79, #82, #85): wording-only findings on them go to one issue, not another slice.
1. #85 P1.1, P1.2 (core): a hang in each step of the approval probe (new page, Attitudes grant, triage reload) is reported under that step's own stage, never the previous round's or the other program's.
2. #85 P1.3, P1.4 (core): the large-board test refuses a size below 6 with a message, and the reload import loop stops on its first error reply as the first loop does.
3. #85 P1.5 (polish): the large-board docstring wraps evenly. Fixes #85.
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
