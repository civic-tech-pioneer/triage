# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S339 triage upkeep: S333 polish, a plain sentence for an unavailable deliberation, one alert at a time, a capped re-import (upkeep lane)
Sketched 2026-12-04 07:30 UTC by Deputy Scissors. Upkeep slice (exempt from the size rule). Builder Codex (rule 3: S336 and S338 are Claude), reviewer Claude. Issues: #67, #60.
1. #67 P1.1 to P1.4 as listed in the issue (test fixture trimmed, the unmount test pins the guard that matters, the removed `.panel` rule pinned, a comment on the counted skipped title).
2. #67 pre-existing: `deliberation_unavailable` reaches the person as a plain sentence, never the raw error; after a failed Test top, a later grant notice replaces the old action error instead of showing under it; `continue-import` stops after a bounded number of calls when a provider answers something other than true, and says so. Fixes #67.
3. #60: find where ranking's cross-mod read of `local/triage#triage.item` should be approved. If triage must declare or offer something for the Attitudes page to show it, do that and test it on the real programs (Fixes #60). If the gap is the Attitudes page's own, change nothing there: write in the PR body what attitudes needs, and say `Refs #60`; the deputy moves it.
- Touches: ui-src/ (page, tests), ui/ (rebuilt), logic/src/source.rs (comment, import cap), tests/. Interfaces: none change.

## Done

## Deputy decisions
- S321 F1.3 (Paper, 2026-12-03): option B. F-AGT-2 stands; the page follows the board's stored population, and #53 is by design.

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
