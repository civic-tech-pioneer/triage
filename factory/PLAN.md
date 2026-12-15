# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S538: triage on watane 0.2.0, agent turns as one awaited call (async-first T)
spec-check fbf95b4b (Sonnet subagent): no FUNCTIONAL promise narrows; TECHNICAL 151-169, 198-213 and the WIT still describe the split calls, the retry pause and host 0.1.0, and this slice rewrites them.
Story AF5 (ledger verbatim): "Alice updates to the watane release that drops `watane:host@0.1.0`, and every mod of the collection still works". Demo: "`demo/up.py --check` green on the new release". T is the last mod part before watane's release R.

Initiative part: async-first / T (copied 2026-12-15 by Deputy Rock): ready once M3b2 (rating S537, PR #115) passes its contract tests on its branch. Ledger: https://github.com/civic-tech-pioneer/watane-mods/blob/c2eab85/initiatives/async-first.md. Builds on: M3a, M3b, M3d, M4, M3a2, M3d2 (done), M3b2 (S537 in flight).
Part, verbatim: "T (new 2026-12-12): triage on 0.2.0: its calls to attitudes, rating, ranking and deliberation through C1-async, C2-async, Cr-async and C4-async; its own callable functions async; behaviour unchanged; its agent rater and comparer turns each one awaited `role-turn` call to rating and ranking (C2-async, Cr-async), the comparer naming the pair it took from `next-pairs`, in place of the split `run-role`/`complete-role` calls (changed 2026-12-13); how its own page exports drive those turns is triage's to design".
Demand D-AF5c (ledger verbatim, triage's own): "when an agent's role turn cannot start because the role's claim on that item is already held by a turn in flight, or because the participant's live-session cap is reached, the caller can tell those two apart from every other refusal, unavailability or failure, so triage can pace its batches and say which board is blocked".
Contracts (ledger verbatim; the ledger at the link above is their one home, read the rows there in full): C-host2 (watane); C1-async and its change of 2026-12-14 (attitudes); C2-async and its change of 2026-12-15 (rating); Cr-async and its change of 2026-12-14 (ranking); C4-async (deliberation). Contract tests: each provider's own suite, moved to async; triage's tests use the providers' scripted paths.

Outcomes:
1. Triage builds and installs as a `watane:host@0.2.0` mod: it imports attitudes, rating, ranking and deliberation at their 0.2.0 interfaces, its own callable functions and its `changes` subscriptions are async, and watane-dev's check admits it (F-TOP-1, F-TOP-2, F-TOP-4).
2. Alice starts the rater and the comparer on a board; each rater and each comparison is one awaited `role-turn` call (the comparer naming the pair triage took from `next-pairs`); no completion retry pause, no polling; after three minutes every item has a quadrant and a draft order, as in the FUNCTIONAL journey (F-AGT-1, F-RNK-1, F-AGT-3).
3. When a turn fails as `claim-held` the batch skips that item and goes on; when it fails as `session-limit` the batch stops and the page says which board is blocked and that Alice can start it again later; every other failure is shown as before (new id F-AGT-4, written in the first task).
4. Everything else a person sees and does on the triage page behaves as on main.

Touches: wit/, logic/, ui-src/ (and ui/), tests/, design/FUNCTIONAL.md (new F-AGT-4 only), design/TECHNICAL.md (role turns, pending state, host version, known limit 209-213), .github/workflows (provider pins).
Constraints: first task, the spec: FUNCTIONAL gains F-AGT-4 in outcome 3's words; TECHNICAL drops the split calls, the retry pause and the pending-per-board browser storage, says the host is 0.2.0, and records the drop below. No shim to 0.1.0 providers (ledger decision). Beside S537 (rating PR #115, branch slice/S537): build against rating's `role-turn` failure as it stands there; edit no rating file; once it merges, adapt to what its review changed. Deputy compares: none (no design for the triage page change).

## Done

## Deputy decisions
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
