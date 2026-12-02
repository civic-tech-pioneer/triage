# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S294: triage upkeep after S285 and S289 (board polish)

Sketched 2026-12-02 21:30 UTC by Deputy Rock. Upkeep lane. Builder claude, reviewer codex. Exempt from the size rule (upkeep). spec-check: not rerun (polish on the page and its worklist order, no spec text changes; last 22274e4).
Issues: #18 (a fresh space needs up to three Create board attempts), #11 (worklist: splits and close pairs come after cover rows), #22 (after one comparison the order lists only the compared items), #19 (Run raters for all items shows no progress), #21 (Run up to 20 pairs says nothing when no pairs are left), #20 (no Complete all for raters), #17 (the open P3.7 items: a loaded board vs the form's space, raw subject ids). Not #3 (C2 interim: waits on the D-AUTH signature design).
Outcomes (user-sim, on the real programs with attitudes, rating, ranking and deliberation from main):
1. On a fresh space, one Create board click makes the board (#18).
2. The merged worklist puts splits and close pairs before cover rows, as triage FUNCTIONAL's worklist order says (#11).
3. After one comparison the order still lists every item of the board (#22).
4. Running raters for all items, and up to 20 pairs, shows progress and says plainly when nothing is left to do; raters can be completed for all items at once (#19, #20, #21).
5. A loaded board sets the form's space, and titles show without raw subject ids (#17). The PR body lists `Fixes #n` per issue closed, and names any item left open.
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
