# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S613: the top three are weighed in deliberation with Jev as judge
Main line. Sketched 2026-12-20 by Deputy Paper, no separate spec-check: F-TOP-1 to 4 and F-AGT-1 stand as written and are mostly built (S345); this slice wires the judge. Builder Codex, reviewer Claude. The adversary runs (grants: the judge roles are turned on per board space).
Initiative part: dogfood-triage / T4 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), line DT4). Ledger verbatim: "T4: the top three opened in deliberation with Jev as judge, under the people-first lens; the board's setup turns on deliberation's judge roles (`judge-claim`, `judge-edge`) for its space, without which Jev stays silent (deliberation S583); the "holds up" bridge moves the order after a crux answer is confirmed; one run on the real Jev". Builds on: T1 (S606), D1, S1 (built).

Outcomes:
1. A new board's setup offers deliberation's judge roles (`judge-claim`, `judge-edge`) beside rater and comparer; turned on, they hold for the board's space only; turned off, the judge says nothing on that board (F-AGT-1).
2. Each of the top three has a deliberation in which the judge, system-one's Jev mod, states its judgments under the people-first lens; in CI the Jev mod runs on its scripted judge (F-TOP-1).
3. After the person answers a crux and confirms the "holds up" draft in Attitudes, the order moves: an item the deliberation doubts can leave the top, the item that enters gets its own deliberation, and the one that left keeps its deliberation (F-TOP-2, F-TOP-3, F-TOP-4).
4. A kept served regression in the `proof` job runs outcomes 1 to 3 on the scripted judge.
5. One run on the real Jev: a deputy probe on the Mac after merge (Waiting on the human: the app's access to ~/Documents and the key in the vault page); it gates no merge.

Touches: triage `logic/` (board setup roles, deliberation adapter, the holds-up bridge), `ui-src/`/`ui/` (the setup's role choice only), `tests/`, `design/TECHNICAL.md`, CI's provider pins (deliberation, system-one). Interfaces: none new; uses deliberation's judge roles and system-one's `judge` as built.
Design: the setup's role list keeps its look (factory/screens/S345 and the S606 board page); deputy compares the setup at 375 and 1280 px against main.
Constraints: no real Jev, Claude or key in any cloud test; a deliberation or system-one bug goes to that project as an issue; nothing written to the source.

## Done

## Deputy decisions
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
