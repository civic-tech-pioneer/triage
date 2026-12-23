# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S625: the built-up import is measured on the published watane 0.2.0 (Initiative part: collective-stack / P39)
Main line (story ST14, rank 8). Sketched 2026-12-23 by Deputy Scissors. Builder Codex, reviewer Claude. No spec-check (it changes one measured paragraph of TECHNICAL 6). The adversary does not run unless the diff touches a file design/TECHNICAL.md 9 names.
[Ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/collective-stack.md), part P39, verbatim: "the same three CI runs on the published watane 0.2.0, which has the faster large `state.get` (S612); over 1.5x, `ranking.add` goes to ranking as a new demand (triage#205)".
Story and demo: Alice imports a 30-item backlog into triage on an app she has used for weeks (16 or more spaces with boards and imports), and it finishes about as fast as on a fresh app.
Before (S624, watane 0.2.0-rc.3, three CI runs): 3.73 to 6.94 s, 2.85 to 8.25 s, 1.84 to 5.16 s, fresh to 16 spaces.

Outcomes:
1. triage's gate, drift check and proofs run on the published watane `v0.2.0`, Linux digest `4c96781a9c88bc3dfa56696dcef1fea3f3130f13dde118fee3573a761cbb9d68` (check it against the release's SHA256SUMS); the provider pins stay as they are and the WIT copies match them.
2. The S597 slow proof runs three times on CI on that set (rerun only the `proof (board)` job), and the PR gives, per run, both times (fresh, after 16 spaces), their ratio and the seconds spent in `open-board`.
3. The kept proof guards the result: if the built-up import takes at most 1.5 times the fresh one in all three runs, it asserts at most 2 times the fresh time in place of the 16.5 s ceiling. If not, the ceiling becomes twice the slowest measured built-up time, and the PR gives `ranking.add` and `rating.add`, fresh and after 16 spaces, from the same local probe as S624, with no fix.
4. TECHNICAL 6 states the new numbers, the watane version and what still grows, in place of S624's; it is shorter than now and labels probe numbers as local.
5. S624's review polish is done: the guard's message prints the ceiling with its decimal (P1.1), TECHNICAL 6 as in outcome 4 (P1.2), the proof's docstring names the files that really hold the pins (P1.3).

- Touches: `.github/workflows/`, `tests/regress_S597_import_slope.py`, `design/TECHNICAL.md` 6, and `wit/deps/` or test fixtures only if the version move needs it. No product code; if it needs any, stop and report BLOCKED with the evidence.
- Constraints: fakes only (no real Claude, Jev or key). Closes triage#205 only if the 1.5 times bar holds in all three runs; else the PR says what is left.
- Known flake, not this slice's work: `regress_S618_notice_in_view_375.py` (triage#206); rerun that job once if it is the only failure.

## Done

## Deputy decisions
- 2026-12-22 (Deputy Scissors) S623 merged on r3 approve (r1 3/9, r2 1/8, r3 0/4; adversary HELD r1 and r2; user-sim REJECTED r1 (2) and r2 (1), ACCEPTED r3). Added on review: `add-dimension` is page-only. `open-board` refuses every caller but the page, also for a new board: no spec promises another caller. Accepted until #202: R3.1 (the return's import batches can overlap one started by hand; nothing is doubled), R3.2 (a stale "busy" line after an automatic add). F-AGT-3's "a close pair" is never offered (TECHNICAL 7): asked the human whether to keep the promise. Undo: #202, or one check each.
- 2026-12-22 (Deputy Scissors, rung 1) S624's bar for "about as fast": at most 1.5 times the fresh import, guarded at 2 times. Undo: the human sets another tolerance in the ledger's ST14.
- 2026-12-22 (Deputy Scissors) S621 merged on r3 approve (r1 0/8, r2 0/6, r3 0/4; adversary HELD; user-sim REJECTED 1 in r3 = P3.1, graded polish: nothing is lost and the item joins on the next open). Accepted R1.3 (TECHNICAL 9.1), R2.2 and the rest of R2.3 (TECHNICAL 4), and R3.1 until #196 lands (a `continue-import` that finishes the import and registers a pending item can drop what the import's top test saved; three rare events, the next test-top redoes it). The proof job hit its 60 minute limit, so it is now four parallel groups with the same 17 proofs. Undo: #196.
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
