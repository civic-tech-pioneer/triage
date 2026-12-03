# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

### S306: triage upkeep, S298 polish (#33 to #35)

Sketched 2026-12-03 04:40 UTC by Deputy Scissors. Upkeep lane, exempt from the size rule (polish only; no story is ready on the ledger). Builder codex (rule 3: S305 is Claude, S304 Codex), reviewer claude. spec-check: not rerun (no spec rule changes). Not #3: it waits on the rating allow-kind question with the human.
Issues: #35 (after an automatic retry, the form's rater and comparer profiles and roles reset to the request that was opened), #34 (a test pins `setFile(null)` on retry, S298.test.tsx:11), #33 (scope the worklist Equal lookup in f1_3, App.test.tsx:65, and add a case with a known and an unknown worklist row).
Outcomes (user-sim, on the real programs):
1. After an automatic retry, the form shows the profiles and roles of the request that was opened, not what was typed after it (#35).
2. Removing `setFile(null)` from the retry path makes a test fail (#34).
3. The f1_3 test finds Equal only in its own worklist row, and a known plus unknown row case passes (#33). The PR body lists `Fixes #n` per issue closed.
Touches: `ui-src/`, `ui/` (built assets), `factory/tasks/`. Interfaces: none.
Constraints: no edits outside triage.

## Sketched

## Done

## Deputy decisions

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
