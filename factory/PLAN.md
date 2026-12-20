# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S607 (spike): where does a built-up import still grow with spaces?
Spike, main line. Sketched 2026-12-20 by Deputy Scissors. Builder Claude; no review round (a spike): the deputy reads the write-up and closes the PR.
Initiative part: collective-stack / P34 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/collective-stack.md), line P34). Ledger verbatim: "P34: find where a 30-item import on a built-up app still grows with the number of spaces (CI after S597: 3.9 s fresh, 22.8 s after 16 spaces, 17.9 s of it in `open-board`), per provider call, on the S597 slow proof; report the call and project that grows, as a demand for the next part. A probe: no fix, no contract change". Story ST14: "Alice imports a 30-item backlog into triage on an app she has used for weeks (16 or more spaces with boards and imports), and it finishes about as fast as on a fresh app: work in her other spaces does not slow it". Builds on P29 (S597, done).

Question: which calls under triage's `open-board` (attitudes declare and subject writes, rating and ranking open and writes, `changed` handling in rating, ranking and deliberation, triage's own state) take longer after 16 populated spaces than fresh, and by how much each?
Options it may find: a provider call that still walks every space (a demand on that provider), attitudes' write cost per space (P30's promise not held), host or store cost that grows with data (a watane demand), or triage's own state.
Answer that settles it: on the S597 slow proof (`tests/regress_S597_import_slope.py`, the `proof` job), a table of time per call fresh vs built-up (at least 4 and 16 spaces), naming the calls whose time grows with the number of spaces and the project that owns each, with the evidence (timings, traces, file:line) and a recommendation for the next part.

Outcome: a write-up in the PR body; throwaway instrumentation on `slice/S607` only, never merged. Touches: nothing on main.
Constraints: change no provider repository; edit nothing outside the spike branch; the CI `proof` job may be run on the branch for the numbers.

## Done

## Deputy decisions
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
