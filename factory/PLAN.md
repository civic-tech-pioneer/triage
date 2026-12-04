# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S345 triage upkeep: large boards, a lost pending board, the S339 leftovers (upkeep lane)
Sketched 2026-12-04 10:40 UTC by Deputy Paper. Builder Claude (rule 3: S343 and S344 are Codex), reviewer Codex. Upkeep lane; exempt from the size rule. spec-check: spec-lint only at 8f3f5c9 (PASS, warnings only).
Outcomes are each issue's check, guards and core first:
1. #70 (core): a board of 300 items loads and refreshes on rating's scores-changed without a fuel error.
2. #71 (core): after a page reload, either a pending Create board is still made when the person comes back, or its notice is gone.
3. #73: the S339 alert ruling pinned by the tests the r3 review gives; the stale-notice risk recorded in design/TECHNICAL.md section 5 beside the detail-load limit; the pre-existing page wording it lists (mods named on a failing board load, stale grant notice, raw clipboard error, the Test-the-top label before a first test) fixed where cheap.
4. #72 (polish): a tested row names its question by title, or shows no id.
5. #60: check on current attitudes main that ranking's read of `local/triage#triage.item` can be approved on the Attitudes page; close #60 with the commit that did it, or fix triage's declaration.
- Touches: logic/ (board read size), ui-src/ + ui/, tests/, design/TECHNICAL.md. Interfaces: none changed; C2/C4 calls as on main.
- `deputy compares` the board's alerts and a tested row at 375 and 1280, light and dark, against main.

## Done

## Deputy decisions
- S321 F1.3 (Paper, 2026-12-03): option B. F-AGT-2 stands; the page follows the board's stored population, and #53 is by design.

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
