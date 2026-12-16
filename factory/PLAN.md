# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S566: triage upkeep: pin ranking with S544 and S559 (#142, #145)
Upkeep lane. Sketched 2026-12-16 by Deputy Rock, without a spec-check (upkeep: each item is its issue's own check). Builder Codex, reviewer Claude.
1. Core first (#142): move `PIN_RANKING` (and every other place that pins ranking) from 3f13e422 to ranking 2bada6a0, which carries ranking S544 (#131 fixed) and S559 (no order-changed flood on a built-up stack; interfaces unchanged). Re-run the two-tab import story the S547 user-sim rejected: two pages continue one import, and neither keeps `state key "ranking-index" changed` until reload. Then update `design/TECHNICAL.md` 7, "Two pages that continue the same import at once", to what holds now (A1.1 gone if the story passes; A1.2, an orphan attitudes subject after a retried step, stays recorded).
2. Then #145: P2.1 (the red test for the `!!boardId()` guard), P2.2 (a neutral label such as "Refresh board", or a short loading state). #142 P1.6 only if cheap.
- Touches: triage `.github/workflows/` (the pin), `ui-src/src/App.tsx` and its tests, `tests/`, `design/TECHNICAL.md` section 7. Interfaces: none changed (C-ranking as at 2bada6a0).
- Protects: core (#142 pin and story), else polish.
- PR body: `Fixes #<n>` for each issue fixed, `Refs #<n>` for one fixed in part (comment the parts still open on the issue).

## Done

## Deputy decisions
- 2026-12-15 (Deputy Rock) S538 merged on r3 approve (r1 2/8, r2 1/4, r3 0/2; no adversary: no boundaries; user-sim REJECTED once on R3.1, accepted). Accepted R3.1 (two pages continuing one import: one errors until reload) and R3.2 (copy order outside the read queue; ranking#131). Polish #134-#138; host observation watane#810.
- 2026-12-15 (Deputy Rock, S538 sketch; ledger open question on T): the page's resume of pending raters and pairs after a reload goes: an awaited turn is cancelled when its call drops and its claim released, with no rejoin. FUNCTIONAL promises nothing about agent work across a reload (spec-check: only TECHNICAL 156-160, 168-169 hold it); the person starts the batch again. Undo: a later slice keeps turns running in a durable workflow (C-wf).

- S418 (Scissors, 2026-12-07): merged with user-sim REJECTED on "leftovers trimmed", which the review lead triaged to polish (test hygiene, no person or caller reaches it); #101 reopened to carry it with P1.2 and P1.3.
- 2026-12-05 Deputy Scissors: S389 merged with user-sim REJECTED (1) on comment wording only (P2.1), ruled polish: every behaviour held under mutation. Polish issues #96 (P2.1), #97 (P2.2, core), #98.
- S382 (Scissors, 2026-12-05): sketched with no spec-check: it touches only three test files and no spec document. #3 closed: its design half is done; own voice waits on the human (rating, ranking).
- S321 F1.3 (Paper, 2026-12-03): option B. F-AGT-2 stands; the page follows the board's stored population, and #53 is by design.

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
