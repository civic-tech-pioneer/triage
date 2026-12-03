# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S321 triage upkeep: requirement pins, Lens and error lines that stay true, Compare fits (upkeep lane)
Sketched 2026-12-03 13:05 UTC by Deputy Rock. Upkeep slice (exempt from the size rule). Builder Codex (rule 3 would pick Claude; overridden: Claude weekly usage at 94% until 00:00 UTC), reviewer Claude. Issues: #54 (core), #53, #52, #51, #50.
1. #54: a test names F-ITM-3 and F-RNK-1 beside the assertion that checks each; an id with no behaviour behind it is reported in the PR body, not built. Fixes #54.
2. #53: the Lens select changes only when the person changes it; a refresh or a new rating never switches it to "People only". Fixes #53.
3. #52, #51: an error line names the failure in words (no raw "Error: role_conflict") and goes away once a later run succeeds. Fixes #52, #51.
4. #50: with a long item title the Compare selects stay inside the Order panel at 375 and 1280 px. Fixes #50.
- Touches: ui-src/ (page, tests), ui/ (rebuilt), tests/. Interfaces: none change. The kit copy stays equal to attitudes main (kit-sync green).
- Leaves out: #42 parity gaps, #16 (needs a spec rule), #3 (waits for D-AUTH).
- `deputy compares` the Order panel and a board with an error line at 375 and 1280 against the S313 shots.

## Done

## Deputy decisions

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
