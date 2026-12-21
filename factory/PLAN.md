# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S616: an agent proposes new work onto the board, and only what the person accepts joins the order
Main line. Sketched 2026-12-21 by Deputy Paper, no separate spec-check: the requirement is new (no F-ITM line covers proposing); the slice writes F-ITM-6 from the ledger line the human agreed on 2026-12-18, as S606 did for T1 (rung 1). Builder Codex, reviewer Claude. The adversary runs (an agent writes new subjects and drafts in the person's name).
Initiative part: dogfood-triage / T2 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), line DT2). Ledger verbatim: "T2: an agent proposes new work items onto the board; each is a new subject with a draft in Merlijn's name that he accepts or drops (on Attitudes, linked from the board); only accepted ones join the order; nothing is written to the source. Route (a role turn through attitudes, or one AGT-F-58 text turn with triage as the client) is triage's design". Builds on: T1 (S606), attitudes drafts (C-propose, built), AGT-F-58 (built).

Outcomes:
1. From the board, the person asks an agent to propose new work items; each proposal becomes a new board subject with a draft in the person's name, never an item in the order until accepted (F-ITM-6, written by this slice).
2. The board lists the proposals apart from the order, each linking to Attitudes where the person accepts or drops it; an accepted one joins the order and is rated and compared like any item; a dropped one leaves no trace in the order.
3. Nothing is written to the source; a reload of the source neither removes nor duplicates an accepted proposal (F-ITM-2, F-ITM-3).
4. A proposal's title and body are bounded and escaped like an imported entry (F-ITM-5); an agent cannot make an item enter the order, change another item, or confirm its own draft.
5. A kept served regression in `proof` runs outcomes 1 to 4 with the mock harness (no real Claude).

Touches: triage `logic/` (proposer turn, proposal subjects, order filter), `ui-src/`/`ui/` (a proposals list on the board), `tests/`, `design/FUNCTIONAL.md` (F-ITM-6), `design/TECHNICAL.md`. Interfaces: none new; uses attitudes C-propose and agentic-harness AGT-F-58 as built; the route between them is triage's design, recorded in TECHNICAL.
Design: the proposals list follows the S606 board page (factory/screens/S345); the deputy compares the board at 375 and 1280 px against main.
Constraints: no real Claude or key in any cloud test; an attitudes or agentic-harness bug goes to that project as an issue; nothing written to the source.



## Done

## Deputy decisions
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
