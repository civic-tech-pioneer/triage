# Design change log

## 2027-01-01: S660 unlocked value and atomic Ranking set

A blocker receives the distinct open rated value it unlocks. Triage replaces its own agent prior set in one Ranking call with an empty preference list. A relation never lowers the blocked item's prior or changes the relative order of nonblockers; S660's second outcome was dropped in review round 1. A done item keeps its own prior. Triage reconciles derived priors after input changes and on a board read, and checks `order-version` for a missed event. The overview names own and unlocked value and counts priors omitted above Ranking's limit. The page keeps action notes and score input through reordered change events. This takes over S640's integer calculation, overview and relevant tests; its per-statement scheduling and pending markers are not used.

## 2026-12-31: triage 0.3.0 release

Installed from a publisher, 0.2.0 refused its first board with `kind_not_owned`; after this update, a board from a file can be scored and ordered.
Update Attitudes first, then Rating, Ranking and Deliberation, then Triage.
An older local board keeps its items, ratings, comparisons, drafts, roles, approvals, pin and saved lens through those updates.
Where you confirmed a Rating score but left triage's order value unconfirmed, that value now counts as triage's; answered Deliberation “holds up” values do too, so the order can shift once on first open.
Under People first, the default, what you compared, pinned or confirmed yourself wins; People and agents counts both voices.
“from triage: rating score” on the board opens score details; Attitudes shows the order statement's voice and source, and “from triage: deliberation” opens its question.
“Use triage's current values” replaces all earlier triage-drafted order values you have confirmed at once, including edits, with triage's; your Rating scores stay.
Older drafts still wait in Attitudes; a score draft does not count until confirmed. Confirming an old draft after a newer score or choice can replace that newer value, so drop drafts that are out of date.
Opening the board again writes nothing; it now records status and blockers, leaves done items out of the order, and counts your comparisons, pins and scores immediately.
On a publisher install, first approve Rating, Ranking and Triage access together; then approve Rating and Ranking's added access.
After the first score, approve Deliberation in “Top, tested”, then press “Test the top again”.
For an older local home, give Rating and Ranking “Let it state as you” in Attitudes for that space, and approve Deliberation when “Top, tested” asks.

For mod makers: Triage is `mods:triage@0.3.0`; its `item`, `order-entry` and `board-view` records gained fields, and it has new status, blocker and carried-value types and calls.
For mod makers: update imports to Attitudes 0.2.1, Rating 0.3.1, Ranking 0.2.1 and Deliberation 0.2.1; a consumer built for Triage 0.2.0 cannot read the enlarged 0.3.0 records.

## 2026-12-30: S652 kept-board provenance label

An old `local/triage` board keeps its items, order, ratings and carried values when this build opens it on the same home. Its "holds up" provenance now appears as the link "from triage: deliberation" where main displayed the raw source. Main's equality check never matched a real carried row; the new label makes the source readable without changing its value.

## 2026-12-26: the export covers the whole collection

The human (Merlijn, in the project thread) answered "yes" to closing two gaps, the first being that "the board loads only watane's own list".

- F-ITM-4 changed (must, said): the export covers every project of a collection, and the initiative ledgers, where the upcoming work is written. It read one project's plan and issues.
- F-ITM-4, inferred: finished, dropped and parked work is left out, and a part and its slice are one entry, because a board that ranks finished or doubled work answers the wrong question.
- split check: none (no requirement moved).

## 2026-12-22: agents' values and the person's own actions count without a confirm

The human (Merlijn, in the project thread, on a voice call; "bot" is most likely "mod"): "a bot is in essence just a small application. You don't need a kind of generalized principle that is enforced across all bots that it has to prove that it is my voice. That could be a later addition, maybe, um, but for the most part, every mod should just offer an API or tool API so that um, mods can interact with each other. They can integrate, and it is to a human being evaluate whether a particular integration is or not." And: "so the general notion of voice is not necessary." And, earlier the same call: "why should agent evaluation be a draft state? It's just what the agent thinks, and that's fine."

- F-TOP-4 changed (must, said): a carried value counts at once in triage's own agent voice; it was a draft the person confirmed (D-SBR, a deputy's interim decision).
- F-AGT-2 changed (must, said): the person's drags, pins and scores count at once. Inferred: triage states as the person only what the person does on its page, which its page-only calls already hold to.
- FUNCTIONAL Later: the line that promised triage's own voice removed.
- unchanged: agents' proposed items stay drafts (F-ITM-6). The human's words do not name them.
- deferred: F-TOP-4 and F-AGT-2 in TECHNICAL, Not designed yet.
- split check: none (no requirement moved).

## 2026-12-14: VISION follows the template (proposal)

Proposed for Merlijn's approval; nothing here is decided until they answer.
- statement paragraph (new, proposed).
- Why keeps its words, without the ComputeNet prior-art sentence (to NOTES.md).
- V3 and V4 reworded to name the person (proposed); V1 and V2 unchanged.
- Non-goals get ids VB1, VB2, words kept.
- Success (new, proposed, from the journeys).
- Order of work: steps 1 to 3 are built (NOTES.md); 4 and 5 moved to Later, reworded without the vendor name and the foundation stage (proposed). No Priorities: nothing else is ranked. No Trade-offs: the human stated none.
- the intro paragraph (paths, status, layer) moved to NOTES.md.

## 2026-12-14: history out of the contracts

Form only, with one fact corrected: each rule stays, said as what holds today; its story moved to `NOTES.md`.
- TECHNICAL: slice ids, D-SBR and D-AUTH, "until then" and build steps removed from the rules; the accepted limits became rows of a new `## Decisions` table; section 1 states that triage is a `watane:host@0.1.0` mod (from `wit/world.wit`); the bridge in its own voice and GitHub issues moved to `## Not designed yet`.
- TECHNICAL 7: "can still exhaust fuel" became "still costs time in proportion to the whole space": calls have no fuel limit (watane host HOST-F-7). Listed for the human.
- FUNCTIONAL: F-TOP-4's "Until interaction signatures ... Thereafter ..." became today's rule, with the later voice under a new `## 4. Later`, beside GitHub issues and shared spaces from the vision's order of work; the journey's example item "S120" became "item 12".
- split check: none (complexity: the whole of triage is one slice's read; its four code files compose the providers and share the board).

## 2026-12-14: goal ids T1 to T4 renamed V1 to V4

Merlijn decided (rollout playbook, "Answers to method questions"): goal ids that are not V-shaped are renamed to `V<n>`, keeping each number. Only records (factory/DONE.md, task briefs) cite them, and records are not rewritten.

- V1 was T1
- V2 was T2
- V3 was T3
- V4 was T4

## 2026-12-14: adopted by spec-adopt

The human (Merlijn, in the project thread): "I would rather have it done consistently. So, It's fine to try it as a pilot, but then we immediately need to test it, and if it's successful, we should implement it across everything."

Form only, no meaning changed:
- `[spec] levels` and `records` in `factory/config.toml`, replacing the `spec` list.
- Each FUNCTIONAL area serves its goals (inferred from the area's text: review them).
- Each TECHNICAL section has a `Realises:` line (inferred from its text); `## Not designed yet` added.
- Ids of attitudes and rating are written as attitudes `F-AGG-4`, rating `F-RAT-2`, so they are not read as this project's ids.

## 2026-12-02: D-SBR interim score-to-prior bridge

Deputy decision D-SBR: "until watane's interaction-signature design (D-AUTH, JF2-V7) lets a mod state in its own agent voice, the score-to-prior bridge writes each `ranking.prior` as a draft through C3 (`prior(..., mode draft)`, source `<triage identity>: rating scores@1 <scale>`) that the person confirms on Attitudes into `self`; it re-drafts when the scores change."

- F-TOP-4 clarified (interim, deputy decision): score-to-prior values are confirmed drafts.
- TECHNICAL section 2 clarified (interim, deputy decision): bridge drafts through C3 with score provenance.
- TECHNICAL Q1 settled for the interim: confirmed priors remain under the people-only lens.
- Future signed agent voice deferred to D-AUTH.

## 2026-12-02: S285 upkeep records

From the S275 r3 review (P3.1, R3.1), recorded by the S285 build team.

- TECHNICAL section 7 (known limit, S275 decision): the initial lens leaves "both" only on a rating made through `triage.api.rate`; a rating made on rating's own page does not change it. This narrows F-AGT-2 until triage can observe those ratings.
- TECHNICAL section 7: R3.1 fixed; removal tolerates `entry_missing` per subject.
- TECHNICAL sections 3, 4 and 5 clarified: worklist reasons name the dimension, titles are plain text with keys on the raw text, links back, the batch comparer's claim handling.

## 2026-12-02: S289 the top is tested

From the S289 sketch (spec-check 22274e4, items a to d) and the build team's choices.

- F-TOP-4 widened (interim, ledger decision with D-SBR): the answer-to-rating value is a draft too, confirmed on Attitudes.
- TECHNICAL 2: the "holds up" draft path and its source; the bridge's lens (deliberation's full lens); opening on the item as subject with one position, governed with the board's roles; re-entry keeps the item's own deliberation; unconfirmed drafts do not enter the order, and the journey's "draft order" is the order without them.
- TECHNICAL 3: crux rows (priority VoI / 2) join the merged worklist; rating's "holds up" rows leave it.
- TECHNICAL 7: R3.1 dropped (fixed in S285); the item read grant for deliberation and the missing deep link recorded as known limits.

- S652: Owned kinds and draft voices use the host's installed triage identity. Ranking supplies the comparer voice. Existing local records keep their names; page score choices persist across change-event refreshes.
