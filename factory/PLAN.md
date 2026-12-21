# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S618: the person corrects the agents' board order: drag, pin, score (Initiative part: dogfood-triage / T3)
Main line (dogfood-triage DT3, rank 4; the first triage session is Wed 2026-12-23). Sketched 2026-12-21 ~11:15 UTC by Deputy Scissors. Builder Codex, reviewer Claude. No separate spec-check: the slice rewrites F-AGT-2 from the ledger line agreed 2026-12-18 (round 1, ranking and triage), as S606 and S616 wrote theirs (rung 1). The adversary runs (TECHNICAL 9: a statement in the person's name).
Initiative part: dogfood-triage / T3 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), line DT3 T3). Ledger verbatim: "T3: a drag on the board states the two relations with its new neighbours in ranking, a pin states a pin, a score states a rating, all for the person; people-first becomes a board's default lens (F-AGT-2 rewritten); the disagreement questions in the board's worklist". Builds on T1 (S606), K1a (ranking S599), R1 (rating S600), A1 (attitudes S602): all merged. Contracts C-pf-rank (ranking), C-pf-rate (rating) and C-pf-lens (attitudes) as in the ledger, verbatim there; triage is their consumer.

Outcomes:
1. On the board the person moves an item to a new place (drag at 1280 px; a keyboard and a move-up/move-down control at 375 px); triage states the two relations with its new neighbours in ranking for the person, and the order under the people-first lens keeps them while comparers work (C-pf-rank; F-AGT-2 as rewritten).
2. The person pins an item: it stands first under people first, an item added later lands below it, and unpinning returns it to the agents' place (C-pf-rank).
3. The person scores an item on a dimension; under people first that cell's score is theirs, not the agents' (C-pf-rate).
4. People first is a new board's default lens, offered through the shared kit's lens switch beside people, agents and both (F-AGT-2, C-pf-lens); the board's worklist shows ranking's and rating's disagreement questions for the person's own relations, pins and scores (F-AGT-3).
5. Until C-pf-self lands (attitudes A2, ranking K1c, rating R1b, triage T3b), each drag, pin and score is a draft in the person's name, confirmed in Attitudes like a proposal (F-TOP-4), and counts once confirmed; the board says so where the person acts. A kept served regression runs outcomes 1 to 4 on the pinned providers with the mock harness.

Touches: triage `logic/` (statements to ranking and rating, default lens), `ui-src/`/`ui/` (order rows: move, pin, score; lens switch), `tests/`, `design/FUNCTIONAL.md` (F-AGT-2), `design/TECHNICAL.md`, provider pins (rating `mods:rating@0.3.0`, re-pinned here per rating's S600 decision; ranking main with S599/S605/S617).
Interfaces: none new; consumes C-pf-rank, C-pf-rate, C-pf-lens as built.
Design: no new layout. The board as built (factory/screens/S345, the S606 board and S616 proposals card), ranking's own page for how a move and a pin look (ranking screenshots/S301-ladder-*.png and the S605 pin mark), and the attitudes ui-kit (copied, kit-sync). Each order row gains a move handle and a pin control in the kit's style; a score uses rating's cell control if the kit has one. deputy compares at 375 and 1280 px, light and dark, against main.
Constraints: fakes only (no real Claude, Jev or key); no ranking, rating or attitudes file edited (a gap there is BLOCKED with the exact call missing); nothing written to the source.

## Done

## Deputy decisions
- 2026-12-21 (Deputy Scissors, rung 1) S616: r1 accepted R1.1 (declare reads item), R1.2 (retracting an accepted proposal leaves the item), R1.4 (get snapshot race), R1.6 (proposer profile tool-less is the harness's); r2 stalled, narrowed F2.1 to a grant check before the turn; accepted R2.1 (blank-rendering titles), R2.3 (duplicate draft race); r3 accepted R3.1 (partial grant spends the turn, #180 records it). Undo: each is a 9.5 line; close it in an upkeep slice.
- 2026-12-21 (Deputy Scissors, rung 1) S618 sketched without its own spec-check; it rewrites F-AGT-2 from the agreed ledger line. Design given as references (board as built, ranking's ladder and pin mark, the kit), as S605 did, not a new mockup. Undo: a design slice first.
- 2026-12-21 (Deputy Paper, rung 1, S616 sketch): T2's requirement F-ITM-6 is written by the slice from the ledger line agreed 2026-12-18 (as S606 for T1); no separate spec-change PR. Undo: amend the requirement in a spec-change.
- 2026-12-21 (Deputy Paper) S613 merged on r4 approve (r1 3/4, r2 2/4 stalled, r3 1/6, r4 0/5) with the adversary BREACHED (5) graded polish by the review: each finding is main's setup behaviour (narrowed by r3) or needs two events (a refusal plus a change of mind or reload); none crosses TECHNICAL 9.4 on an ordinary path. user-sim ACCEPTED. r2 stall resolved in the provider (deliberation S614). Accepted R1.1/R2.1/R3.2 (open-to-govern interval), R4.1, R4.2. Undo: #176.
- 2026-12-20 (Deputy Paper) S610 r1: R1.1 to R1.3 accepted (a holder of the host's MCP token reads every board triage holds; the grant is the providers', per space; recorded TECHNICAL 9.1 Not protected). P1.5 deferred to #171.
- 2026-12-20 (Deputy Rock, rung 1, S606 r1): the "Run until placed" button is accepted as the one trigger outcome 3 needs, beyond the sketch's "no new page element"; it sits beside the existing batch buttons in their style. Accepted R1.2 (export bounds each body, not the whole file; recorded in TECHNICAL 4) and R1.3 (comparer loop runs until no pair, as TECHNICAL 5 says). Undo: fold the run into "Run raters for all items".
- 2026-12-20 (Deputy Scissors, rung 1, S606 sketch): T1's FUNCTIONAL requirements (F-ITM-1 change, F-ITM-4, F-ITM-5, F-AGT-5) are written by the slice from the sketch's wording, which restates the ledger line the human agreed on 2026-12-18; no separate spec-change PR, so T1 starts today (DT7 needs T1 and T5 merged by Sun 20). Undo: amend the requirement text in a spec-change.
- 2026-12-20 (Deputy Paper, rung 1) S597 F0.ci.1: accepted the 16-space page import growth (CI 22.8 s vs 3.9 s fresh) as the stack-level limit of attitudes#199, same kind as ranking S571 R1.1; the proof guards the stack ceiling, triage TECHNICAL records it. Undo: attitudes#199.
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
