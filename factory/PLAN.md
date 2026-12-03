# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S313 triage upkeep: scores in one unit, empty rows said, tests pinned (upkeep lane)
Upkeep slice (exempt from the size rule). Builder Codex, reviewer Claude. Issues in order: #43 (core), #47 (core), #45, #46, #44 (polish).
1. #43: every score on the page shows in the rating scale's own unit with one decimal (Rating panel "Score 8.0", not 8000.00), the same as the opened row's table. Fixes #43.
2. #45: opening a row with no ratings shows a 'No ratings yet' line, so Alice can tell an empty row from one still loading. Fixes #45.
3. #46: at 1280 px every column of the opened row's detail (Basis, State, Provenance) is readable with no hidden horizontal scroll, as at 375 px. Fixes #46.
4. #47: a test names each id it checks for F-ITM, F-OUT, F-RAT, F-RNK, F-TOP ids listed in #47; any id with no behaviour behind it is reported in the PR body, not built. Fixes #47.
5. #44: the S310 test hygiene items (kit_sync gaps, vacuous wait, stubs restored, jsdom width) are fixed. Fixes #44.
- Touches: ui-src/ (page, tests), tests/. No interface with another project changes; no spec text changes, except an id reported unbuilt (the deputy places it).
- Leaves out: #42 parity gaps (a story, its own slice), #16 (needs a spec rule), #3 (waits for D-AUTH).
- `deputy compares` the Rating panel and opened row at 1280 and 375 against the S310 shots before merge.

## Done

## Deputy decisions

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
