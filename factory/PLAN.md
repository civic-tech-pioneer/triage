# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

### S310: the triage board at parity with the design comparison (builder codex)

Sketched 2026-12-03 06:30 UTC by Deputy Rock. Parity lane: the collective-stack stories ST1 to ST4 and ST6 are done; ST5 and later wait on the human. Builder codex (rule 3: S308 claude, S309 codex), reviewer claude. Precedents: rating S291, ranking S301. spec-check was not rerun: the design last changed in S294 (4ca8abb), whose review read it against the code, and this slice adds no rule. It builds F-RNK-1 and attitudes F-SHW-2, F-SHW-3, F-SHW-8.

Story: Alice triages her plan in dark mode on her phone. She compares any two items she picks, not only the first two in the order. She opens a row to see every rating behind its score, per dimension, with author and voice. When an answer moves the order, rows glide to their new rank and a moved item stays marked for a while. From the feature-by-feature comparison with ComputeNet's alignment triage demo (2026-12-02): issues #12 to #15.

Outcomes (a user-sim checks each on the real programs: triage, rating, ranking, attitudes, the agentic-harness mock):
1. The page follows the system theme. The kit copy matches attitudes main (Drift, light and dark), the page's CSS uses only `--kit-*` tokens, both schemes pass the kit's contrast test, and nothing moves under reduced motion (#12).
2. The person picks any two active items and prefers one or marks them equal, and the order takes it in (#13; F-RNK-1).
3. A row opens its ratings per dimension, with author and voice, through the kit's table (#14). Naming the outlier to hear first is left out: it needs a FUNCTIONAL rule.
4. When the order changes, rows glide to their new rank, a moved row shows how far it moved in words or a mark (not by colour alone) for about 1.5 s, and nothing moves under reduced motion (#15).
5. The S306 test gaps are closed (#38).

Touches: triage only: `ui-src/` (and its kit copy), `ui/` (rebuilt), `tests/`, the design/TECHNICAL lines that record these parts as missing, and `factory/tasks/`. Interfaces: creates or changes none. No other triage slice is in flight.
Constraints:
- Leaves out #16 (needs FUNCTIONAL rules) and #3 (waits on the rating allow-kind question with the human).
- On a phone, a row and its opened detail each take their own full-width line (the S301 r5 lesson).
- `deputy compares`: the board, an opened row and the compare picker, light and dark, at 1280 and 375 px, against the alignment triage demo (screenshots on the PR). Mac-only: none.

## Sketched

## Done

## Deputy decisions

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
