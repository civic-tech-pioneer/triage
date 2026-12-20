# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S597: ST14 demo: an import on a built-up app is as fast as on a fresh one
Main line. Sketched 2026-12-19 by Deputy Scissors, without a spec-check: it adds a test, a CI job, provider pins and one TECHNICAL line, and changes no FUNCTIONAL text. Builder Codex, reviewer Claude.
Initiative part: collective-stack / P29 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/collective-stack.md), line P29). Ledger verbatim: "P29: the ST14 demo, and a new kept slow regression: a 30-item import after 16+ built-up spaces stays within a stated tolerance of the fresh import (tolerance set once P30 to P33 land; re-pin providers)". Story ST14: "Alice imports a 30-item backlog into triage on an app she has used for weeks (16 or more spaces with boards and imports), and it finishes about as fast as on a fresh app: work in her other spaces does not slow it". Demo: "triage import page on a served preview built up to 16+ spaces (the S571 slope probe data); import time near the fresh time". Builds on P30 (attitudes ed09c9d2), P31 (rating 9c6df8a8), P32 (ranking), P33 (deliberation 47bb1a71): all done.
Contracts (ledger verbatim, its rows are their one home): C1-SP (attitudes); D25 "an import's writes into one space cost ranking work in proportion to that space, not to every space it holds" against C3 (unchanged); D26 as D25 for rating against C2 (unchanged); D27 as D25 for deliberation against C4 (unchanged). Contract tests: each provider's own C1-SP scoping tests; triage adds no contract.

Outcomes:
1. Triage's provider pins move to attitudes ed09c9d2, rating 9c6df8a8, ranking 214b2506, deliberation 6f549162 (or later mains), `wit/deps/` refreshed, and everything Alice does on the triage page behaves as on main (F-ITM-1, F-RAT-2, F-RNK-2).
2. On a served preview built up to 16 or more spaces with boards and imports (the S571 slope probe's shape), Alice imports a 30-item backlog on the triage page and it completes; the time is measured next to a fresh import on the same machine (ST14 demo, F-ITM-1).
3. A new kept slow regression runs that comparison and fails when the built-up import takes more than a stated tolerance over the fresh one; the tolerance is set from the measured numbers and written with them in triage design/TECHNICAL.md (ledger P29).
4. The PR body gives the fresh and built-up times before (the probe's ~12 s and ~165 s) and after, so ranking can retire its TECHNICAL 8 slope limit (ledger P32) in a follow-up.

Touches: triage `tests/` (new regress script), `.github/workflows/` (pins, the slow job, as `s355-proof.yml` runs its slow proofs), `scripts/`, `wit/deps/`, `design/TECHNICAL.md` (tolerance line).
Constraints: edit no provider file; a provider bug found here goes to that project as an issue, and the slice reports it (BLOCKED if the outcome cannot hold). The slow job need not run on every PR; it runs on this PR and on main. Size below 1,500 lines: it is the story's last part, a demo and a guard, with nothing else to join it.

## Done

## Deputy decisions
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
