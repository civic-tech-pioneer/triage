# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S289: the top is tested (ST4, builder Claude)

Initiative part: collective-stack / P8 (https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/collective-stack.md). Story ST4: Alice tests her top three in deliberation; a crux she answers moves an item out of the top. Demo: the triage page and deliberation's live map. Builds on P5 (done, S275, S285), P6 (done, S269; the C8 fake as ST6 allows), P7 (done with P2).
Ledger part, verbatim: | ST4 | triage | P8: each item entering the top opens a deliberation; the answer-to-rating bridge (triage TECHNICAL 2: the answer rated on "holds up" by `agent:triage/bridge`, named judge of that dimension); the order stays advice | owns "a board of work items from a source, rated, ranked, and its top tested by deliberation" | P5, P6, P7 | no | ready 2026-12-02 (ST3 checked, S285 merged; P6 on the C8 fake as ST6 allows); handed to the triage deputy | |
Contracts, verbatim from the ledger:
| C2 | rating | triage | `rating.wit` (rating TECHNICAL 6): `open-scale(space, frame, preset?) -> scale`; `set-dim(scale, dim) -> dim`; `add`, `remove(scale, list<subject>)`; `rate(scale, subject, dim, milli or declined, voice or draft)`; `scores(scale, lens) -> list<row>`; `worklist(scale, lens, taker?)`; event `scores-changed(scale)`; `override(scale, subject, milli?)`, creator only. Judges per dimension (rating F-AGT-2); `rate` takes a basis. The full interface is rating TECHNICAL 6. | owned by rating: scores@1 golden values ported from ComputeNet | agreed |
| C4 | deliberation | triage | `deliberation.wit` (deliberation TECHNICAL 5): `open(space, subject, question?, positions) -> question-id`, idempotent; `answer(space, question, lens, semantics?) -> list<root-credence>` (per mille); `cruxes(space, question, lens) -> list<crux>` with VoI and sway; `raise-claim`, `raise-edge`, `stance` in the caller's own agent voice or as the participant's drafts, with `prov` naming the caller; event `changed(space, question)`. The full interface is deliberation TECHNICAL 5. | owned by deliberation: DF-QuAD golden maps; idempotent open | agreed |
Interim (ledger Decisions 2026-12-02, with D-SBR above): D7's bridge-voice judge waits on D-AUTH; until then the answer-to-rating bridge drafts "holds up" through C2 (source naming the deliberation question), the person confirms it on Attitudes, and a confirmed value counts as theirs.

Outcomes (a user-sim checks each on the real programs: triage, rating, ranking, deliberation, attitudes, the agentic-harness mock and the C8 fake):
1. On a 30-item board, each item that enters the top three gets one deliberation, with the question "is this among the most important work now?" (F-TOP-1); a reload or a second change of the top opens no second one for the same item.
2. When a deliberation's answer changes, triage drafts the item's "holds up" rating (milli `1000 + 8 · p`, TECHNICAL 2) with a source that names the question and opens it in deliberation's page; once Alice confirms it on Attitudes, the item's score and order move (F-TOP-2, F-TOP-4).
3. An item whose deliberation doubts it (a crux Alice answers, or a strong con) drops out of the top; the item that enters gets its own deliberation; the item that left keeps its deliberation and history (F-TOP-2, F-TOP-3). Items never deliberated stay unrated on "holds up" and their score is unchanged.
4. The merged worklist holds deliberation cruxes beside split ratings and close pairs, most valuable first (F-AGT-3), and a new board lets the person choose the deliberation's roles (F-AGT-1).
5. The top settles: after one pass per item no further deliberation opens (TECHNICAL 2, no fixed point).

Touches: triage only: `logic/`, `ui-src/`, `ui/` (rebuilt), `tests/`, `design/TECHNICAL.md` 2 and 7 (the interim draft path for "holds up", as D-SBR wrote it for priors), `design/FUNCTIONAL.md` F-TOP-4 (carried values, not only score-to-prior), `factory/tasks/`. Interfaces: consumes C2 and C4 as on their main; creates or changes none. No other triage slice is in flight; deliberation S288 (upkeep) changes no part of C4.
Constraints: compose, never re-implement (T4): the answer, cruxes and their VoI come from deliberation through C4; triage computes only the bridge and `triage.worklist`. The proposer and judge run on the agentic-harness mock and the C8 fake in tests and the demo; the real Jev only as a deputy probe later (ST6). Leaves out GitHub sources (step 4) and shared spaces (step 5). spec-check 22274e4 (Codex confirmed; scratchpad report): the slice settles in triage's TECHNICAL, FUNCTIONAL winning: (a) an item that leaves the top and comes back re-enters its own deliberation through C4's idempotent `open` (F-TOP-1 with F-TOP-3), never a second one, so TECHNICAL 2's "at most one deliberation" holds; (b) the "holds up" draft carries its origin label as F-TOP-4 asks (the interim above); (c) state whether an unconfirmed draft (prior or "holds up") enters the order: by D-SBR it does not until confirmed, and the journey's "draft order" is the order without them; (d) drop R3.1 (fixed in S285) from Known limits. F-AGT-2's lens default (LOG S285) stays as it is: not this slice.
`deputy compares`: the triage page changes; there is no separate design file beyond FUNCTIONAL 3 "The top is tested".

## Done

## Deputy decisions

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
