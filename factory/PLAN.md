# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S323 triage upkeep: one refresh per burst, no page wider than the screen, one true grant line, no title item (upkeep lane)
Sketched 2026-12-04 00:10 UTC by Deputy Scissors. Upkeep slice (exempt from the size rule). Builder Codex, reviewer Claude. Issues: #57, #58, #59, #61.
1. #57: a burst of board-changed or changed events makes one api.get, not one per event; no raw `WataneError: too many page calls` reaches the page. Fixes #57.
2. #58: with a one-word 300-character title nothing on the page scrolls sideways at 375 px (.link-back, the Rating panel's articles, every panel). Fixes #58.
3. #59: on test-top not_granted exactly one line shows, and it names the grant that is missing. Fixes #59.
4. #61: a file's title heading (`# Plan`) is not imported as an item; check the import rule in design/FUNCTIONAL and cite its id in the test. Fixes #61.
- Touches: ui-src/ (page, tests), ui/ (rebuilt), the import code and its tests. Interfaces: none change. The kit copy stays equal to attitudes main (kit-sync green).
- Leaves out: #60 (approving ranking's cross-mod read may belong in attitudes: the build team says in the PR body where it belongs), #42, #16, #3.
- `deputy compares` the board at 375 and 1280 px with a long title and with the not_granted line against the S321 shots.

## Done

## Deputy decisions
- S321 F1.3 (Paper, 2026-12-03): option B. F-AGT-2 stands; the page follows the board's stored population, and #53 is by design.

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
