# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S477 triage upkeep: host 0.2.0 WIT in the vendored copies, and S393/#111 leftovers
Sketched 2026-12-12 by Deputy Paper. Upkeep lane (size rule exempt; #118 guards main: every PR's drift and proof jobs are red). Builder Codex, reviewer Claude.
1. The provider-interface drift checks and the s345 proof pass on the PR and on main's nightly: every vendored provider and mock WIT copy (`wit/deps/watane-host` and the provider copies) declares the `watane:host` version that attitudes and agentic-harness now ship (0.2.0), refreshed from them rather than hand-edited (#118, guard).
2. The cross-board session-limit risk accepted at #111 is one line in `design/TECHNICAL.md` section 7 (#119).
3. The S393 polish: refused-contract fixtures start from `tests/open.json` with one refusing fake; `send_prior` takes `FnOnce`; `top-rate-refused.json` reads the board after the `changes.changed` delivery and expects `holds-up: null`; R1.1 recorded (#101, polish).
- Touches: `wit/deps/`, the provider copies the drift job compares, the s345 proof's mock, `tests/*refused*.json`, `logic/src/ranking_adapter.rs`, `design/TECHNICAL.md`. Interfaces: none changed; only copies refreshed to what providers already publish.
- Constraints: no change to triage's own WIT or behaviour. PR body `Fixes #118`, `Fixes #119`, `Fixes #101`. Triage merges by hand.

## Done

## Deputy decisions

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
