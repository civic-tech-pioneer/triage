# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S620: the board weighs effort against value (Initiative part: dogfood-triage / T6)
Main line (dogfood-triage DT6, rank 6; the first triage session is Wed 2026-12-23, and its board is made after T6 merges). Sketched 2026-12-21 ~21:30 UTC by Deputy Paper. Builder Codex, reviewer Claude. No separate spec-check: the slice extends F-RAT-1 and F-RAT-2 from the ledger line agreed 2026-12-19 (triage and rating, round 1), as S606, S616 and S618 wrote theirs (rung 1). No security boundary touched: no adversary.
Initiative part: dogfood-triage / T6 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), line DT6 T6). Ledger verbatim: "T6: a new board keeps rating's Eisenhower preset (importance and urgency, VALUE) and adds effort (COST, weight 1) as a default dimension, so its score is value ÷ effort and the quadrant still shows; an effort judge by default; the score-to-prior bridge carries that score on a scale that keeps value = effort mid-way (triage's arithmetic, TECHNICAL 2); run-until-placed counts all three dimensions; existing boards keep their dimensions, no migration. F-RAT-1 and F-RAT-2 extended (effort and score shown beside the quadrant). VISION unchanged: Success 1 (\"a place on importance and urgency\") still holds". Builds on T1 to T5 (all merged: S606, S616, S618, S613, S610) and rating as built. Story DT6: "the board rates importance, urgency and effort (agents' baseline, his rating overrides) and its order follows value (importance and urgency) against effort".
Contract C-val-eff (rating provides, triage consumes), verbatim from the ledger: "As built, restated for DT6: a caller that opens a scale with its own dimensions and no preset gets exactly those dimensions; with one VALUE and one COST dimension an entry's score is its value mean divided by its cost mean under the lens; a score is missing when either side is unrated, and the result names the missing side; a judge role on the COST dimension rates it as an assessment; under the people-first lens (C-pf-rate) a person's current rating on either cell replaces the agents' there; the quadrant reads importance and urgency only." Contract tests: "rating's math unit tests (value ÷ cost, missing side), the C-pf-rate suite; triage adds a consumer contract test that opens an Eisenhower scale with effort added and reads score and quadrant (its first task checks that rating keeps the quadrant with a COST dimension added; if not, that is a demand on rating)".

Outcomes:
1. A new board rates its items on importance, urgency and effort; an effort judge runs by default beside the importance and urgency judges, and "Run until placed" waits for all three (F-RAT-1 extended).
2. Each item shows its quadrant (from importance and urgency only), its effort and its score (value ÷ effort) side by side; an item with value but no effort shows which side is missing (F-RAT-2 extended).
3. The order follows the new score: the score-to-prior bridge maps value ÷ effort so that value = effort sits mid-way, and an item of high value and low effort moves above one of equal value and high effort (F-RNK-1).
4. The person's own effort rating replaces the agents' on that cell under people first, and the score and order follow it (C-pf-rate, as built in S618).
5. A board made before this slice keeps its dimensions and its scores, with no migration; a kept served regression runs outcomes 1 to 4 with the mock harness.

Touches: triage `logic/` (board creation's scale, effort judge, bridge arithmetic, run-until-placed), `ui-src/`/`ui/` (effort and score beside the quadrant), `tests/`, `design/FUNCTIONAL.md` (F-RAT-1, F-RAT-2), `design/TECHNICAL.md` (section 2 arithmetic).
Interfaces: none new; consumes C-val-eff as built (rating `mods:rating@0.3.0` as pinned by S618).
Design: no new layout. The board as built (factory/screens/S345, the S618 order rows) and the attitudes ui-kit (copied, kit-sync); effort and score sit beside the quadrant in the row's existing badge style, the same at 375 and 1280 px. deputy compares at 375 and 1280 px, light and dark, against main.
Constraints: fakes only (no real Claude, Jev or key); no rating, ranking or attitudes file edited (a gap there, such as the quadrant lost with a COST dimension, is BLOCKED with the exact call missing); nothing written to the source; existing boards untouched.

## Done

## Deputy decisions
- 2026-12-21 (Deputy Paper, rung 1) S620 sketched without its own spec-check; it extends F-RAT-1 and F-RAT-2 from the agreed ledger line T6, as S618 did. Design given as references (board as built, the kit), not a new mockup. Undo: a design slice first.
- 2026-12-21 (Deputy Rock, rung 1) S618: r1 R1.1/R1.2 and r2 R2.1 ruled FIX (rate, pin, move-item, prefer, set-lens, bridge, test-top page-only; triage drag type), not accepted; r2 R2.2 accepted (TECHNICAL 9.2 Not protected: another origin's page could set the drag type); r3 stalled on F3.1 (reversed neighbours), narrowed; R3.1 accepted (a drag states only its two neighbour relations; F-AGT-2, TECHNICAL 6); R3.2 -> #187. Undo: each is a 9.2 line or one check.
- 2026-12-21 (the human, on ranking D002) the board shows no ranking review questions: "I don't need an agent to ask questions. We established the rules for relative prioritization. This seems unnecessary". S618 outcome 4 narrowed to the default lens; the worklist is as on main (close pairs read with taker "triage", #189).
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
