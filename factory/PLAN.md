# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S621: the person adds an item on the board and sees every item in one overview (Initiative part: dogfood-triage / T7a and T7b)
Main line (dogfood-triage DT7, rank 7; the first triage session is Wed 2026-12-23). Sketched 2026-12-22 ~01:15 UTC by Deputy Paper. Builder Codex, reviewer Claude. T7a and T7b are one story (DT7) and one capability, so one slice. No separate spec-check: the slice writes its requirements from the ledger lines agreed 2026-12-19 (triage round 1), as S606, S616, S618 and S620 did (rung 1). The ledger names T7a's requirement "New F-ITM-4", but F-ITM-4 is taken (the export): it becomes F-ITM-7. No security boundary touched (TECHNICAL 9 unchanged; an item made on the board is the person's own page action, never written to the source): no adversary, unless the foreman's diff reaches section 9.
Initiative part: dogfood-triage / T7a and T7b ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), lines DT7 T7a, T7b). Ledger verbatim: "T7a: the person adds an item on the board in one step (a title, optionally a body and link); it is marked as made on the board, exists only on the board, is never written to the source, survives a reload of the source, and is listed by the board read (C-board-read). New F-ITM-4; F-ITM-2 says \"items from the source\"" and "T7b: one overview of every active item with place, sureness, quadrant, effort and score under the board's lens; a status column reserved for DT8. New F-OUT-2". Story DT7 (narrowed): "Merlijn adds an item in one step on the board; one overview shows every item with its place, sureness, value, effort and score (a status column once DT8 brings one). \"Start work\" moves to DT8". Builds on T1, T5, T6 (all merged: S606, S610, S620).
Contract C-board-read (triage provides, the deputy consumes), verbatim from the ledger: "A toolset agent reads a board's current order under its default lens: each item's title, link, place and whether its place is sure." Contract test: "triage: a new contract test of the read call" (extended here: an item made on the board is listed).

Outcomes:
1. On the board the person adds an item in one step: a title, optionally a body and a link. It joins the order like any item (raters and comparers place it) and is marked as made on the board (F-ITM-7, new).
2. An item made on the board is never written to the source, survives a reload of the source (not marked gone), and the source file is byte-for-byte unchanged (F-ITM-2 reworded to "items from the source", F-ITM-3, F-ITM-7).
3. The board read lists an item made on the board with its title, link, place and sureness (F-OUT-3, C-board-read).
4. One overview shows every active item with its place, sureness, quadrant, effort and score under the board's lens; a board without effort shows its own columns; no status column yet (F-OUT-2, new).
5. A kept served regression runs outcomes 1 to 4 with the mock harness; a board made before this slice opens unchanged.

Touches: triage `logic/` (board-made items in board state, reload, board read), `ui-src/`/`ui/` (add-item control, overview), `tests/`, `design/FUNCTIONAL.md` (F-ITM-2, F-ITM-7, F-OUT-2), `design/TECHNICAL.md` (sections 4 and 5).
Interfaces: C-board-read gains no field (an item made on the board is an ordinary entry); triage's page api may grow.
Design: no new page. The add-item control follows the S616 proposals card and the kit's inputs and buttons; the overview is one table in the kit's style with the S620 pills (quadrant, effort, value ÷ effort) as columns, scrolling sideways at 375 px rather than wrapping. References: factory/screens/S345, the S618 order rows, the S620 effort pills, the attitudes ui-kit (copied, kit-sync). deputy compares at 375 and 1280 px, light and dark, against main.
Constraints: fakes only (no real Claude, Jev or key); no rating, ranking or attitudes file edited; nothing written to the source; no "start work" or status (DT8).

## Done

## Deputy decisions
- 2026-12-22 (Deputy Paper, rung 1) S621 = T7a and T7b in one slice (one story, one capability); no own spec-check (requirements from the agreed ledger lines); T7a's requirement is F-ITM-7, since F-ITM-4 is the export. Design given as references (proposals card, S620 pills, the kit), not a new mockup. Undo: split, or a design slice first.
- 2026-12-22 (Deputy Paper) S620 merged on r1 approve (0/5; adversary not run: diff leaves TECHNICAL 9 untouched, checked; user-sim ACCEPTED). Accepted R1.1 (the page tells an effort board by a dimension named `effort`; a kept board with a VALUE dimension the person named "effort" mislabels its pills, numbers right; record under F-RAT-2 known limits). P1.5: "holds up" stays a VALUE dimension (TECHNICAL 2), so on tested items it enters value ÷ effort; the ledger story says "value (importance and urgency)": spec as written holds, told the human. deputy compares done from the review's served 375/1280 light/dark comparison (described, the routine could not attach images); P1.4 (kept boards keep the plain row) is just as good for now, in #192. Polish #192. Undo: cheap.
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
