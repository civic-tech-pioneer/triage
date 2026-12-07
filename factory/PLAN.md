# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

### S418 triage: upkeep: pin the public wrappers to the real providers, and clear the polish backlog
Sketched 2026-12-07 ~03:50 UTC by Deputy Scissors. Upkeep lane (exempt from the size rule): triage's open `upkeep` issues, core first. No spec-check: it changes no spec document. Builder Codex, reviewer Claude.
1. #97 (core): a test fails when a public wrapper (`lib.rs` around 459-466, `ranking_adapter.rs` `draft_prior` and `open`) stops calling the real rating or ranking provider; the no-op `rate` closure that now survives is gone or caught.
2. #96, #101, #98 (polish): the F-TOP-4 logic-pin comments say what they check and what they do not, with no overclaim; the refused-contract leftovers are trimmed; `send_prior` and `send_holds_up` take `FnOnce`; the board is read after delivery; R1.1 recorded where #101 says.
3. #106 (polish): a test covers the drift refresh (`--write`) and a clean recheck after it.
- Touches: `logic/src/` (`lib.rs`, `ranking_adapter.rs`), triage's tests, the drift-check script or workflow from S413. Interfaces: none change.
- Constraints: the PR body lists `Fixes #<n>` for each issue it fixes; an item found already fixed on `main` is closed with the commit that fixed it. #98's "PR #95 body out of date" is fixed by editing that PR body, no code. #42 and #16 (ui-parity, needs-spec) stay out.

## Sketched

## Done

## Deputy decisions
- 2026-12-05 Deputy Scissors: S389 merged with user-sim REJECTED (1) on comment wording only (P2.1), ruled polish: every behaviour held under mutation. Polish issues #96 (P2.1), #97 (P2.2, core), #98.
- S382 (Scissors, 2026-12-05): sketched with no spec-check: it touches only three test files and no spec document. #3 closed: its design half is done; own voice waits on the human (rating, ranking).
- S321 F1.3 (Paper, 2026-12-03): option B. F-AGT-2 stands; the page follows the board's stored population, and #53 is by design.

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
