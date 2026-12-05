# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S382 triage upkeep: the probe tests' closing polish (#88) (upkeep lane)
Builder Codex, reviewer Claude. Upkeep, exempt from the size rule.
1. #88 P2.1: the triage hang-stage regression covers triage navigation, triage reload (AC2) and the Attitudes grant steps (AC3); it fails when the stages are removed (shown red under that mutant), and still runs in about 33 s. (*guard*)
2. #88 P1.2: each step of the approval probe is reported under the stage it belongs to (Space fill, file choice, Create board, Load space). (*polish*)
3. #88 P1.3: a large-board size that is not a number ends in a one-line usage error, not a traceback. (*polish*)
4. #88 P2.2: the hang-stage docstring states the real run time. Fixes #88. (*polish*)
- Touches: tests/regress_S364_triage_hang_stage.py, tests/regress_S355_approval_probe.py, tests/regress_S345_large_board.py; nothing under logic/, ui/ or design/. Interfaces: none change.
- Leaves out: #42 and #16 (ui-parity, need spec rules first).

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
