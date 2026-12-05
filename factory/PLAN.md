# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S389 triage upkeep: F-TOP-4 pinned (upkeep lane, #93)
Sketched 2026-12-05 08:30 UTC by Deputy Paper. Builder Codex, reviewer Claude. Upkeep: exempt from the size rule; no spec-check (upkeep). Protects: core.
1. #93: each part of F-TOP-4 triage builds is named by a test (`..._f_top_4` with `// F-TOP-4` or `// F-TOP-4 (part): checks ...; not ...` above it) that fails when the behaviour breaks: a carried value (score-to-prior, answer-to-rating) is labelled with where it came from and opens that capability's page; it is a draft until the person confirms it in Attitudes and counts once confirmed. Each part with no behaviour behind it is listed in the PR body, not built. F-TOP-4. Fixes #93.
- Touches: tests and ui-src tests; product code only where a pin shows a bug (then say so in the PR body). Interfaces: none change.
- Leaves out: triage's own agent voice (waits on the human), step 4 (GitHub source; needs a ledger part).


## Done

## Deputy decisions
- S382 (Scissors, 2026-12-05): sketched with no spec-check: it touches only three test files and no spec document. #3 closed: its design half is done; own voice waits on the human (rating, ranking).
- S321 F1.3 (Paper, 2026-12-03): option B. F-AGT-2 stands; the page follows the board's stored population, and #53 is by design.

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
