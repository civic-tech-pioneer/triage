# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S333 triage upkeep: a steady event stream still refreshes; old boards keep their item keys
Sketched 2026-12-04 05:15 UTC by Deputy Rock. Builder Codex (rule 3: S331 Claude, S332 Codex; the lane's own call: Codex), reviewer Claude. Issues: #64 (upkeep). Upkeep lane: small by design.
1. P2.1: under a steady stream of events (40 events 20 ms apart) the board still refreshes at least once during the stream (red test steady_stream_still_refreshes). Core.
2. P2.4: a pre-S323 board read from '# Tasks\n## Tasks' keeps each entry's key and its attitudes: the skipped title counts toward seen (F-ITM-2, TECHNICAL 4). Core.
3. P2.2, P2.3, P2.5 to P2.7: no api.get after unmount; a failing refresh never masks the test-top error; the grant line reads in full; tests and CSS as the review says. Polish. Fixes #64.
- Touches: ui-src/ (App.tsx, tests), ui/ (rebuilt), logic/src/source.rs and its tests. Interfaces: none change.
- Leaves out: #60 (needs the attitudes page, where S329 is in flight), #42 and #16 (need FUNCTIONAL rules first), #3 (waits on a signature parameter).


## Done

## Deputy decisions
- S321 F1.3 (Paper, 2026-12-03): option B. F-AGT-2 stands; the page follows the board's stored population, and #53 is by design.

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
