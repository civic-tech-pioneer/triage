# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S413 triage: guard: refresh the copied deliberation interface, and fail CI on a drifted copy (watane-mods#37)
Sketched 2026-12-06 ~22:10 UTC by Deputy Paper. Guard: the collection's scheduled demo on `main` has been red three days (2026-12-04 to 12-06): `watane-dev add` of deliberation in triage says "provider dependency differs". Smaller than the size rule: a guard. Builder Claude, reviewer Codex.
1. `wit/deps/` holds each provider's interface as that provider's `main` has it (deliberation first; check the other five), refreshed with `watane-dev add <provider folder>`, and triage's own tests still pass against it.
2. Triage's CI fails, naming the provider, when a copy under `wit/deps/` differs from what `watane-dev add` would write from the provider's released or `main` interface, so the next drift shows on the PR that causes it, not on the daily demo.
- Touches: `wit/deps/`, `wit/world.wit` only if imports change, triage's code only where a refreshed interface needs it, `.github/workflows/` (the drift check). Interfaces: none change; triage follows deliberation's.
- Constraints: `Fixes` watane-mods#37 in the PR body (cross-repo). The collection-wide version of the check is a factory change for the human, not this slice.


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
