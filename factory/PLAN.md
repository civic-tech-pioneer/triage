# Plan

Kept by the deputy (`/deputy`). The factory's process: `.claude/factory/README.md`.

## In flight

## Sketched

### S275: Alice triages a markdown plan (triage P5, steps 1 and 2)
Sketched 2026-12-02 05:40 UTC by Deputy Rock. Main line. Builder codex (rule 3: S273 claude, S274 codex; codex has the lane), reviewer claude. spec-check: spec-lint 0 errors at a91fa2d (Deputy Scissors); D-SBR below changes TECHNICAL 2 and Q1.
Initiative part: collective-stack / P5 (ledger https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/collective-stack.md, ST3). Builds on P2, P3, P4 (all done). Copied verbatim:
scope change (2026-12-02, Deputy Scissors, cut at r2 of S275): a board keeps working after a session on the 30-item plan only once attitudes#35 lands (api.get reads the whole store; fuel grows with the home). Triage records it as a known limit and measures fuel per provider call; ST3's demo of 30 items waits on attitudes#35, the next attitudes slice after S278. New demand on attitudes for the decomposer: #35 (a store whose read cost does not grow with the home).
| ST3 | triage | P5: steps 1 and 2: items from a markdown file the person picks (file input on the page, text to its logic by watane.call, no grant; at most 1 MiB per call), item subjects keyed by a source hash, a rating scale (Eisenhower preset) and a ranking opened over them, quadrants, the score-to-prior bridge (triage TECHNICAL 2: rating's scores stated as `ranking.prior` in voice `agent:triage/bridge`), one order, the merged worklist, the triage page from the UI kit, copy-to-clipboard. Never writes back to the source. | owns "a board of work items from a source, rated, ranked, and its top tested by deliberation" | P2, P3, P4 | no | agreed | |
| D3 | P5 triage | ranking | ST3: stated priors (`ranking.prior`) from the creator's voices, fused as tiers are | C3 |
| D4 | P5 triage | rating | ST3: open-scale with the Eisenhower preset, add, scores, split, worklist with priority in [0,1], scores-changed | C2 |
| D5 | P5 triage | ranking | ST3: open-ranking with stated priors, add, order/top with certainty per place, next-pairs with priority in [0,1], order-changed, lenses; idempotent per board (triage keeps the frame stable) | C3 |
| C1 | attitudes | rating, ranking, deliberation, triage | `attitudes.wit` (attitudes TECHNICAL 7): `subject(space, type, title, body, refs) -> id`, `get(id)`; `state(space, subject, kind, value, basis, prov, voice)`, `draft(...)` (also with `basis`: opinion or assessment, attitudes F-ATT-5), `retract(space, subject, kind, voice)`; `current(space, kinds, subjects?) -> list<attitude>`; `drafts(space)`; `confirm(drafts)` shown in the attitudes page, never by the caller; `claim(space, worklist, item, ttl)`, `claims(space)`; event `changed` with no space and no kind (a subscriber re-reads through checked calls). F-SAF-1 (attitudes D001, 2026-12-01): a `declare` call bound to the host caller identity names the kinds a capability reads and writes; the participant approves per space on the attitudes page; access = declared ∩ approved; a kind is owned by the full identity that declared it for writing; attitudes stamps caller and space into origin and prov; a grant covers the immediate caller only. Plus the attitudes-agg Aggregate contract (TECHNICAL 4: pure, deterministic, versioned, lenses as parameters, worklists as aggregates), which travels as source: each capability mod carries a verbatim copy of the crate's source under `logic/src/attitudes_agg/`, headed with the attitudes commit it came from, and its CI fails when the copy differs from that commit (a check attitudes ships); the crate uses only watane-dev's allowlisted crates and the UI kit (TECHNICAL 6). Recorded cassettes replay only into demo spaces, provenance "recorded". | owned by attitudes: a conformance suite for attitudes.wit and an oracle test of any engine against the recompute engine on seeded random logs; consumers run it | agreed |
| C2 | rating | triage | `rating.wit` (rating TECHNICAL 6): `open-scale(space, frame, preset?) -> scale`; `set-dim(scale, dim) -> dim`; `add`, `remove(scale, list<subject>)`; `rate(scale, subject, dim, milli or declined, voice or draft)`; `scores(scale, lens) -> list<row>`; `worklist(scale, lens, taker?)`; event `scores-changed(scale)`; `override(scale, subject, milli?)`, creator only. Judges per dimension (rating F-AGT-2); `rate` takes a basis. The full interface is rating TECHNICAL 6. | owned by rating: scores@1 golden values ported from ComputeNet | agreed |
| C3 | ranking | triage | `ranking.wit` (ranking TECHNICAL 6): `open-ranking(space, frame) -> ranking`; `add`, `remove(ranking, list<subject>)`; `prefer(ranking, a, b, a or b or equal, voice or draft)`; `tier(ranking, subject, tier, voice or draft)`; `order(ranking, lens) -> list<row>`; `top(ranking, lens, k) -> list<row>`; `own(ranking, author)`; `next-pairs(ranking, lens, taker, count)`; event `order-changed(ranking)`; `prior` (stated priors). The full interface is ranking TECHNICAL 6. | owned by ranking: PairwiseFit golden values and order-independence | agreed |

Story (ST3): Alice picks `factory/PLAN.md` (30 items) on the triage page. Rating's rater role and ranking's comparer role, enabled by her, rate and compare every item within minutes; she sees quadrants, a score and one order with certainty per place; the merged worklist sends her to splits and close pairs; she copies the order out.
Outcomes (user-sim, on the real programs: watane-dev with attitudes, rating and ranking from their main):
1. A board from a picked markdown file: one item per top-level list entry or heading, title, body and link back; reloading an edited file adds new items, marks removed ones gone, keeps every attitude on the others; the file is never written (F-ITM-1..3).
2. The board opens a rating scale with the Eisenhower preset and shows each item's quadrant and score; the person can add a dimension (F-RAT-1, F-RAT-2).
3. The board's ranking takes the scores as stated priors (D-SBR), the person and the comparer compare pairs, and the order shows certainty per place; a changed score re-bridges the prior (F-RNK-1, F-RNK-2).
4. Roles chosen on a new board (rater, comparer), the lens switch (people, agents, both; both until the person has rated), and one merged worklist, most valuable first (F-AGT-1..3, TECHNICAL 3).
5. Copy the order as a list with links (F-OUT-1).
Touches: the triage repository only (new mod: `logic/`, `ui-src/`, `wit/`, tests, `design/` via spec-change). Interfaces consumed: C1, C2, C3 as built on their main; none created for others. No other triage slice is in flight.
Constraints: compose, never re-implement (T4): scores, splits, orders and their worklists come from rating and ranking through C2 and C3; triage computes only `triage.worklist` v1. Recorded or scripted role answers (agentic-harness C5 test mod) for tests and the demo; the real roles as the capabilities run them. Leaves out deliberation and the "holds up" dimension (P8, ST4), GitHub sources (step 4), shared spaces (step 5).
First task: write D-SBR into design/TECHNICAL.md section 2 and Q1, and F-TOP-4's interim, with the spec-change skill.

## Done

## Deputy decisions

- 2026-12-02 (Deputy Rock, rung 1, S275 BLOCKED 0f8a256): ranking's page-only guards break its F-API-1 and ledger D5; fixed in ranking S276 as a provider bug, not a C3 change. S275 builds the rest behind a C3 adapter, runs its ranking outcomes on slice/S276, merges main once S276 merges. Undo: none needed (implements the written spec).

- D-SBR 2026-12-02 (Deputy Rock, rung 1; settles the ledger's open question "Lens across triage's bridges" for the interim): until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change. Clauses: ranking TECHNICAL 2 and 6 (external callers may only draft; under `stated` only the creator's priors count), rating TECHNICAL 6 (same for outside calls), ledger D-AUTH interim; triage TECHNICAL Q1 names this as its alternative. A confirmed prior is the person's, so the lens "people only" keeps it. Undo: switch the bridge to its own voice once D-AUTH lands (one call site, plus the TECHNICAL 2 text).

## Human answers

## Waiting on the human

## Friction

## Suite time
