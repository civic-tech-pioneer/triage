# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S285: triage upkeep after S275 (batch comparer, R3.1, polish)

Sketched 2026-12-02 11:40 UTC by Deputy Rock. Upkeep lane. Builder claude, reviewer codex. Exempt from the size rule (upkeep). spec-check: not rerun (docs-only records into design/TECHNICAL.md 7; last a91fa2d).
Issues, guards first: #6 (core: "Run up to 20 pairs" stops with already_claimed after the first pair; the review's red test `regress_S275_batch_comparer.test.tsx` is in triage#5's r3 comment), #7 (record accepted R3.1 in TECHNICAL 7; the cheap fix there is welcome), #8 (polish P3.1 to P3.5, and of P3.7 what is cheap: import progress and a disabled Create board while importing, a readable not_granted with the Attitudes path, absolute links back, plain titles, the dimension named on duplicate worklist rows).
Outcomes (user-sim, on the real programs with attitudes, rating and ranking from main):
1. On a board, "Run up to 20 pairs" runs up to 20 comparer pairs in a row with no error (#6).
2. design/TECHNICAL.md 7 records R3.1 (or it is fixed and tested), and the lens note moves there with its decision (#7, P3.1).
3. Each other item of #8 taken is checked by a test or on the page; the PR body lists `Fixes #n` per issue closed and names what of P3.7 stays open.
Touches: `logic/`, `ui-src/`, `ui/` (rebuilt), `tests/`, `design/`, `factory/tasks/`. Interfaces: none created or changed; consumes C1, C2, C3 as on their main.
Constraints: no edits outside triage. The 30-item fuel limit stays the known limit until attitudes#35 (attitudes S282 in flight).

## Done

## Deputy decisions

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
