# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S298: triage upkeep after S294 (board polish follow-ups)

Sketched 2026-12-03 00:40 UTC by Deputy Scissors. Upkeep lane. Builder codex, reviewer claude. Exempt from the size rule (upkeep). spec-check: not rerun (polish on the page, a test and a fallback label, no spec text changes; last 22274e4).
Issues: #28 (a retry after a grant refusal rereads the form and file and can create a different board), #29 (a worklist row whose item lookup fails shows its raw subject id), #30 (no regression that a refused ranking add still calls rating and leaves registration pending). Not #3 (C2 interim: waits on the D-AUTH signature design).
Outcomes (user-sim, on the real programs with attitudes, rating, ranking and deliberation from main):
1. After a refused grant, changing the form or file before returning does not change the board the automatic retry creates: it opens the board first asked for (#28; guard: core).
2. A worklist row whose item cannot be looked up shows a neutral label, never a raw subject id (#29; polish).
3. A regression test proves that when ranking refuses an add, rating is still called and the item's registration stays pending (#30; guard).
The PR body lists `Fixes #n` per issue closed, and names any item left open.
Touches: `logic/`, `ui-src/`, `ui/` (rebuilt), `tests/`, `factory/tasks/`. Interfaces: none created or changed; consumes C1 to C4 as on their main.
Constraints: no edits outside triage. D-SBR and the S289 F2.1 known limit stand. `deputy compares`: none (no design for the triage page beyond the UI kit).

## Done

## Deputy decisions

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
