# Done

### S613: the top three are weighed in deliberation with Jev as judge
Main line. Sketched 2026-12-20 by Deputy Paper, no separate spec-check: F-TOP-1 to 4 and F-AGT-1 stand as written and are mostly built (S345); this slice wires the judge. Builder Codex, reviewer Claude. The adversary runs (grants: the judge roles are turned on per board space).
Initiative part: dogfood-triage / T4 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), line DT4). Ledger verbatim: "T4: the top three opened in deliberation with Jev as judge, under the people-first lens; the board's setup turns on deliberation's judge roles (`judge-claim`, `judge-edge`) for its space, without which Jev stays silent (deliberation S583); the "holds up" bridge moves the order after a crux answer is confirmed; one run on the real Jev". Builds on: T1 (S606), D1, S1 (built).

Outcomes:
1. A new board's setup offers deliberation's judge roles (`judge-claim`, `judge-edge`) beside rater and comparer; turned on, they hold for the board's space only; turned off, the judge says nothing on that board (F-AGT-1).
2. Each of the top three has a deliberation in which the judge, system-one's Jev mod, states its judgments under the people-first lens; in CI the Jev mod runs on its scripted judge (F-TOP-1).
3. After the person answers a crux and confirms the "holds up" draft in Attitudes, the order moves: an item the deliberation doubts can leave the top, the item that enters gets its own deliberation, and the one that left keeps its deliberation (F-TOP-2, F-TOP-3, F-TOP-4).
4. A kept served regression in the `proof` job runs outcomes 1 to 3 on the scripted judge.
5. One run on the real Jev: a deputy probe on the Mac after merge (Waiting on the human: the app's access to ~/Documents and the key in the vault page); it gates no merge.

Touches: triage `logic/` (board setup roles, deliberation adapter, the holds-up bridge), `ui-src/`/`ui/` (the setup's role choice only), `tests/`, `design/TECHNICAL.md`, CI's provider pins (deliberation, system-one). Interfaces: none new; uses deliberation's judge roles and system-one's `judge` as built.
Design: the setup's role list keeps its look (factory/screens/S345 and the S606 board page); deputy compares the setup at 375 and 1280 px against main.
Constraints: no real Jev, Claude or key in any cloud test; a deliberation or system-one bug goes to that project as an issue; nothing written to the source.
Done 2026-12-21: merged fb15ba8d (PR #174), 4 rounds; deliberation pinned at dacc4f3d (S614). Polish #175, #176 (core), board-id collision #177 (core). Outcome 5 (real Jev) is a deputy Mac probe, waiting on the human.


Merged slices, oldest first: each sketch as it was, and a digest line.

### S275: Alice triages a markdown plan (triage P5, steps 1 and 2)
Sketched 2026-12-02 05:40 UTC by Deputy Rock. Main line. Builder codex (rule 3: S273 claude, S274 codex; codex has the lane), reviewer claude. spec-check: spec-lint 0 errors at a91fa2d (Deputy Scissors); D-SBR below changes TECHNICAL 2 and Q1.
Initiative part: collective-stack / P5 done (ledger https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/collective-stack.md, ST3). Builds on P2, P3, P4 (all done). Copied verbatim:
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

Digest: S275 merged 2026-12-02 11:32 UTC (triage#5, rebase 1689559a). Alice picks a markdown plan and gets a triage board: items with links back, Eisenhower quadrants and scores from rating, one ranking order with certainty per place fed by the scores as drafted priors, roles and lens, one merged worklist, copy-out. Builder codex, reviewer claude; rounds r1 4/10, r2 5/7 (cut F2.1: fuel known limit until attitudes#35), r3 0/7 approve. Cut at r3: batch comparer button (#6); accepted R3.1 (#7); polish #8. In flight 05:40-11:32 UTC (~6 h).

### S285: triage upkeep after S275 (batch comparer, R3.1, polish)

Sketched 2026-12-02 11:40 UTC by Deputy Rock. Upkeep lane. Builder claude, reviewer codex. Exempt from the size rule (upkeep). spec-check: not rerun (docs-only records into design/TECHNICAL.md 7; last a91fa2d).
Issues, guards first: #6 (core: "Run up to 20 pairs" stops with already_claimed after the first pair; the review's red test `regress_S275_batch_comparer.test.tsx` is in triage#5's r3 comment), #7 (record accepted R3.1 in TECHNICAL 7; the cheap fix there is welcome), #8 (polish P3.1 to P3.5, and of P3.7 what is cheap: import progress and a disabled Create board while importing, a readable not_granted with the Attitudes path, absolute links back, plain titles, the dimension named on duplicate worklist rows).
Outcomes (user-sim, on the real programs with attitudes, rating and ranking from main):
1. On a board, "Run up to 20 pairs" runs up to 20 comparer pairs in a row with no error (#6).
2. design/TECHNICAL.md 7 records R3.1 (or it is fixed and tested), and the lens note moves there with its decision (#7, P3.1).
3. Each other item of #8 taken is checked by a test or on the page; the PR body lists `Fixes #n` per issue closed and names what of P3.7 stays open.
Touches: `logic/`, `ui-src/`, `ui/` (rebuilt), `tests/`, `design/`, `factory/tasks/`. Interfaces: none created or changed; consumes C1, C2, C3 as on their main.
Constraints: no edits outside triage. The 30-item fuel limit stays the known limit until attitudes#35 (attitudes S282 in flight).

Digest: S285 merged 2026-12-02 ~19:30 UTC (triage#10, rebase fcd46751). "Run up to 20 pairs" runs 20 pairs with slow comparers and stops quietly when claimed; pending raters and pairs survive a reload; R3.1 fixed; the #8 polish. ST3 checked by the r2 user-sim: 30 items from intake to a ranked list in one app, no fuel or limit error. Builder claude, reviewer codex (+ Claude user-sim beside each Codex review: Codex env has no agent provider); rounds r1 2/2 + user-sim 2, r2 1/0 + user-sim ACCEPTED, r3 0/0 approve. Polish #17-#22. In flight ~11:37-19:30 UTC (~8 h).

### S289: the top is tested (ST4, builder Claude)

Initiative part: collective-stack / P8 (https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/collective-stack.md). Story ST4: Alice tests her top three in deliberation; a crux she answers moves an item out of the top. Demo: the triage page and deliberation's live map. Builds on P5 (done, S275, S285), P6 (done, S269; the C8 fake as ST6 allows), P7 (done with P2).
Ledger part, verbatim: | ST4 | triage | P8: each item entering the top opens a deliberation; the answer-to-rating bridge (triage TECHNICAL 2: the answer rated on "holds up" by `agent:triage/bridge`, named judge of that dimension); the order stays advice | owns "a board of work items from a source, rated, ranked, and its top tested by deliberation" | P5, P6, P7 | no | done 2026-12-02 (S289, triage#25) | |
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

Initiative part: collective-stack / P8: done (S289, triage#25, rebase c3312715, 2026-12-02 21:16).
Digest: each item entering the top three opens one deliberation; its answer drafts the item's "holds up" rating, which once confirmed moves the order; a refused govern is retried by the next test-top (the ungoverned set). Builder Claude, reviewer Codex; rounds r1 1/1 (user-sim ACCEPTED), r2 2/0 stalled -> deputy ruling (F2.1 accepted: TECHNICAL 2 known limit; F2.2 fixed), r3 0/0 approve. In flight ~19:20-21:16.

### S294: triage upkeep after S285 and S289 (board polish)

Sketched 2026-12-02 21:30 UTC by Deputy Rock. Upkeep lane. Builder claude, reviewer codex. Exempt from the size rule (upkeep). spec-check: not rerun (polish on the page and its worklist order, no spec text changes; last 22274e4).
Issues: #18 (a fresh space needs up to three Create board attempts), #11 (worklist: splits and close pairs come after cover rows), #22 (after one comparison the order lists only the compared items), #19 (Run raters for all items shows no progress), #21 (Run up to 20 pairs says nothing when no pairs are left), #20 (no Complete all for raters), #17 (the open P3.7 items: a loaded board vs the form's space, raw subject ids). Not #3 (C2 interim: waits on the D-AUTH signature design).
Outcomes (user-sim, on the real programs with attitudes, rating, ranking and deliberation from main):
1. On a fresh space, one Create board click makes the board (#18).
2. The merged worklist puts splits and close pairs before cover rows, as triage FUNCTIONAL's worklist order says (#11).
3. After one comparison the order still lists every item of the board (#22).
4. Running raters for all items, and up to 20 pairs, shows progress and says plainly when nothing is left to do; raters can be completed for all items at once (#19, #20, #21).
5. A loaded board sets the form's space, and titles show without raw subject ids (#17). The PR body lists `Fixes #n` per issue closed, and names any item left open.
Touches: `logic/`, `ui-src/`, `ui/` (rebuilt), `tests/`, `factory/tasks/`. Interfaces: none created or changed; consumes C1 to C4 as on their main.
Constraints: no edits outside triage. D-SBR and the S289 F2.1 known limit stand. `deputy compares`: none (no design for the triage page beyond the UI kit).
Digest: making a board needs one Create click (one approval round on a used home, two on a fresh one, a provider limit in TECHNICAL 7); coverage rows follow splits, close pairs and cruxes; the order lists every item; batch runs show n of N; a loaded board fills its form. Builder Claude, reviewer Codex, 1 round (0/3; user-sim rerun after an SSL routing block). Fixes #11 #17-#22; polish -> #28-#30. Merged triage#27 (rebase 4e435e2d) 2026-12-02 23:40, ~2.4 h in flight.

### S298: triage upkeep after S294 (board polish follow-ups)

Sketched 2026-12-03 00:40 UTC by Deputy Scissors. Upkeep lane. Builder codex, reviewer claude. Exempt from the size rule (upkeep). spec-check: not rerun (polish on the page, a test and a fallback label, no spec text changes; last 22274e4).
Issues: #28 (a retry after a grant refusal rereads the form and file and can create a different board), #29 (a worklist row whose item lookup fails shows its raw subject id), #30 (no regression that a refused ranking add still calls rating and leaves registration pending). Not #3 (C2 interim: waits on the D-AUTH signature design).
Outcomes (user-sim, on the real programs with attitudes, rating, ranking and deliberation from main):
1. After a refused grant, changing the form or file before returning does not change the board the automatic retry creates: it opens the board first asked for (#28; guard: core).
2. A worklist row whose item cannot be looked up shows a neutral label, never a raw subject id (#29; polish).
3. A regression test proves that when ranking refuses an add, rating is still called and the item's registration stays pending (#30; guard).
The PR body lists `Fixes #n` per issue closed, and names any item left open.
Touches: `logic/`, `ui-src/`, `ui/` (rebuilt), `tests/`, `factory/tasks/`. Interfaces: none created or changed; consumes C1 to C4 as on their main.
Constraints: no edits outside triage. D-SBR and the S289 F2.1 known limit stand. `deputy compares`: none (no design for the triage page beyond the UI kit).
Digest: a retry after a refused grant opens the board first asked for, unknown worklist items read as a neutral label with compare disabled, and a regression test proves a ranking refusal still asks rating and keeps the item pending. Builder Codex, reviewer Claude; r1 1/4, r2 0/4 approve; merged 2026-12-03 02:08 UTC (459bea06), ~1.5 h in flight. Polish #33-#35. Accepted: P2.3 the advance_import wiring into the register_pending seam is unpinned (host imports out of unit reach).

### S306: triage upkeep, S298 polish (#33 to #35)

Sketched 2026-12-03 04:40 UTC by Deputy Scissors. Upkeep lane, exempt from the size rule (polish only; no story is ready on the ledger). Builder codex (rule 3: S305 is Claude, S304 Codex), reviewer claude. spec-check: not rerun (no spec rule changes). Not #3: it waits on the rating allow-kind question with the human.
Issues: #35 (after an automatic retry, the form's rater and comparer profiles and roles reset to the request that was opened), #34 (a test pins `setFile(null)` on retry, S298.test.tsx:11), #33 (scope the worklist Equal lookup in f1_3, App.test.tsx:65, and add a case with a known and an unknown worklist row).
Outcomes (user-sim, on the real programs):
1. After an automatic retry, the form shows the profiles and roles of the request that was opened, not what was typed after it (#35).
2. Removing `setFile(null)` from the retry path makes a test fail (#34).
3. The f1_3 test finds Equal only in its own worklist row, and a known plus unknown row case passes (#33). The PR body lists `Fixes #n` per issue closed.
Touches: `ui-src/`, `ui/` (built assets), `factory/tasks/`. Interfaces: none.
Constraints: no edits outside triage.
Merged 2026-12-03 PR #37. After an automatic retry, the board's form keeps the profiles and roles of the request that was opened, and the retry and worklist tests pin their guards. Builder codex, reviewer claude; r1 0/4 approve (user-sim ACCEPTED on watane-dev serve). Polish -> one issue. Upkeep. ~1.9 h in flight (delivery sat ~30 min unseen: DELIVERED in the PR body only).

### S310: the triage board at parity with the design comparison (builder codex)

Sketched 2026-12-03 06:30 UTC by Deputy Rock. Parity lane: the collective-stack stories ST1 to ST4 and ST6 are done; ST5 and later wait on the human. Builder codex (rule 3: S308 claude, S309 codex), reviewer claude. Precedents: rating S291, ranking S301. spec-check was not rerun: the design last changed in S294 (4ca8abb), whose review read it against the code, and this slice adds no rule. It builds F-RNK-1 and attitudes F-SHW-2, F-SHW-3, F-SHW-8.

Story: Alice triages her plan in dark mode on her phone. She compares any two items she picks, not only the first two in the order. She opens a row to see every rating behind its score, per dimension, with author and voice. When an answer moves the order, rows glide to their new rank and a moved item stays marked for a while. From the feature-by-feature comparison with ComputeNet's alignment triage demo (2026-12-02): issues #12 to #15.

Outcomes (a user-sim checks each on the real programs: triage, rating, ranking, attitudes, the agentic-harness mock):
1. The page follows the system theme. The kit copy matches attitudes main (Drift, light and dark), the page's CSS uses only `--kit-*` tokens, both schemes pass the kit's contrast test, and nothing moves under reduced motion (#12).
2. The person picks any two active items and prefers one or marks them equal, and the order takes it in (#13; F-RNK-1).
3. A row opens its ratings per dimension, with author and voice, through the kit's table (#14). Naming the outlier to hear first is left out: it needs a FUNCTIONAL rule.
4. When the order changes, rows glide to their new rank, a moved row shows how far it moved in words or a mark (not by colour alone) for about 1.5 s, and nothing moves under reduced motion (#15).
5. The S306 test gaps are closed (#38).

Touches: triage only: `ui-src/` (and its kit copy), `ui/` (rebuilt), `tests/`, the design/TECHNICAL lines that record these parts as missing, and `factory/tasks/`. Interfaces: creates or changes none. No other triage slice is in flight.
Constraints:
- Leaves out #16 (needs FUNCTIONAL rules) and #3 (waits on the rating allow-kind question with the human).
- On a phone, a row and its opened detail each take their own full-width line (the S301 r5 lesson).
- `deputy compares`: the board, an opened row and the compare picker, light and dark, at 1280 and 375 px, against the alignment triage demo (screenshots on the PR). Mac-only: none.
Merged 2026-12-03 09:09Z PR #40 (6791c5ed). Alice can compare any two items, open a row to see every rating behind its score with author and voice (stacked on a phone), and watch moved rows glide, in light or dark. Builder codex, reviewer claude; rounds r1 5/6, r2 4/6, r3 0/5 (approve), deputy compare D3.1/D3.2 + P3.1 answered, r4 0/4 (approve). About 2.7 h in flight. Follow-ups: #42 (parity gaps), #43 (raw milli score), #44-#46 (polish), attitudes#79 (kit heading).

### S313 triage upkeep: scores in one unit, empty rows said, tests pinned (upkeep lane)
Upkeep slice (exempt from the size rule). Builder Codex, reviewer Claude. Issues in order: #43 (core), #47 (core), #45, #46, #44 (polish).
1. #43: every score on the page shows in the rating scale's own unit with one decimal (Rating panel "Score 8.0", not 8000.00), the same as the opened row's table. Fixes #43.
2. #45: opening a row with no ratings shows a 'No ratings yet' line, so Alice can tell an empty row from one still loading. Fixes #45.
3. #46: at 1280 px every column of the opened row's detail (Basis, State, Provenance) is readable with no hidden horizontal scroll, as at 375 px. Fixes #46.
4. #47: a test names each id it checks for F-ITM, F-OUT, F-RAT, F-RNK, F-TOP ids listed in #47; any id with no behaviour behind it is reported in the PR body, not built. Fixes #47.
5. #44: the S310 test hygiene items (kit_sync gaps, vacuous wait, stubs restored, jsdom width) are fixed. Fixes #44.
- Touches: ui-src/ (page, tests), tests/. No interface with another project changes; no spec text changes, except an id reported unbuilt (the deputy places it).
- Leaves out: #42 parity gaps (a story, its own slice), #16 (needs a spec rule), #3 (waits for D-AUTH).
- `deputy compares` the Rating panel and opened row at 1280 and 375 against the S310 shots before merge.

Done 2026-12-03 (PR #49, cba82b86): scores read in one unit with one decimal, empty rows say so, and the opened row stacks each rating as its own block at every width; a kit-sync CI job keeps the kit copy equal to attitudes main. Builder Codex, reviewer Claude, 2 rounds (2/7, 0/3) + deputy compare (D2.1 record separation). Main bugs seen in review: #50-#53. ~3 h in flight.

### S321 triage upkeep: requirement pins, Lens and error lines that stay true, Compare fits (upkeep lane)
Sketched 2026-12-03 13:05 UTC by Deputy Rock. Upkeep slice (exempt from the size rule). Builder Codex (rule 3 would pick Claude; overridden: Claude weekly usage at 94% until 00:00 UTC), reviewer Claude. Issues: #54 (core), #53, #52, #51, #50.
1. #54: a test names F-ITM-3 and F-RNK-1 beside the assertion that checks each; an id with no behaviour behind it is reported in the PR body, not built. Fixes #54.
2. #53: the Lens select changes only when the person changes it; a refresh or a new rating never switches it to "People only". Fixes #53.
3. #52, #51: an error line names the failure in words (no raw "Error: role_conflict") and goes away once a later run succeeds. Fixes #52, #51.
4. #50: with a long item title the Compare selects stay inside the Order panel at 375 and 1280 px. Fixes #50.
- Touches: ui-src/ (page, tests), ui/ (rebuilt), tests/. Interfaces: none change. The kit copy stays equal to attitudes main (kit-sync green).
- Leaves out: #42 parity gaps, #16 (needs a spec rule), #3 (waits for D-AUTH).
- `deputy compares` the Order panel and a board with an error line at 375 and 1280 against the S313 shots.

Done 2026-12-03 (PR #56, 932b62f8): requirement pins tightened, the kit re-synced to attitudes 094de11, error lines that stay until the person acts again with words for role_conflict and role_disabled, the Lens following the board (F-AGT-2), and Compare fitting at 375 px. Builder Codex, reviewer Claude, 1 round (4/4) + deputy check and compare. Issues found outside the slice: #57-#61. About 3.5 h in flight.

### S323 triage upkeep: one refresh per burst, no page wider than the screen, one true grant line, no title item (upkeep lane)
Sketched 2026-12-04 00:10 UTC by Deputy Scissors. Upkeep slice (exempt from the size rule). Builder Codex, reviewer Claude. Issues: #57, #58, #59, #61.
1. #57: a burst of board-changed or changed events makes one api.get, not one per event; no raw `WataneError: too many page calls` reaches the page. Fixes #57.
2. #58: with a one-word 300-character title nothing on the page scrolls sideways at 375 px (.link-back, the Rating panel's articles, every panel). Fixes #58.
3. #59: on test-top not_granted exactly one line shows, and it names the grant that is missing. Fixes #59.
4. #61: a file's title heading (`# Plan`) is not imported as an item; check the import rule in design/FUNCTIONAL and cite its id in the test. Fixes #61.
- Touches: ui-src/ (page, tests), ui/ (rebuilt), the import code and its tests. Interfaces: none change. The kit copy stays equal to attitudes main (kit-sync green).
- Leaves out: #60 (approving ranking's cross-mod read may belong in attitudes: the build team says in the PR body where it belongs), #42, #16, #3.
- `deputy compares` the board at 375 and 1280 px with a long title and with the not_granted line against the S321 shots.

Done 2026-12-04 (PR #63, 3db7bae8): a burst of board events now makes one refresh with no raw page-call error, a one-word 300-character title no longer widens the page at 375 px, test-top not_granted shows one line naming the missing grant, and a file's title heading is no longer an item. Builder Codex, reviewer Claude, 2 rounds (4/7, 0/7) + deputy compare finding D2.1 (1280 px label gap, fixed). Issues found: #64 (polish). About 2 h in flight.

### S333 triage upkeep: a steady event stream still refreshes; old boards keep their item keys
Sketched 2026-12-04 05:15 UTC by Deputy Rock. Builder Codex (rule 3: S331 Claude, S332 Codex; the lane's own call: Codex), reviewer Claude. Issues: #64 (upkeep). Upkeep lane: small by design.
1. P2.1: under a steady stream of events (40 events 20 ms apart) the board still refreshes at least once during the stream (red test steady_stream_still_refreshes). Core.
2. P2.4: a pre-S323 board read from '# Tasks\n## Tasks' keeps each entry's key and its attitudes: the skipped title counts toward seen (F-ITM-2, TECHNICAL 4). Core.
3. P2.2, P2.3, P2.5 to P2.7: no api.get after unmount; a failing refresh never masks the test-top error; the grant line reads in full; tests and CSS as the review says. Polish. Fixes #64.
- Touches: ui-src/ (App.tsx, tests), ui/ (rebuilt), logic/src/source.rs and its tests. Interfaces: none change.
- Leaves out: #60 (needs the attitudes page, where S329 is in flight), #42 and #16 (need FUNCTIONAL rules first), #3 (waits on a signature parameter).

Done 2026-12-04 05:45 UTC (triage#66, rebase). Digest: a board under a steady event stream still refreshes, and boards made before S323 keep their item keys and attitudes. Builder Codex, reviewer Claude, 1 round (0/4), user-sim ACCEPTED; no deputy compare (only a CSS min-width removal, checked by user-sim on the built page). Polish and leftovers: https://github.com/civic-tech-pioneer/triage/issues/67. Under an hour in flight.

### S339 triage upkeep: S333 polish, a plain sentence for an unavailable deliberation, one alert at a time, a capped re-import (upkeep lane)
Sketched 2026-12-04 07:30 UTC by Deputy Scissors. Upkeep slice (exempt from the size rule). Builder Codex (rule 3: S336 and S338 are Claude), reviewer Claude. Issues: #67, #60.
1. #67 P1.1 to P1.4 as listed in the issue (test fixture trimmed, the unmount test pins the guard that matters, the removed `.panel` rule pinned, a comment on the counted skipped title).
2. #67 pre-existing: `deliberation_unavailable` reaches the person as a plain sentence, never the raw error; after a failed Test top, a later grant notice replaces the old action error instead of showing under it; `continue-import` stops after a bounded number of calls when a provider answers something other than true, and says so. Fixes #67.
3. #60: find where ranking's cross-mod read of `local/triage#triage.item` should be approved. If triage must declare or offer something for the Attitudes page to show it, do that and test it on the real programs (Fixes #60). If the gap is the Attitudes page's own, change nothing there: write in the PR body what attitudes needs, and say `Refs #60`; the deputy moves it.
- Touches: ui-src/ (page, tests), ui/ (rebuilt), logic/src/source.rs (comment, import cap), tests/. Interfaces: none change.

Done 2026-12-04 10:38 UTC (triage#69, rebase). Digest: S339 merged; a failed Test top now shows one plain alert, the stored test-issue notice only when test-top itself returned an error, and a host refusal or trap the plain "unavailable" sentence. Builder Codex, reviewer Claude, 3 rounds (r1 4/5, r2 1/4 stalled -> deputy narrowing ruling, 2 risks accepted in TECHNICAL; r3 0/3, user-sim ACCEPTED, one more risk accepted by the deputy). Polish https://github.com/civic-tech-pioneer/triage/issues/73. About 3 h in flight.

### S345 triage upkeep: large boards, a lost pending board, the S339 leftovers (upkeep lane)
Sketched 2026-12-04 10:40 UTC by Deputy Paper. Builder Claude (rule 3: S343 and S344 are Codex), reviewer Codex. Upkeep lane; exempt from the size rule. spec-check: spec-lint only at 8f3f5c9 (PASS, warnings only).
Outcomes are each issue's check, guards and core first:
1. #70 (core): a board of 300 items loads and refreshes on rating's scores-changed without a fuel error.
2. #71 (core): after a page reload, either a pending Create board is still made when the person comes back, or its notice is gone.
3. #73: the S339 alert ruling pinned by the tests the r3 review gives; the stale-notice risk recorded in design/TECHNICAL.md section 5 beside the detail-load limit; the pre-existing page wording it lists (mods named on a failing board load, stale grant notice, raw clipboard error, the Test-the-top label before a first test) fixed where cheap.
4. #72 (polish): a tested row names its question by title, or shows no id.
5. #60: check on current attitudes main that ranking's read of `local/triage#triage.item` can be approved on the Attitudes page; close #60 with the commit that did it, or fix triage's declaration.
- Touches: logic/ (board read size), ui-src/ + ui/, tests/, design/TECHNICAL.md. Interfaces: none changed; C2/C4 calls as on main.
- `deputy compares` the board's alerts and a tested row at 375 and 1280, light and dark, against main.

Done 2026-12-04 13:20 UTC (triage#75, rebase, 8033aaa5). Digest: a Create board waiting for approvals survives a reload and is tried again when the person comes back; tested rows show the item title, not a question id; the S339 leftovers and #60 are done; the large-board fuel failure (#70) is traced to rating's scores (rating#66, checked patch). Builder Claude, reviewer Codex, 2 rounds (r1 1/3, r2 0/0). User-sim rejected only on the accepted TECHNICAL 7 fuel limit; deputy read the UI diff (alert wording only) in place of a compare. Closes #71 #72 #73 #60, Refs #70; polish #76. About 2.5 h in flight.

### S355 triage upkeep: the 300-item proof and the approval probe (#76) (upkeep lane)
Sketched 2026-12-04 13:20 UTC by Deputy Rock. Builder Codex (rule 3: S353 Claude), reviewer Claude. Upkeep lane; exempt from the size rule. rating#68 (S351) fixed the fuel cause, so the 300-item run can now pass.
1. #76 P1.1: `tests/regress_S345_large_board.py 300` runs on the real programs in CI (a slow job is fine) against rating main, and passes: import, `get` under both lenses, a rating confirmed on Attitudes that shows in the next `get` (F-RAT-2, F-RNK-2 at 300 items).
2. #76 P1.3: a Chromium probe shows that a Create board waiting for approvals keeps its notice across a reload and is made once the person approves on the Attitudes page.
- Touches: `tests/`, `.github/workflows/` (the slow job and the rating ref), TECHNICAL 7 (the fuel limit line is no longer a limit). No behaviour change, no interface change. Fixes #76.
- No page change: no deputy compare.

Done 2026-12-04 (PR #78, cf8d0517): the 300-item board proof runs green in CI against rating main, and a probe shows the pending-board notice survives reloads until the board is made (mutant caught). Fixes #76. Builder Codex, reviewer Claude; 1 round (0/5). Polish #79. About 55 min in flight.

### S358 triage upkeep: tests that cannot hide a fuel regression or a stuck import (#79) (upkeep lane)
Sketched 2026-12-04 14:22 UTC by Deputy Paper. Builder Codex (rule 3: S356 Claude, S357 Codex), reviewer Claude. Upkeep lane; exempt from the size rule.
1. #79 P1.2 (core): `tests/regress_S275_board.py` fails on a fuel error on the 30-item board (the known-limit branch is gone, since S351/S355 removed that limit).
2. #79 P1.3, P1.4 (core): the 300-item import loop records a failure when it never finishes; the approval probe waits for the board or the notice instead of a fixed 2 s and reports the right stage.
3. #79 P1.1, P1.5 (polish): design/TECHNICAL.md's sharding line links attitudes#35 and says a space read costs the whole space; P1.5 as the review says. Fixes #79.
- Touches: tests/, design/TECHNICAL.md (one paragraph). No behaviour, interface or page change: no deputy compare.

Done 2026-12-04 (PR #81, 3c53f2fd): the triage tests now fail on a fuel error on the 30-item board and on a 300-item import that never finishes, and the approval probe waits for the board or the notice instead of a fixed delay. Fixes #79. Builder Codex, reviewer Claude; 1 round (0/4; user-sim rejection triaged to polish by the deputy: the test stays red). Polish #82. About 40 min in flight.

### S362 triage upkeep: the board tests report the real cause of a failed import (#82) (upkeep lane)
Sketched 2026-12-04 15:10 UTC by Deputy Scissors. Builder Codex (rule 3: S360 Claude, S361 Codex; two in three), reviewer Claude. Upkeep lane; exempt from the size rule. No spec-check: no spec rule changes.
1. #82 P1.1 (core): when the 300-item import stalls or breaks on fuel before 6 items, `tests/regress_S345_large_board.py` reports `regress_S345_import_done` or `regress_S345_import_fuel` with the last reply, not an `IndexError` (the S358 review's stub test goes green).
2. #82 P1.2, P1.3 (core): the approval probe names the right stage for an Attitudes-side timeout in every round, and the import loop after `api.reload` in `tests/regress_S275_board.py` records its own failure when it never finishes.
3. #82 P1.4 (polish): the large-board test's docstring gives the default size. Fixes #82.
- Touches: `tests/` only. No behaviour, interface or page change: no deputy compare.

Done 2026-12-04 (PR #84, fc2426d7): a failed large-board import, an approval timeout and a stuck import after reload are each reported with their real cause and stage. Fixes #82. Builder Codex, reviewer Claude; 1 round (0/5). Polish #85. About 25 min in flight.

### S364 triage upkeep: the approval probe blames the right side, and the board tests' last loose ends (#85) (upkeep lane)
Sketched 2026-12-04 15:40 UTC by Deputy Scissors. Builder Codex (rule 3: S362 Codex, S363 Claude), reviewer Claude. Upkeep lane; exempt from the size rule. No spec-check: no spec rule changes. This closes the chain of review polish on these three test files (#79, #82, #85): wording-only findings on them go to one issue, not another slice.
1. #85 P1.1, P1.2 (core): a hang in each step of the approval probe (new page, Attitudes grant, triage reload) is reported under that step's own stage, never the previous round's or the other program's.
2. #85 P1.3, P1.4 (core): the large-board test refuses a size below 6 with a message, and the reload import loop stops on its first error reply as the first loop does.
3. #85 P1.5 (polish): the large-board docstring wraps evenly. Fixes #85.
- Touches: `tests/` only. No behaviour, interface or page change: no deputy compare.

Done 2026-12-04 (PR #87, 8a13e395): when the approval probe hangs in triage or Attitudes, the hang is reported under its own stage and round, and the body read is bounded, so no second timeout hides the stage. The polish chain on the three probe test files is closed in #88. Builder Codex, reviewer Claude; 2 rounds (1/3, 0/4). About 2 h in flight. Suite times not recorded.

### S382 triage upkeep: the probe tests' closing polish (#88) (upkeep lane)
Builder Codex, reviewer Claude. Upkeep, exempt from the size rule.
1. #88 P2.1: the triage hang-stage regression covers triage navigation, triage reload (AC2) and the Attitudes grant steps (AC3); it fails when the stages are removed (shown red under that mutant), and still runs in about 33 s. (*guard*)
2. #88 P1.2: each step of the approval probe is reported under the stage it belongs to (Space fill, file choice, Create board, Load space). (*polish*)
3. #88 P1.3: a large-board size that is not a number ends in a one-line usage error, not a traceback. (*polish*)
4. #88 P2.2: the hang-stage docstring states the real run time. Fixes #88. (*polish*)
- Touches: tests/regress_S364_triage_hang_stage.py, tests/regress_S355_approval_probe.py, tests/regress_S345_large_board.py; nothing under logic/, ui/ or design/. Interfaces: none change.
- Leaves out: #42 and #16 (ui-parity, need spec rules first).
Done 2026-12-05 06:05 UTC (#92). The probe tests report each step under its own stage, the hang-stage regression covers reload and the Attitudes steps and fails without the stages, a non-number size gives a usage line. Fixes #88. Builder Codex, reviewer Claude, 1 round (r1 0/2; polish left on the PR, not scheduled). About 0.5 h in flight.

### S389 triage upkeep: F-TOP-4 pinned (upkeep lane, #93)
Sketched 2026-12-05 08:30 UTC by Deputy Paper. Builder Codex, reviewer Claude. Upkeep: exempt from the size rule; no spec-check (upkeep). Protects: core.
1. #93: each part of F-TOP-4 triage builds is named by a test (`..._f_top_4` with `// F-TOP-4` or `// F-TOP-4 (part): checks ...; not ...` above it) that fails when the behaviour breaks: a carried value (score-to-prior, answer-to-rating) is labelled with where it came from and opens that capability's page; it is a draft until the person confirms it in Attitudes and counts once confirmed. Each part with no behaviour behind it is listed in the PR body, not built. F-TOP-4. Fixes #93.
- Touches: tests and ui-src tests; product code only where a pin shows a bug (then say so in the PR body). Interfaces: none change.
- Leaves out: triage's own agent voice (waits on the human), step 4 (GitHub source; needs a ledger part).
Done 2026-12-05 (PR #95, rebase c355e490): F-TOP-4 pinned by tests that fail under mutation; the triage kit is synced again (main kit-sync green). Builder Codex, reviewer Claude, 2 rounds (r1 4/2, r2 0/4 approve). Polish #96-#98.

### S393 triage: upkeep after S389 (upkeep lane; #97, #96, #98)
Sketched 2026-12-05 10:00 UTC by Deputy Rock. Builder Codex, reviewer Claude. Upkeep: exempt from the size rule; no spec-check (no requirement changes).
1. core: the public wrappers' wiring to the real providers is pinned: a no-op rate closure or a swapped draft_prior/open fails a test (#97; lib.rs:459-466, ranking_adapter.rs).
2. polish: the F-TOP-4 logic-pin comments say "checks ...; not ..." and none overclaims (#96); send_holds_up takes FnOnce and the S389 PR body note is settled (#98).
- Touches: triage's logic crate (lib.rs, ranking_adapter.rs, its tests). Interfaces: none change. Fixes #97, #96, #98.

Done 2026-12-05 11:52 UTC (triage#100, rebase, 6fab6ea9). Digest: a no-op, dropped or swapped call from triage's public wrappers to the real rating and ranking providers now fails a test; the F-TOP-4 pins say what they check; send_holds_up takes FnOnce. Builder Codex, reviewer Claude; 1 round (0/3) after a kit-sync follow-up (attitudes S387 moved the shared kit). Accepted: R1.1 (wrapper arguments pinned only by review; same class as S389 P2.2). Polish #101. About 1 h 35 min in flight. Fixes #97 #96 #98.

### S413 triage: guard: refresh the copied deliberation interface, and fail CI on a drifted copy (watane-mods#37)
Sketched 2026-12-06 ~22:10 UTC by Deputy Paper. Guard: the collection's scheduled demo on `main` has been red three days (2026-12-04 to 12-06): `watane-dev add` of deliberation in triage says "provider dependency differs". Smaller than the size rule: a guard. Builder Claude, reviewer Codex.
1. `wit/deps/` holds each provider's interface as that provider's `main` has it (deliberation first; check the other five), refreshed with `watane-dev add <provider folder>`, and triage's own tests still pass against it.
2. Triage's CI fails, naming the provider, when a copy under `wit/deps/` differs from what `watane-dev add` would write from the provider's released or `main` interface, so the next drift shows on the PR that causes it, not on the daily demo.
- Touches: `wit/deps/`, `wit/world.wit` only if imports change, triage's code only where a refreshed interface needs it, `.github/workflows/` (the drift check). Interfaces: none change; triage follows deliberation's.
- Constraints: `Fixes` watane-mods#37 in the PR body (cross-repo). The collection-wide version of the check is a factory change for the human, not this slice.
- Done 2026-12-07 (triage#105, 7bdf9915): triage installs beside its providers' main again, and CI names the provider whose copied interface drifts. Builder Claude, reviewer Codex, 1 round (0/1), about 2 hours in flight. Polish left: an issue for the --write test.

### S418 triage: upkeep: pin the public wrappers to the real providers, and clear the polish backlog
Sketched 2026-12-07 ~03:50 UTC by Deputy Scissors. Upkeep lane (exempt from the size rule): triage's open `upkeep` issues, core first. No spec-check: it changes no spec document. Builder Codex, reviewer Claude.
1. #97 (core): a test fails when a public wrapper (`lib.rs` around 459-466, `ranking_adapter.rs` `draft_prior` and `open`) stops calling the real rating or ranking provider; the no-op `rate` closure that now survives is gone or caught.
2. #96, #101, #98 (polish): the F-TOP-4 logic-pin comments say what they check and what they do not, with no overclaim; the refused-contract leftovers are trimmed; `send_prior` and `send_holds_up` take `FnOnce`; the board is read after delivery; R1.1 recorded where #101 says.
3. #106 (polish): a test covers the drift refresh (`--write`) and a clean recheck after it.
- Touches: `logic/src/` (`lib.rs`, `ranking_adapter.rs`), triage's tests, the drift-check script or workflow from S413. Interfaces: none change.
- Constraints: the PR body lists `Fixes #<n>` for each issue it fixes; an item found already fixed on `main` is closed with the commit that fixed it. #98's "PR #95 body out of date" is fixed by editing that PR body, no code. #42 and #16 (ui-parity, needs-spec) stay out.
- Done 2026-12-07 (triage#108, 90131468): the public wrappers are pinned to the real rating and ranking calls, the drift refresh has its test, and deliberation's copied interface is current again. Builder Codex, reviewer Claude, 1 round (0/3) plus one drift refresh before review, about 1.2 hours in flight. Polish left: #101 (reopened).

### S477 triage upkeep: host 0.2.0 WIT in the vendored copies, and S393/#111 leftovers
Sketched 2026-12-12 by Deputy Paper. Upkeep lane (size rule exempt; #118 guards main: every PR's drift and proof jobs are red). Builder Codex, reviewer Claude.
1. The provider-interface drift checks and the s345 proof pass on the PR and on main's nightly: every vendored provider and mock WIT copy (`wit/deps/watane-host` and the provider copies) declares the `watane:host` version that attitudes and agentic-harness now ship (0.2.0), refreshed from them rather than hand-edited (#118, guard).
2. The cross-board session-limit risk accepted at #111 is one line in `design/TECHNICAL.md` section 7 (#119).
3. The S393 polish: refused-contract fixtures start from `tests/open.json` with one refusing fake; `send_prior` takes `FnOnce`; `top-rate-refused.json` reads the board after the `changes.changed` delivery and expects `holds-up: null`; R1.1 recorded (#101, polish).
- Touches: `wit/deps/`, the provider copies the drift job compares, the s345 proof's mock, `tests/*refused*.json`, `logic/src/ranking_adapter.rs`, `design/TECHNICAL.md`. Interfaces: none changed; only copies refreshed to what providers already publish.
- Constraints: no change to triage's own WIT or behaviour. PR body `Fixes #118`, `Fixes #119`, `Fixes #101`. Triage merges by hand.

Ruling (Deputy Paper, 2026-12-12, on BLOCKED S477): the 0.2.0 refresh of outcome 1 was impossible (providers mid-migration: the agent mock at mods:agent 0.2.0, attitudes at 0.1.0); outcome 1 became: drift, the s345 proof and their mock follow one exact, mutually compatible provider set (provider-wit.yml PIN_*), bumped explicitly; the 0.2.0 move is async-first part T.
Done 2026-12-12 (PR #121, bd9dca64 rebase; Fixes #118, #119; Refs #101, leftovers commented). Digest: upkeep: triage PRs' drift and proof checks are green again and stay so when a provider main moves; the cross-board session limit is recorded. Builder Codex (one BLOCKED, ruled), reviewer Claude: r1 0/8 approve. Polish #122. In flight 2026-12-12 20:08Z to 21:10Z.

### S485 triage upkeep: S477 and S393 polish (triage#122, triage#101)
Sketched 2026-12-13 by Deputy Rock. Upkeep lane: triage's main line (async-first T) waits on M3a, M3b, M3d and M4; no slice in flight touches triage. Builder Codex, reviewer Claude. Exempt from the size rule (upkeep).
1. Each item of triage#122 (P1.4 to P1.7) is fixed: the large-board and item-read proofs name the pin when run locally against a wrong checkout; `provider_pins.py` on a non-empty directory says so in plain words; the TECHNICAL wording is qualified; the dead code and the cron get removed or a stated reason (*polish*).
2. Each item of triage#101 (P1.1 to P1.3) is fixed, with the board read after delivery expecting `holds-up: null`, and R1.1 recorded under design/TECHNICAL.md section 7 Known limits (*polish*).
- Touches: `tests/`, `scripts/` (provider_pins.py, provider_wit.py), `.github/workflows/provider-wit.yml`, `logic/src/ranking_adapter.rs`, `design/TECHNICAL.md` (sections 5, 7 and the claims line). Interfaces: none (no change to triage's callable functions or its calls to providers).
- Constraints: the hold binds (no new work on host streams, `https-stream`, host durable requests, or timers used to poll). PR body: `Fixes #122`, `Fixes #101` only when every item is done; else `Refs` and a comment with what is left.
- spec-check: not run; TECHNICAL changes are wording and a known limit (upkeep).
Done 2026-12-13 (PR #124, c315d969 rebase; Fixes #122, #101). Digest: upkeep: triage's provider-pin proofs name the pin, path and commit when a local checkout is wrong, unreached review fakes are gone and a check proves the rest are reached. Builder Codex, reviewer Claude, 2 rounds (r1 1 blocking F1.1, r2 approve). In flight ~2 h. Leftover polish P2.1 -> #125.

### S520: triage upkeep (#125)
Upkeep lane (exempt from the size rule; a single guard of a test). Builder Codex, reviewer Claude. Sketched 2026-12-14 by Deputy Rock, without its own spec-check (upkeep only).
1. triage#125 holds: in `ac1_open_chooses_stated_priors_f_top_4` (`logic/src/ranking_adapter.rs`) the open fake returns a ranking id distinct from any literal (`ranking:7`), and the test asserts that id and the recorded call, so the mutant `choose_prior("ranking:1", "stated")` dies. The contract half stays the accepted R1.1.
- Touches: `logic/src/ranking_adapter.rs` only.
- Protects: *guard* (test strength). PR body: `Fixes #125`.
Done 2026-12-14: triage#127 merged (Fixes #125). The ac1 open test now kills the hard-coded ranking id mutant. Builder Codex, reviewer Claude, 1 round (0/1). Polish: see the S520 polish issue.

### S538: triage on watane 0.2.0, agent turns as one awaited call (async-first T)
spec-check fbf95b4b (Sonnet subagent): no FUNCTIONAL promise narrows; TECHNICAL 151-169, 198-213 and the WIT still describe the split calls, the retry pause and host 0.1.0, and this slice rewrites them.
Story AF5 (ledger verbatim): "Alice updates to the watane release that drops `watane:host@0.1.0`, and every mod of the collection still works". Demo: "`demo/up.py --check` green on the new release". T is the last mod part before watane's release R.

Initiative part: async-first / T (copied 2026-12-15 by Deputy Rock): ready once M3b2 (rating S537, PR #115) passes its contract tests; S537 is merged on rating main at 87e33810. Ledger: https://github.com/civic-tech-pioneer/watane-mods/blob/c2eab85/initiatives/async-first.md. Builds on: M3a, M3b, M3d, M4, M3a2, M3d2, M3b2 (done).
Part, verbatim: "T (new 2026-12-12): triage on 0.2.0: its calls to attitudes, rating, ranking and deliberation through C1-async, C2-async, Cr-async and C4-async; its own callable functions async; behaviour unchanged; its agent rater and comparer turns each one awaited `role-turn` call to rating and ranking (C2-async, Cr-async), the comparer naming the pair it took from `next-pairs`, in place of the split `run-role`/`complete-role` calls (changed 2026-12-13); how its own page exports drive those turns is triage's to design".
Demand D-AF5c (ledger verbatim, triage's own): "when an agent's role turn cannot start because the role's claim on that item is already held by a turn in flight, or because the participant's live-session cap is reached, the caller can tell those two apart from every other refusal, unavailability or failure, so triage can pace its batches and say which board is blocked".
Contracts (ledger verbatim; the ledger at the link above is their one home, read the rows there in full): C-host2 (watane); C1-async and its change of 2026-12-14 (attitudes); C2-async and its change of 2026-12-15 (rating); Cr-async and its change of 2026-12-14 (ranking); C4-async (deliberation). Contract tests: each provider's own suite, moved to async; triage's tests use the providers' scripted paths.

Outcomes:
1. Triage builds and installs as a `watane:host@0.2.0` mod: it imports attitudes, rating, ranking and deliberation at their 0.2.0 interfaces, its own callable functions and its `changes` subscriptions are async, and watane-dev's check admits it (F-TOP-1, F-TOP-2, F-TOP-4).
2. Alice starts the rater and the comparer on a board; each rater and each comparison is one awaited `role-turn` call (the comparer naming the pair triage took from `next-pairs`); no completion retry pause, no polling; after three minutes every item has a quadrant and a draft order, as in the FUNCTIONAL journey (F-AGT-1, F-RNK-1, F-AGT-3).
3. When a turn fails as `claim-held` the batch skips that item and goes on; when it fails as `session-limit` the batch stops and the page says which board is blocked and that Alice can start it again later; every other failure is shown as before (new id F-AGT-4, written in the first task).
4. Everything else a person sees and does on the triage page behaves as on main.

Touches: wit/, logic/, ui-src/ (and ui/), tests/, design/FUNCTIONAL.md (new F-AGT-4 only), design/TECHNICAL.md (role turns, pending state, host version, known limit 209-213), .github/workflows (provider pins).
Constraints: first task, the spec: FUNCTIONAL gains F-AGT-4 in outcome 3's words; TECHNICAL drops the split calls, the retry pause and the pending-per-board browser storage, says the host is 0.2.0, and records the drop below. No shim to 0.1.0 providers (ledger decision). Rating S537 (PR #115) is on rating main at 87e33810: build against its `role-turn` failure; edit no rating file. Its review changed no rating file. Deputy compares: none (no design for the triage page change).
- Done 2026-12-15 (PR #133, squash-merged by hand by Deputy Rock; builder Codex, reviewer Claude, 3 rounds: r1 2/8, r2 1/4, r3 0/2; user-sim REJECTED once on accepted R3.1). Triage runs on watane 0.2.0: its calls to attitudes, rating, ranking and deliberation are async, each agent turn is one awaited call, and a batch names a held item or the session limit instead of failing.

### S547: triage upkeep (#138, S538 polish)
Upkeep lane. Sketched 2026-12-15 by Deputy Paper, without a spec-check (upkeep: each item is its issue's own check). Builder Codex, reviewer Claude.
1. Core first: #138 (a state commit conflict is named apart from state_unavailable; closes known limit R3.1). A turn that writes state must commit before any awaited call to another mod (watane host 6.6: commit at return, `state.commit`); check triage's own awaited paths against that while there.
2. Then #137, #135, #134, #136, #128 where cheap.
- Touches: triage `logic/`, `ui-src/`, its tests, `design/TECHNICAL.md` (R3.1 line). Interfaces: none changed.
- Protects: core (#138), else polish.
- PR body: `Fixes #<n>` for each issue fixed, `Refs #<n>` for one fixed in part.
- Done 2026-12-15 (PR #141, rebase d3c0629e; builder Codex, reviewer Claude, 1 round: r1 0/7; adversary not run (no boundaries), user-sim REJECTED 1 = ranking#131, fixed by ranking S544 the same hour; about 1.5 h from PR to merge). Digest: triage's own board commit conflict retries and finishes; batch runs keep their completed count on a session limit; refreshes queue. Accepted A1.1 (until triage pins ranking with S544) and A1.2; leftovers #142.

### S552: triage upkeep (#142, S547 leftovers)
Upkeep lane. Sketched 2026-12-15 by Deputy Rock, without a spec-check (upkeep: each item is its issue's own check). Builder Codex, reviewer Claude.
1. Core first: move triage's ranking pin (the provider set in `.github/workflows/provider-wit.yml` and `scripts/provider_pins.py`) to a ranking commit that carries S544 (ranking#134, merge 3f13e422, which fixes ranking#131); refresh `wit/deps/` if the copies drift. Then re-run the two-tab import story the S547 user-sim rejected: two pages continue the same import at once, and neither keeps `state key "ranking-index" changed` until reload. Record what still holds in `design/TECHNICAL.md` 7 (A1.1 ends with the pin; A1.2 stays: a retried import step can leave an orphan attitudes subject).
2. Then P1.2 (a mount-time `conflict` host error reaches the person in plain words, can be tried again, and a later refresh clears it; the review holds a red test), P1.3, P1.4, P1.5, P1.7 where cheap.
- Touches: triage `.github/workflows/provider-wit.yml`, `scripts/`, `wit/deps/`, `ui-src/`, `logic/`, its tests, `design/TECHNICAL.md` (section 7). Interfaces: none changed.
- Protects: core (the pin and the two-tab story), else polish.
- PR body: `Fixes #142` if all of it is done, else `Refs #142`.
- Done 2026-12-16 (PR #144, rebase c9c3cfbb; builder Codex, reviewer Claude, 2 rounds: r1 1/4, r2 0/2; adversary not run (no boundaries), user-sim ACCEPTED at r2 with two and three tabs; ~3.5 h in flight). A busy board read on the page now offers "Try loading board again" and clears itself on the next refresh; ranking pinned at S544 (3f13e422) so concurrent imports and reads finish. Refs #142 (P1.6 left). Leftovers: #145 (polish), ranking#138 (slow imports on built-up data, unverified).

### S566: triage upkeep: pin ranking with S544 and S559 (#142, #145)
Upkeep lane. Sketched 2026-12-16 by Deputy Rock, without a spec-check (upkeep: each item is its issue's own check). Builder Codex, reviewer Claude.
1. Core first (#142): move `PIN_RANKING` (and every other place that pins ranking) from 3f13e422 to ranking 2bada6a0, which carries ranking S544 (#131 fixed) and S559 (no order-changed flood on a built-up stack; interfaces unchanged). Re-run the two-tab import story the S547 user-sim rejected: two pages continue one import, and neither keeps `state key "ranking-index" changed` until reload. Then update `design/TECHNICAL.md` 7, "Two pages that continue the same import at once", to what holds now (A1.1 gone if the story passes; A1.2, an orphan attitudes subject after a retried step, stays recorded).
2. Then #145: P2.1 (the red test for the `!!boardId()` guard), P2.2 (a neutral label such as "Refresh board", or a short loading state). #142 P1.6 only if cheap.
- Touches: triage `.github/workflows/` (the pin), `ui-src/src/App.tsx` and its tests, `tests/`, `design/TECHNICAL.md` section 7. Interfaces: none changed (C-ranking as at 2bada6a0).
- Protects: core (#142 pin and story), else polish.
- PR body: `Fixes #<n>` for each issue fixed, `Refs #<n>` for one fixed in part (comment the parts still open on the issue).
- Done 2026-12-16 (PR #147, rebase ec7c1981; builder Codex, reviewer Claude, 1 round: r1 0/3; adversary not run (no boundaries), user-sim ACCEPTED r1). Digest: two tabs can continue imports into one board and both reach the full board without a reload (ranking pinned at 2bada6a0, S544+S559); a board conflict offers 'Refresh board'. Fixes #142 #145; polish #148.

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
- Done 2026-12-20 (triage#152, 86f51851): triage keeps board state per board and batches imports, so a page import stays under the 60 s stack ceiling after 16 populated spaces (growth left is attitudes#199). Builder Codex, reviewer Claude, 1 review round (0/5) after a CI round. Accepted R1.1-R1.3 (#156). Polish/core #153-#156. ~40 h in flight.

### S606: a board from watane's target work, placed by agents while the page is open
Main line. Sketched 2026-12-20 by Deputy Scissors, without a separate spec-check: the human agreed this part's requirements in the ledger (2026-12-18); the slice writes them into design/FUNCTIONAL.md as worded below (Deputy decisions). Builder Codex, reviewer Claude.
Initiative part: dogfood-triage / T1 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), line DT1): done. Ledger verbatim: "T1: a board from a file of watane's target work. A small export script outside the shipped mod writes the main-line items of watane's `factory/PLAN.md` (each with a link to its line) and the open issues not labelled upkeep (title, body, labels, web link); upkeep issues are left out (the human, 2026-12-18 20:59) as a file triage reads, bodies bounded and escaped so they cannot split into extra items; an entry's own web link becomes its item's link; a batch that runs until every item is placed (rated and in its comparisons) while the page stays open. Requirements: F-ITM-1 (changed), new ones for the export and the run-until-placed batch". Story DT1: "Merlijn exports watane's target work (the main-line items of its `factory/PLAN.md` and the open issues not labelled upkeep; 7 today of 132) to a file, makes a triage board from it, and the rater and comparer agents on his plan place every item in a draft order". Demo: triage's page. Builds on: none. Contracts: none new (C2, C3 unchanged).

Requirements the slice writes into design/FUNCTIONAL.md, 2.1 and 2.4 (wording may be tightened, not changed in meaning):
- F-ITM-1 (changed, add): "When an entry carries its own web link, that link is its item's link."
- F-ITM-4: "A small export, kept outside the shipped mod, writes a project's target work to a file triage reads: the main-line items of its factory/PLAN.md, each linking to its line, and its open issues not labelled upkeep, with title, body, labels and web link. Upkeep issues are left out."
- F-ITM-5: "An entry's body is bounded and escaped, so no body splits into extra items or changes another item."
- F-AGT-5: "While the page stays open, the person can run the agents until every item is placed: rated, and in its comparisons."

Outcomes:
1. Merlijn runs the export against civic-tech-pioneer/watane (its `factory/PLAN.md` on main and its open issues) and gets one file: every main-line plan item with a link to its line, every open issue not labelled `upkeep` with title, body, labels and web link, and no upkeep issue (F-ITM-4).
2. He makes a board from that file on triage's page: one item per entry, each item's link is the entry's own web link, and an issue body holding markdown headings, list markers, the file's separators or 20,000 characters still makes exactly one item with a bounded body (F-ITM-1, F-ITM-5).
3. With the rater and comparer roles on his plan, he starts the agents once and leaves the page open: the batch keeps going until every item is rated and in its comparisons, shows its progress, and ends saying every item is placed; the order then lists no item as not placed (F-AGT-5, F-RNK-2, F-AGT-4 skips still hold).
4. A kept regression runs the export on a fixture repository (plan items, upkeep and non-upkeep issues, hostile bodies) and checks the file and the board made from it, with no network.

Touches: triage `scripts/` (the export, not shipped in the mod), the source parser in the logic, the page's batch (`ui/` or wherever the batch runs), `tests/`, `design/FUNCTIONAL.md`, `design/TECHNICAL.md`.
Constraints: the export reads GitHub with `gh` and the file system, never writes to the repository (F-ITM-3). No new page element beyond the batch's existing progress line and its end message: Design: the page as on main (`factory/screens/`), deputy compares. Edit no provider file. A provider bug goes to that project as an issue, and the slice reports it.
Digest: Merlijn exports watane's target work (main-line plan items, open non-upkeep issues) to a file, makes a triage board from it, and runs the rater and comparer agents until every item is placed, with the page open. Builder Codex, reviewer Claude; r1 3/7, r2 0/7 approve. Merged f9c73b42 2026-12-20, about 4 h in flight. Accepted R1.2, R1.3, R2.1 (#168); polish #162-#167.

### S607 (spike): where does a built-up import still grow with spaces?
Spike, main line. Sketched 2026-12-20 by Deputy Scissors. Builder Claude; no review round (a spike): the deputy reads the write-up and closes the PR.
Initiative part: collective-stack / P34 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/collective-stack.md), line P34). Ledger verbatim: "P34: find where a 30-item import on a built-up app still grows with the number of spaces (CI after S597: 3.9 s fresh, 22.8 s after 16 spaces, 17.9 s of it in `open-board`), per provider call, on the S597 slow proof; report the call and project that grows, as a demand for the next part. A probe: no fix, no contract change". Story ST14: "Alice imports a 30-item backlog into triage on an app she has used for weeks (16 or more spaces with boards and imports), and it finishes about as fast as on a fresh app: work in her other spaces does not slow it". Builds on P29 (S597, done).

Question: which calls under triage's `open-board` (attitudes declare and subject writes, rating and ranking open and writes, `changed` handling in rating, ranking and deliberation, triage's own state) take longer after 16 populated spaces than fresh, and by how much each?
Options it may find: a provider call that still walks every space (a demand on that provider), attitudes' write cost per space (P30's promise not held), host or store cost that grows with data (a watane demand), or triage's own state.
Answer that settles it: on the S597 slow proof (`tests/regress_S597_import_slope.py`, the `proof` job), a table of time per call fresh vs built-up (at least 4 and 16 spaces), naming the calls whose time grows with the number of spaces and the project that owns each, with the evidence (timings, traces, file:line) and a recommendation for the next part.

Outcome: a write-up in the PR body; throwaway instrumentation on `slice/S607` only, never merged. Touches: nothing on main.
Constraints: change no provider repository; edit nothing outside the spike branch; the CI `proof` job may be run on the branch for the numbers.
Spike closed (triage#161, branch kept): its answer became collective-stack P35 (attitudes) and P36 (rating, S609).

### S610: an agent reads a board's order through one call
Main line. Sketched 2026-12-20 by Deputy Rock, without a separate spec-check: the human agreed this part in the ledger (2026-12-18); the slice writes its requirement into design/FUNCTIONAL.md as worded below. Smaller than a whole capability on purpose: DT5 (the deputy reads the board) and DT7 (needs T1 to T5) wait on it for Wed 23. Builder Codex, reviewer Claude.
Initiative part: dogfood-triage / T5 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), line DT5). Ledger verbatim: "T5: one read call that returns a board's current order (items, links, places, sureness) under its default lens, callable by a toolset agent". Story DT5: the deputy reads the board through the toolset and sketches from its top. Builds on: T1 (S606, merged). Contracts: none new; it is triage's own export, listed in its WIT world and design/TECHNICAL.md 1.

Requirement the slice writes into design/FUNCTIONAL.md, beside F-OUT-1 (F-OUT-2 is taken by the ledger's T7b):
- F-OUT-3: "A caller the person allowed, a toolset agent included, can read a board's current order in one call: each active item's title, link, place and sureness, under the board's default lens. Reading changes nothing."

Outcomes:
1. On the served stack, a toolset agent with a token the person granted calls the read on a board made from watane's target work and gets every active item, in the order the page shows under the board's lens, with title, link, place and sureness (F-OUT-3).
2. A caller without the person's grant for that board's space gets a refusal and no item; the read changes nothing in the board, ranking or rating (F-OUT-3).
3. A kept regression checks outcomes 1 and 2 on the served stack, and the order it returns matches "Copy linked order" for the same board (F-OUT-1, F-OUT-3).

Touches: triage `logic/` (the export), its `wit/`, `tests/`, `design/FUNCTIONAL.md`, `design/TECHNICAL.md` (sections 1 and 9). No page change.
Constraints: read only. It reads through the same ranking and rating calls the page uses, adds no state, and returns no body text beyond what the page shows. A security boundary (TECHNICAL 9, caller grants): the adversary runs. Edit no provider file; a provider bug goes to that project as an issue.
- Done 2026-12-20 (triage#170, 99de87fc): an agent with the toolset reads a board's order, titles, links and sureness through one `read-order` call, refused when rating or ranking lack the grant (F-OUT-3). Builder Codex, reviewer Claude, 2 rounds (r1 1/8, r2 0/2). Accepted R1.1-R1.3. Polish #171, #172.

### S616: an agent proposes new work onto the board, and only what the person accepts joins the order — done
Main line. Sketched 2026-12-21 by Deputy Paper, no separate spec-check: the requirement is new (no F-ITM line covers proposing); the slice writes F-ITM-6 from the ledger line the human agreed on 2026-12-18, as S606 did for T1 (rung 1). Builder Codex, reviewer Claude. The adversary runs (an agent writes new subjects and drafts in the person's name).
Initiative part: dogfood-triage / T2 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), line DT2). Ledger verbatim: "T2: an agent proposes new work items onto the board; each is a new subject with a draft in Merlijn's name that he accepts or drops (on Attitudes, linked from the board); only accepted ones join the order; nothing is written to the source. Route (a role turn through attitudes, or one AGT-F-58 text turn with triage as the client) is triage's design". Builds on: T1 (S606), attitudes drafts (C-propose, built), AGT-F-58 (built).

Outcomes:
1. From the board, the person asks an agent to propose new work items; each proposal becomes a new board subject with a draft in the person's name, never an item in the order until accepted (F-ITM-6, written by this slice).
2. The board lists the proposals apart from the order, each linking to Attitudes where the person accepts or drops it; an accepted one joins the order and is rated and compared like any item; a dropped one leaves no trace in the order.
3. Nothing is written to the source; a reload of the source neither removes nor duplicates an accepted proposal (F-ITM-2, F-ITM-3).
4. A proposal's title and body are bounded and escaped like an imported entry (F-ITM-5); an agent cannot make an item enter the order, change another item, or confirm its own draft.
5. A kept served regression in `proof` runs outcomes 1 to 4 with the mock harness (no real Claude).

Touches: triage `logic/` (proposer turn, proposal subjects, order filter), `ui-src/`/`ui/` (a proposals list on the board), `tests/`, `design/FUNCTIONAL.md` (F-ITM-6), `design/TECHNICAL.md`. Interfaces: none new; uses attitudes C-propose and agentic-harness AGT-F-58 as built; the route between them is triage's design, recorded in TECHNICAL.
Design: the proposals list follows the S606 board page (factory/screens/S345); the deputy compares the board at 375 and 1280 px against main.
Constraints: no real Claude or key in any cloud test; an attitudes or agentic-harness bug goes to that project as an issue; nothing written to the source.
- Done 2026-12-21 (PR #179, rebase b8683913; builder Codex, reviewer Claude; 3 rounds: r1 4/8, r2 2/4 stalled (narrowed: grant checked before the turn), r3 0/4; adversary BREACHED r1 (2), r2 (1, R2.1 accepted), r3 (1, R3.1 accepted); user-sim ACCEPTED r3; ~5 h from PR to merge). Digest: from the board the person asks an agent for new work; each proposal is a draft in their name, listed apart from the order and decided in Attitudes; only accepted ones join the order. Upkeep: #180 (record R3.1), #181-#184 polish; attitudes#229, #230.

### S618: the person corrects the agents' board order: drag, pin, score (Initiative part: dogfood-triage / T3) — done
Main line (dogfood-triage DT3, rank 4; the first triage session is Wed 2026-12-23). Sketched 2026-12-21 ~11:15 UTC by Deputy Scissors. Builder Codex, reviewer Claude. No separate spec-check: the slice rewrites F-AGT-2 from the ledger line agreed 2026-12-18 (round 1, ranking and triage), as S606 and S616 wrote theirs (rung 1). The adversary runs (TECHNICAL 9: a statement in the person's name).
Initiative part: dogfood-triage / T3 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), line DT3 T3). Ledger verbatim: "T3: a drag on the board states the two relations with its new neighbours in ranking, a pin states a pin, a score states a rating, all for the person; people-first becomes a board's default lens (F-AGT-2 rewritten); the disagreement questions in the board's worklist". Builds on T1 (S606), K1a (ranking S599), R1 (rating S600), A1 (attitudes S602): all merged. Contracts C-pf-rank (ranking), C-pf-rate (rating) and C-pf-lens (attitudes) as in the ledger, verbatim there; triage is their consumer.

Outcomes:
1. On the board the person moves an item to a new place (drag at 1280 px; a keyboard and a move-up/move-down control at 375 px); triage states the two relations with its new neighbours in ranking for the person, and the order under the people-first lens keeps them while comparers work (C-pf-rank; F-AGT-2 as rewritten).
2. The person pins an item: it stands first under people first, an item added later lands below it, and unpinning returns it to the agents' place (C-pf-rank).
3. The person scores an item on a dimension; under people first that cell's score is theirs, not the agents' (C-pf-rate).
4. People first is a new board's default lens, offered through the shared kit's lens switch beside people, agents and both (F-AGT-2, C-pf-lens); the board keeps its existing worklist, including rating's disagreements (F-AGT-3).
5. Until C-pf-self lands (attitudes A2, ranking K1c, rating R1b, triage T3b), each drag, pin and score is a draft in the person's name, confirmed in Attitudes like a proposal (F-TOP-4), and counts once confirmed; the board says so where the person acts. A kept served regression runs outcomes 1 to 4 on the pinned providers with the mock harness.

Touches: triage `logic/` (statements to ranking and rating, default lens), `ui-src/`/`ui/` (order rows: move, pin, score; lens switch), `tests/`, `design/FUNCTIONAL.md` (F-AGT-2), `design/TECHNICAL.md`, provider pins (rating `mods:rating@0.3.0`, re-pinned here per rating's S600 decision; ranking main with S599/S605/S617).
Interfaces: none new; consumes C-pf-rank, C-pf-rate, C-pf-lens as built.
Design: no new layout. The board as built (factory/screens/S345, the S606 board and S616 proposals card), ranking's own page for how a move and a pin look (ranking screenshots/S301-ladder-*.png and the S605 pin mark), and the attitudes ui-kit (copied, kit-sync). Each order row gains a move handle and a pin control in the kit's style; a score uses rating's cell control if the kit has one. deputy compares at 375 and 1280 px, light and dark, against main.
Constraints: fakes only (no real Claude, Jev or key); no ranking, rating or attitudes file edited (a gap there is BLOCKED with the exact call missing); nothing written to the source.
Merged 2026-12-21 ~20:55 UTC PR #186 (ef82deb7). Builder Codex, reviewer Claude; r1 2/8, r2 2/5, r3 1/5 (stalled, narrowed), r4 0/5 approve. BLOCKED once (ranking S617 refuses a mod's self read); the human dropped the review questions (D002). Polish -> #188; follow-ups #187 (caller checks), #189 (taker), ranking#169 (pin flag).

### S620: the board weighs effort against value (Initiative part: dogfood-triage / T6, done)
Main line (dogfood-triage DT6, rank 6; the first triage session is Wed 2026-12-23, and its board is made after T6 merges). Sketched 2026-12-21 ~21:30 UTC by Deputy Paper. Builder Codex, reviewer Claude. No separate spec-check: the slice extends F-RAT-1 and F-RAT-2 from the ledger line agreed 2026-12-19 (triage and rating, round 1), as S606, S616 and S618 wrote theirs (rung 1). No security boundary touched: no adversary.
Initiative part: dogfood-triage / T6 ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), line DT6 T6). Ledger verbatim: "T6: a new board keeps rating's Eisenhower preset (importance and urgency, VALUE) and adds effort (COST, weight 1) as a default dimension, so its score is value ÷ effort and the quadrant still shows; an effort judge by default; the score-to-prior bridge carries that score on a scale that keeps value = effort mid-way (triage's arithmetic, TECHNICAL 2); run-until-placed counts all three dimensions; existing boards keep their dimensions, no migration. F-RAT-1 and F-RAT-2 extended (effort and score shown beside the quadrant). VISION unchanged: Success 1 (\"a place on importance and urgency\") still holds". Builds on T1 to T5 (all merged: S606, S616, S618, S613, S610) and rating as built. Story DT6: "the board rates importance, urgency and effort (agents' baseline, his rating overrides) and its order follows value (importance and urgency) against effort".
Contract C-val-eff (rating provides, triage consumes), verbatim from the ledger: "As built, restated for DT6: a caller that opens a scale with its own dimensions and no preset gets exactly those dimensions; with one VALUE and one COST dimension an entry's score is its value mean divided by its cost mean under the lens; a score is missing when either side is unrated, and the result names the missing side; a judge role on the COST dimension rates it as an assessment; under the people-first lens (C-pf-rate) a person's current rating on either cell replaces the agents' there; the quadrant reads importance and urgency only." Contract tests: "rating's math unit tests (value ÷ cost, missing side), the C-pf-rate suite; triage adds a consumer contract test that opens an Eisenhower scale with effort added and reads score and quadrant (its first task checks that rating keeps the quadrant with a COST dimension added; if not, that is a demand on rating)".

Outcomes:
1. A new board rates its items on importance, urgency and effort; an effort judge runs by default beside the importance and urgency judges, and "Run until placed" waits for all three (F-RAT-1 extended).
2. Each item shows its quadrant (from importance and urgency only), its effort and its score (value ÷ effort) side by side; an item with value but no effort shows which side is missing (F-RAT-2 extended).
3. The order follows the new score: the score-to-prior bridge maps value ÷ effort so that value = effort sits mid-way, and an item of high value and low effort moves above one of equal value and high effort (F-RNK-1).
4. The person's own effort rating replaces the agents' on that cell under people first, and the score and order follow it (C-pf-rate, as built in S618).
5. A board made before this slice keeps its dimensions and its scores, with no migration; a kept served regression runs outcomes 1 to 4 with the mock harness.

Touches: triage `logic/` (board creation's scale, effort judge, bridge arithmetic, run-until-placed), `ui-src/`/`ui/` (effort and score beside the quadrant), `tests/`, `design/FUNCTIONAL.md` (F-RAT-1, F-RAT-2), `design/TECHNICAL.md` (section 2 arithmetic).
Interfaces: none new; consumes C-val-eff as built (rating `mods:rating@0.3.0` as pinned by S618).
Design: no new layout. The board as built (factory/screens/S345, the S618 order rows) and the attitudes ui-kit (copied, kit-sync); effort and score sit beside the quadrant in the row's existing badge style, the same at 375 and 1280 px. deputy compares at 375 and 1280 px, light and dark, against main.
Constraints: fakes only (no real Claude, Jev or key); no rating, ranking or attitudes file edited (a gap there, such as the quadrant lost with a COST dimension, is BLOCKED with the exact call missing); nothing written to the source; existing boards untouched.

Digest: a new board rates effort beside importance and urgency (an effort judge by default), shows effort and value ÷ effort beside the quadrant, and orders by that score; old boards unchanged. Builder Codex, reviewer Claude; 1 round (r1 approve 0/5). Merged 2026-12-22 (7604a031), ~3 h in flight.

### S621: the person adds an item on the board and sees every item in one overview (Initiative part: dogfood-triage / T7a and T7b, done)
Main line (dogfood-triage DT7, rank 7; the first triage session is Wed 2026-12-23). Sketched 2026-12-22 ~01:15 UTC by Deputy Paper. Builder Codex, reviewer Claude. T7a and T7b are one story (DT7) and one capability, so one slice. No separate spec-check: the slice writes its requirements from the ledger lines agreed 2026-12-19 (triage round 1), as S606, S616, S618 and S620 did (rung 1). The ledger names T7a's requirement "New F-ITM-4", but F-ITM-4 is taken (the export): it becomes F-ITM-7. No security boundary touched (TECHNICAL 9 unchanged; an item made on the board is the person's own page action, never written to the source): no adversary, unless the foreman's diff reaches section 9.
Initiative part: dogfood-triage / T7a and T7b ([ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md), lines DT7 T7a, T7b). Ledger verbatim: "T7a: the person adds an item on the board in one step (a title, optionally a body and link); it is marked as made on the board, exists only on the board, is never written to the source, survives a reload of the source, and is listed by the board read (C-board-read). New F-ITM-4; F-ITM-2 says \"items from the source\"" and "T7b: one overview of every active item with place, sureness, quadrant, effort and score under the board's lens; a status column reserved for DT8. New F-OUT-2". Story DT7 (narrowed): "Merlijn adds an item in one step on the board; one overview shows every item with its place, sureness, value, effort and score (a status column once DT8 brings one). \"Start work\" moves to DT8". Builds on T1, T5, T6 (all merged: S606, S610, S620).
Contract C-board-read (triage provides, the deputy consumes), verbatim from the ledger: "A toolset agent reads a board's current order under its default lens: each item's title, link, place and whether its place is sure." Contract test: "triage: a new contract test of the read call" (extended here: an item made on the board is listed).

Outcomes:
1. On the board the person adds an item in one step: a title, optionally a body and a link. It joins the order like any item (raters and comparers place it) and is marked as made on the board (F-ITM-7, new).
2. An item made on the board is never written to the source, survives a reload of the source (not marked gone), and the source file is byte-for-byte unchanged (F-ITM-2 reworded to "items from the source", F-ITM-3, F-ITM-7).
3. The board read lists an item made on the board with its title, link, place and sureness (F-OUT-3, C-board-read).
4. One overview shows every active item with its place, sureness, quadrant, effort and score under the board's lens; a board without effort shows its own columns; no status column yet (F-OUT-2, new).
5. A kept served regression runs outcomes 1 to 4 with the mock harness; a board made before this slice opens unchanged.

Touches: triage `logic/` (board-made items in board state, reload, board read), `ui-src/`/`ui/` (add-item control, overview), `tests/`, `design/FUNCTIONAL.md` (F-ITM-2, F-ITM-7, F-OUT-2), `design/TECHNICAL.md` (sections 4 and 5).
Interfaces: C-board-read gains no field (an item made on the board is an ordinary entry); triage's page api may grow.
Design: no new page. The add-item control follows the S616 proposals card and the kit's inputs and buttons; the overview is one table in the kit's style with the S620 pills (quadrant, effort, value ÷ effort) as columns, scrolling sideways at 375 px rather than wrapping. References: factory/screens/S345, the S618 order rows, the S620 effort pills, the attitudes ui-kit (copied, kit-sync). deputy compares at 375 and 1280 px, light and dark, against main.
Constraints: fakes only (no real Claude, Jev or key); no rating, ranking or attitudes file edited; nothing written to the source; no "start work" or status (DT8).
- Done 2026-12-22 (PR #194, rebase e63f1d25; builder Codex, reviewer Claude; 3 rounds: r1 0/8, r2 0/6, r3 0/4; user-sim REJECTED 1, 2 and 1, the last graded polish; adversary HELD).
Digest: Merlijn adds an item on the board in one step, it stays when the source is reloaded, and one overview shows every item with its place, sureness, quadrant, effort and score. deputy compares done on the built page at 1280 light and 375 dark with made-up data.
Suite: default about 52 s; real-program proofs 12 to 22 min in four parallel jobs (was 54 min in one). About 17 h in flight, 10 of them waiting on the deputy.

### S623: refused adds finish by themselves, and only the page changes a board's items (upkeep) — done
Upkeep (core). Sketched 2026-12-22 by Deputy Scissors, without a spec-check (each item is its issue's own check). Builder Codex, reviewer Claude. The adversary runs: outcome 2 changes who may call (design/TECHNICAL.md 9). The one upkeep slice after the main-line slices S616, S618, S620 and S621.

Outcomes, each the check of its issue:
1. #196: after a refused add, once access is back and the person returns to the page, the item joins the board without another click and the notice goes only then (F-ITM-7); `continue-import` never saves an older board over what the import just saved; one helper with a unit test holds the "is this item on the board" check.
2. #187: `reload`, `open-board` on an existing board, and `continue-import` answer only triage's own page, as `rate`, `pin` and `move-item` do; another mod is refused and nothing changes. TECHNICAL 4 and 9 say so.
3. #189: what TECHNICAL 3 says about close pairs is what the pinned ranking does. Correct the text; change the reading only if a call that counts the person's comparisons already exists. The board still shows no ranking review questions (the human, 2026-12-21).
4. #155, #153, #180: the board index keeps its header in step with the board; the change handlers' filters have negative tests; the accepted risk of S616 R3.1 is recorded in TECHNICAL 9.5.
5. #158: the real-program proofs do not run on a pull request that changes only `factory/`; they still run on every other pull request and on main.
6. #197: the "Added" status clears on a board switch and when the title is edited; the text about limits names the limits the logic checks.

- Touches: `logic/src/`, `ui-src/`, `ui/`, `tests/`, `.github/workflows/s355-proof.yml`, `design/TECHNICAL.md`.
- Constraints: a board made before this slice opens unchanged, with the same id. No provider pin moves (collective-stack P38 moves them next). Design: no new element; only when the existing notice and status show or clear. Leaves out #177 (the board id collision needs a migration of its own).
- Done 2026-12-22 (PR #199, rebase b828209f; builder Codex, reviewer Claude; 3 rounds: r1 3/9, r2 1/8, r3 0/4). Closed #153 #155 #158 #180 #187 #189 #196 #197. Leftovers: #200 #201 #202.
Digest: an add that was refused joins the board by itself when Merlijn comes back after granting access, a refused import finishes by itself, his first click on return counts, and no other mod can reload a board, open one or add a dimension.

### S624: an import on a built-up app is measured again, on the fixed stack (Initiative part: collective-stack / P38) — done
Main line (story ST14, rank 8). Sketched 2026-12-22 by Deputy Scissors. Builder Codex, reviewer Claude. No spec-check (it changes one measured line of TECHNICAL 6). The adversary does not run unless the diff touches a file design/TECHNICAL.md 9 names.
[Ledger](https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/collective-stack.md), part P38, verbatim: "re-run the ST14 demo and the S597 slow proof once P35 and P36 merge (re-pin providers); the story is done when the built-up import is near the fresh time, else what remains goes back here". Builds on P35 (attitudes S622, done) and P36 (rating S609, done and already pinned).
Story and demo: Alice imports a 30-item backlog into triage on an app she has used for weeks (16 or more spaces with boards and imports), and it finishes about as fast as on a fresh app.
Before: CI measured 3.9 s fresh and 22.8 s after 16 spaces (S597).

Outcomes:
1. triage's gate, drift check and proofs run on watane 0.2.0 (`v0.2.0` if that release is public when the slice starts, else `v0.2.0-rc.3`, and the PR says which) with attitudes pinned at 757655e23fa28abe6fc40c56eb0556e10056e652; the WIT copies under `wit/deps/` match the pins. Attitudes needs watane 0.2.0-rc.3 or later. The other provider pins move only if this one needs it.
2. The S597 slow proof runs on CI on that set, and the PR gives both times (fresh, after 16 spaces) from three CI runs of that one job, with the seconds spent in `open-board`.
3. The kept proof guards the result: if the built-up import takes at most 1.5 times the fresh one in all three runs, it asserts at most 2 times the fresh time in place of the 60 s ceiling. If not, the ceiling drops to twice the slowest measured time, and the PR names the provider calls whose cost still grows, measured the way the S607 write-up did (triage#161), with no fix.
4. TECHNICAL 6 states the new numbers, the watane version they were measured on, and what still grows; it no longer cites attitudes#199 as open.
5. Every other proof and a board kept from before this slice still pass on the new set.

- Touches: `.github/workflows/`, `wit/deps/`, `tests/regress_S597_import_slope.py`, `design/TECHNICAL.md` 6, and test fixtures that name a pinned version. No product code unless the 0.2.0 move needs it; if it needs more than a few lines, stop and report BLOCKED with the evidence.
- Constraints: fakes only (no real Claude, Jev or key). On `v0.2.0-rc.3` a large host read is still slow (the fix, watane S612, is only in `v0.2.0`): say so beside the numbers.
- Done 2026-12-23 (PR #204, rebase 33e20b52; builder Codex, reviewer Claude; 1 round: r1 0/3; adversary and user-sim not run). On watane 0.2.0-rc.3 three CI runs gave 1.86, 2.89 and 2.81 times the fresh import, so ST14 stays open. Rest: #205.
Digest: importing a 30-item plan into a well-used app takes 5 to 8 seconds, down from 22.8, and a test fails if it goes over 16.5.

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
- Done 2026-12-23 (PR #208, rebase f276311e; builder Codex, reviewer Claude; 1 round: r1 0/5; adversary and user-sim not run). Three CI runs: 1.44, 1.42 and 1.73 times the fresh import. The first Codex task hung on an interaction the command line cannot show; a second one finished. Polish and rest: #205.
Digest: importing a 30-item plan into a well-used app now takes 1 to 2.4 seconds, down from 5 to 8, and a test fails if it goes over 4.7.

### S629: what a person does on the board counts at once, and so do the values triage carries (Initiative part: dogfood-triage / T10, done)
Main line (story DT3, its last part). Sketched 2026-12-26 by Deputy Scissors. Builder Codex, reviewer Claude. The adversary runs: it changes who states what (design/TECHNICAL.md 9). No spec-check of its own: a consult read the owning sections; what it found is under outcome 7.
Ledger: https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md. Part T10; builds on ranking K3 (S627, ranking#173) and rating R4 (S628, rating#151).
Story and demo: Merlijn drags two items, pins one and scores a cell on triage's board. The order changes at once and stays, with nothing to confirm on Attitudes; a rating's score and a deliberation's answer move the order as triage's own values, and he can see where each came from.
Contract C-rank-state (provider ranking), verbatim: "Another mod states, replaces and retracts a preference, tier, prior or pin through ranking's interface as the person's or as an agent's, as it says; it counts at once and names that mod. A prior needs the creator's consent. Under people first the creator's own prior on an entry counts instead of an agent's. A person's coding agent through the toolset still drafts. Existing draft calls keep working."
Contract C-rate-state (provider rating), verbatim: "Another mod states and replaces a rating through rating's interface as the person's or as an agent's, as it says; it counts at once and names that mod. An agent's assessment counts only on a dimension the creator gave that voice to judge, and the creator can give it. A person's coding agent through the toolset still drafts. Shared spaces: F-SHA-2. (Retract narrowed out: F-RAT-6, and no story needs it.)"

Outcomes:
1. On the board a drag, a keyboard move, a pin or unpin, a comparison and a score each count at once as the person's; the order on screen shows it after one refresh, with no visit to Attitudes. Only a call from triage's own page states as the person: a toolset agent, another mod, a timer, an import and an agent's turn never do (F-AGT-2).
2. The score-to-prior and answer-to-"holds up" values are stated in triage's own agent voice and count at once. Each names its source, is replaced when its source moves, and a prior is retracted when its item has no score any more. They never read as the person's, under people only they do not count, and what the person states on the same item wins (F-TOP-4, F-AGT-2).
3. "holds up" counts because triage, which opened the scale, gives its own voice that one dimension to judge, on new boards and once on boards that exist. It gives itself no other dimension (F-TOP-2, F-TOP-4).
4. A board made by the current release keeps its order's items, scores, pins and questions, and gets triage's current values stated once, also where the value did not change since its last draft; a second open writes nothing. Values of triage that the person confirmed before stay the person's and still win. The board says how many there are, with one button, "Use triage's current values", that takes back those priors as the person; for "holds up" it links to Attitudes. Nothing is taken back without that press. Tested from a stored board written by origin/main's code (F-TOP-4, F-AGT-2).
5. When ranking or rating may not state as the person yet, the action stores nothing and is never turned into a draft; the board keeps the order, says which of the two is not allowed, and links to it on Attitudes. Triage's own values still count then, since they need no such consent. Drafts left from before stay pending on Attitudes; the board says so in one line while there are any (F-AGT-2, F-TOP-4).
6. The board and `inspect-ratings` mark a carried value as triage's, with its source, and the person can open that source (F-TOP-4).
7. design/TECHNICAL.md says what the code does; today sections 2, 6, 7 and 9 still say triage cannot state in its own voice, that both bridges draft, that an unconfirmed draft stays outside the order, and that board actions are drafts. Section 9 gains what is not protected: ranking and rating trust triage that the person acted (F-AGT-2, F-TOP-4).

- Rulings: the lens each bridge reads stays as it is. Proposals (F-ITM-6) stay drafts that the person confirms: they are not in this slice. The people-first default and F-AGT-3's worklist stay.
- Design (`deputy compares`; the board as built, its kit and tokens, no new layout). Who: a person ordering work who wants each move to stick. After an action a short notice at that row: "Counted."; no text tells them to confirm. Lines that say drafts or confirm go, except on Proposals. When not allowed: "Ranking can't state as you yet. Allow it on Attitudes, then try again." (or "Rating"), at the row, with the link. A carried value reads "from triage: rating score" or "from triage: deliberation". Focus stays on the moved row. Works at 375 px and by keyboard.
- Touches: `logic/src/` (`lib.rs`, `ranking_adapter.rs`, `deliberation_adapter.rs`), `wit/`, `ui-src/`, `ui/`, `tests/`, `design/TECHNICAL.md`, `.github/workflows/`, `check.sh`.
- Constraints: provider pins: attitudes main c7d575e7; ranking `slice/S627` and rating `slice/S628` at their heads while they are in review, moved to their `main` before this merges. Additive to triage's own interface. The import guard (S597 proof) must hold: if stating costs more than drafting did, say by how much. Fakes only (no real Claude, Jev or key). Where this slice rewrites the notices, fix #206 and #188 in passing. Leaves out: any change in attitudes, ranking or rating, and "undo" for a drag (moving it again corrects it).
- Done 2026-12-27 (PR #211, rebase 84095238; builder Codex, reviewer Claude; 5 rounds; gate about 3 min, the five proof groups 12 to 20 min side by side; about 16 h in flight). Leftovers #212; rating#155 (a deep link into Rating).
Digest: a drag, move, pin, comparison or score on the board counts at once as yours; the values triage carries over count at once as triage's own and say where they came from. T10 done, the last part of DT3.

### S632: every item on a board has a status, and agents can set it (Initiative part: dogfood-triage / T11, done)
Main line (story DT8). Sketched 2026-12-27 by Deputy Scissors. Builder Codex, reviewer Claude. The adversary runs: this is the first board write a toolset agent may make (design/TECHNICAL.md 9). No spec-check of its own: the ledger's consults of 2026-12-26 read the owning sections.
Ledger: https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md. Part T11; T12a ("A blocks B") builds on it next and shares its code.
Story and demo: Merlijn presses "Start work" on an item. His coding agent reads the board, takes that item, sets it in progress and later done. The overview shows each status with who set it and when; the done item is out of the order. The plan file it came from has not changed.
Contract C-board-work (provider: triage), verbatim: "A caller the person allowed, including a toolset agent, sets an item's status on a board to start requested, in progress or done, and states or removes that one item blocks another. Each is the board's own, records who set it, and never changes the source. A done item leaves the order and comes back unchanged when set back. A cycle, an unknown item or an item from another board is refused and nothing is stored." The blocking half is T12a's. Contract tests of this half: set and read back from a toolset caller and from the page; done leaves and returns; unknown item refused; source file byte-identical; a token without the function refused by the host.
Contract C-board-read (provider: triage), verbatim: "A toolset agent reads a board's current order under its default lens: each active item's id, title, link, place, whether its place is sure, its status and the items that block it (widened 2026-12-26 for T11, T12a); done items are left out; reading changes nothing." This slice adds the item's id and status.

Outcomes:
1. The person sets an item's status on the board: none, start requested ("Start work"), in progress, done, and back to any of them. A new call does the same for another caller the person allowed, a toolset agent included. The board keeps the newest one with who set it and when, as the host names the caller, never as the caller says (new F-ITM-8).
2. A done item leaves the order, the worklist, the top-three test and `read-order`, and is listed as done in the overview. Set back, it returns with its scores, relations, pins and question as they were. Nothing is retracted from the person, and nobody is asked anything again (F-ITM-8, F-TOP-3).
3. A status survives a reload of the source, also when the item left the source and came back. The source is never written, and no status goes to another capability (F-ITM-2, F-ITM-3).
4. A status an agent sets while the board is open, being read or importing is not lost, and no earlier status comes back: the known gap of stale whole-board saves (TECHNICAL 9.5) does not reach it. An unknown item, an item of another board and an unknown status are refused by name and store nothing.
5. `read-order` gives each row the item's id and its status; the overview's status column is filled and names who set it and when (F-OUT-2, F-OUT-3).
6. A person or agent can always tell why an item is not in the order: gone from the source and done never look the same.

- Rulings: a status is a note on the board, not an attitude: no draft, no confirmation, no new approval in Attitudes. Triage never sets one by itself and never assigns an item (VB1). "Who" is recorded, not proved.
- Design (`deputy compares`; the board and overview as built, the kit's pills and tokens, no new layout). Who: a person who hands out work and wants to see at a glance what is moving. Each row of the order has one quiet control: "Start work" while there is no status, then the status as a pill that opens the other choices. The overview's status column shows the pill, and "by you" or "by <agent>, <when>" below it. Done items stand together under the active ones in the overview, closed by default with their count, each with "Set back". Works at 375 px and by keyboard; focus stays on the row, or on the next one when a done item leaves.
- Touches: `logic/src/`, `wit/world.wit`, `mod.toml` (the toolset's functions), `ui-src/`, `ui/`, `tests/`, `proof/`, `design/FUNCTIONAL.md` (F-ITM-8, F-OUT-2, F-OUT-3), `design/TECHNICAL.md` (2, 6, 9), `.github/workflows/s355-proof.yml`.
- Constraints: additive to triage's interface; a board made by the current release opens with no statuses and an unchanged order. TECHNICAL 9 gains the line "Not protected: a toolset agent with the host's token can set the status of any item on every board triage holds." The import guard (S597 proof) and every proof stay. In passing where these rows are rewritten: #206, and P3.7 of #212 (the lines about an older board move near the top). Leaves out: "A blocks B" (T12a), unlocked value (T12b), any change in ranking, rating or deliberation, and any write to a plan or an issue tracker.
- Done 2026-12-27 (PR #214, rebase 3de6c76a; builder Codex, reviewer Claude; 5 rounds: r1 6/9, r2 1/7, r3 2/6, r4 0/5, r5 0/5; gate 2 minutes, slowest proof 19 minutes; 7.6 hours from PR to merge). Digest: every item on a board has a status that the person or an allowed agent sets; a done item leaves the order and comes back unchanged, and the overview says who set what and when.

### S636: Merlijn or an agent says that one item blocks another, and the board shows it (Initiative part: dogfood-triage / T12a, done)
Main line (story DT9). Sketched 2026-12-27 by Deputy Scissors. Builder Codex, reviewer Claude. The adversary runs: a second board write that a toolset agent may make (design/TECHNICAL.md 9). No spec-check of its own: the ledger's consults of 2026-12-26 read the owning sections.
Ledger: https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/dogfood-triage.md. Part T12a; it builds on T11 (S632, merged) and shares its code. T12b (the value an item unlocks counts in the order) builds on this one next.
Story and demo: Merlijn says that "Repair bridge" blocks "Restore lights". The board shows "blocked by Repair bridge" on the one and "unlocks Restore lights" on the other. His coding agent reads the board, sees what it cannot start yet, and does the blocker first. When the blocker is done, the other item is free.
Contract C-board-work (provider: triage), verbatim: "A caller the person allowed, including a toolset agent, sets an item's status on a board to start requested, in progress or done, and states or removes that one item blocks another. Each is the board's own, records who set it, and never changes the source. A done item leaves the order and comes back unchanged when set back. A cycle, an unknown item or an item from another board is refused and nothing is stored." The status half is built. Contract tests of this half: state, read back and remove from a toolset caller and from the page; a cycle of two and of three refused; unknown item and item of another board refused; source file byte-identical; a token without the function refused by the host.
Contract C-board-read (provider: triage), verbatim: "A toolset agent reads a board's current order under its default lens: each active item's id, title, link, place, whether its place is sure, its status and the items that block it (widened 2026-12-26 for T11, T12a); done items are left out; reading changes nothing." This slice adds the items that block it.

Outcomes:
1. The person states on the board that one item blocks another, and removes it. A new call does the same for another caller the person allowed, a toolset agent included. The board keeps who stated it and when, as the host names the caller (new F-ITM-9).
2. An item cannot block itself, directly or through others. Such a statement, an unknown item, an item of another board or one gone from the source is refused by name, in words that say which items form the circle, and stores nothing. Two callers who state the two halves of a circle at the same time never both succeed.
3. A blocker that is done or gone stops blocking; set back or returned, it blocks again without being stated again. A relation survives a reload of the source and a stale board save, as a status does (TECHNICAL 9.6).
4. The board, the overview and `read-order` say which items block an item. The board and the overview also say which items it unlocks. An agent can tell from one `read-order` which items are free to start.
5. Nothing else moves: the order, the scores and the top test are the same before and after (T12b changes the order), nothing goes to another capability, and no attitude is stated.

- Rulings: a relation is a note on the board, like a status: no draft, no confirmation, no new approval in Attitudes. "Who" is recorded, not proved. Triage never infers one. A blocked item can still be started: the board says so and does not forbid it (VB1, triage does not assign).
- Design (`deputy compares`; the board and overview as built, the kit's pills and tokens, no new layout). Who: a person who sees while ordering that one thing must come first. In an item's opened row, one quiet control "Blocked by…" lists the board's other active items by title, to pick one; each stated blocker is a pill with its title and a way to remove it. In the closed row and the overview only "blocked by <title>" (more than two: the first and a count) and "unlocks <n>", with nothing when there is none. Works at 375 px and by keyboard; focus stays on the control used; a refusal stands beside it.
- Touches: `logic/src/`, `wit/world.wit`, `mod.toml` (the toolset's functions), `ui-src/`, `ui/`, `tests/`, `proof/`, `design/FUNCTIONAL.md` (F-ITM-9, F-OUT-2, F-OUT-3), `design/TECHNICAL.md` (2, 6, 9), `.github/workflows/s355-proof.yml`.
- Constraints: additive to triage's interface; a board made by the current release opens with no relations. Bounded: say in TECHNICAL how many relations a board holds, and refuse the next one by name. TECHNICAL 9 gains the line "Not protected: a toolset agent with the host's token can state and remove what blocks what on every board triage holds." A change on the board never moves focus off the item a person is on, nor closes what they opened (S632 needed three rounds for this: reuse its one focus function). The import guard and every proof stay; a new proof runs beside the others within their time limit. In passing where these rows are rewritten: P5.1 to P5.4 of #215. Leaves out: unlocked value and any change to the order (T12b), ranking's call that leaves done items out, any change in another mod, and any write to a plan or an issue tracker.
- Done 2026-12-27 (PR #217; builder Codex, reviewer Claude; 4 rounds: r1 6/8, r2 2/6, r3 0/7, r4 0/2; 4.2 hours from PR to merge). Digest: the person or an allowed agent says that one item blocks another; the board, the overview and the order an agent reads show what is blocked and what an item unlocks; the order itself is unchanged.

### S652: a board works when everything is installed from a publisher (for dogfood-triage / T13)
Main line, ahead of S640: no published version of triage, rating, ranking or deliberation can write to Attitudes, so no published install can hold a board. A mod from a folder runs as `local/<slug>`, one from a publisher as `<publisher key>/<slug>`, and triage writes `local/triage` and `local/ranking` as constants; attitudes refuses a kind its caller does not own (`kind_not_owned`). The last of five slices: attitudes S648 (runner), rating S649, ranking S650 and deliberation S651 fix their own names. Sketched 2026-12-30 by Deputy Scissors. Builder Codex, reviewer Claude. The adversary runs. No spec-check of its own. Why this way, with the traps found: https://github.com/civic-tech-pioneer/ranking/blob/main/factory/decisions/D003-own-identity.md

Outcomes:
1. Every kind, voice and source triage owns carries its installed name: items, proposals, drafts, carried priors and "holds up" values, what it declares to attitudes, and what it recognises as its own older values.
2. Triage never builds another mod's name. The comparer's voice comes from ranking's `role-voice(ranking, role, profile)`; a ranking without that call gives a clear refusal. A pair the comparer answered does not come back.
3. The whole proof (served, headless, agent mock): attitudes, rating, ranking, deliberation, triage and their other providers installed under a publisher's name; a person makes a board of a few items, the rater role rates one item, the comparer compares one pair, the order and the overview show both, an answer from deliberation reaches the "holds up" value, and the board is the same after a restart. Again with ranking under another publisher than triage.
4. The page and what a toolset agent reads show and label voices the same under both names.
5. As `local/triage` nothing changes: a board made by the version before this slice opens, orders and carries values as before.

- Rulings: the own name comes only from the host's `caller.self-identity`, read through one helper; when it fails the call refuses, it never falls back to `local/`. Who called (`caller.identity`) stays a separate question. No stored record, id or approval is rewritten. Moving a board from a `local/` install to a published one is not part of this.
- The runner: `runner/` in attitudes (S648, attitudes#246). It installs built mods as signed releases under throwaway keys, and the same folders as `local/`. Use it; do not build a second one. Pin each provider at the commit of its merged slice, or at the head of `slice/S648`, `slice/S649`, `slice/S650` and `slice/S651` while one is not merged, and say in the PR which pins still have to move to `main`.
- Known places: `logic/src/lib.rs` 2118, 2119, 2221, 3156; `old_prior_source` and what calls it. Look for more. A check in the gate fails on a new `local/<mod>` name outside tests and recordings.
- Touches: `logic/src/`, `wit/deps/`, `ui-src/`, `ui/`, `tests/`, `proof/`, `.github/workflows/`, `design/TECHNICAL.md`, `design/LOG.md`. The proof runs beside the others within their time limit.
- Leaves out: S640 (on hold on its own branch; it merges this later), changes in other mods (a fault found there goes into the PR with a failing test), publishing, a version bump.
- Done 2026-12-30 (PR #223, squash 5ee42df7; builder Codex, reviewer Claude; 3 rounds: r1 2/10, r2 1/4, r3 0/2; about 8 hours in flight).
Digest: a board works when everything is installed from a publisher: make it, rate, compare, test the top, restart. A board made as `local/triage` opens as before.

### S658: triage 0.3.0, ready to publish (for dogfood-triage / T13)
Main line: the last of the five releases that bring the fix for installs from a publisher to people. What people have installed is triage 0.2.0 as published on 2026-12-26 at 08:44 UTC, from commit 21c140c, with attitudes 16a2c0d, rating a8c3ecf, ranking e07e261 and deliberation 49a13ac; everything merged since comes with this version. Sketched 2026-12-31 by Deputy Scissors. Builder Codex, reviewer Claude. No adversary: no boundary changes. Goes before S640, which edits the same `wit/world.wit`.

Outcomes:
1. triage's own package is `mods:triage@0.3.0` everywhere it names itself. Not 0.2.1: `item`, `order-entry` and `board-view` gained fields since 21c140c, which a mod built on 0.2.0 cannot read. No mod imports triage today; the PR lists every difference and says for each whether it is an addition.
2. Its provider copies in `wit/deps/` are the exact current versions (attitudes 0.2.1, rating 0.3.1, ranking 0.2.1, deliberation 0.2.1, the others as they are), so that `watane-dev publish` accepts it; the pins in `provider-wit.yml` name the commits they come from.
3. A local home written by 21c140c with the providers of that day opens after all five are updated, in the order attitudes, rating, ranking, deliberation, triage: a board made from a file keeps its items, scores, comparisons, order, drafts, approvals, enabled roles and saved view. What the person must do once (allow each mod to state as them, bring over old values) is found by this check and named, not guessed. After each single update in that order the board still opens, or says in plain words what to update.
4. Installed from a publisher, 21c140c answers exactly the refusal it gives today and holds no board; after the five updates a person makes their first board from a file, scores an item on the page and sees the order change. The approvals they meet on the way are listed in the PR in their order.
5. The page's words for `role_conflict` are true: the board that uses another agent profile can be in any space, not only this one, and the message says what the person can do (rating#181, triage#225).
6. Nothing else changes: no call, no stored format, nothing else on the page.
7. The release text: starts with what did not work and now does; then "update Attitudes first, then Rating, Ranking and Deliberation, then Triage"; then what is new since 21c140c and what to do once, for a person who has it installed, in plain words and at most twelve lines; two more lines for makers of mods. In the PR body and `design/LOG.md`.

- Constraints: name test files after what they check, not after the slice; no test asserts a version number that the next release changes. The check with published builds runs in its own CI job; read old commits from local history where they are there. Follow rating#183 and ranking#202 (`tests/release_upgrade.py`).
- Touches: `wit/`, `logic/` where the version is named, `ui-src/` for outcome 5 only, `tests/`, `design/`, `.github/workflows/`.
- Leaves out: publishing (the human's), S640, one profile per role in the whole home (rating#181), any other fix.
- Done 2027-01-01 (PR #227, rebase 74d45898; builder Codex, reviewer Claude; 3 rounds after a stop on a changed score: r1 3/8, r2 1/4, r3 0/1; #228). The stop: S629 states the order values of an older board once, so 681 became 704; kept, proven and named in the release text.
Digest: triage 0.3.0 is ready to publish; a board of the published 0.2.0 keeps everything over the five updates, its order can shift once, and a first board works when installed from a publisher.
