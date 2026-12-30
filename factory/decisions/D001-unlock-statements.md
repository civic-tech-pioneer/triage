---
id: D001
date: 2026-12-30
rung: 2
trigger: door-C
door: [C]
docs: [design/FUNCTIONAL.md#F-RNK-1, design/FUNCTIONAL.md#F-AGT-2, attitudes design/FUNCTIONAL.md#F-AGT-7, attitudes design/TECHNICAL.md#10]
blind_agree: true
rounds: 1
codex: local
outcome: concluded
human: pending
---
# D001: how do triage's derived statements reach ranking's order without losing updates?

A record of why, not a rule. Conclusion: attitudes gets one call with which a mod replaces its own set of agent statements (attitudes S646, F-AGT-7), ranking wraps it with one order event, and triage's unlocked value (S640) is finished on top.

The deputy first asked the product owner this question. That was wrong: it is Door C, so rung 2. The question was withdrawn on 2026-12-30; the product owner may veto the conclusion.

## Class
Door C: a new public call in attitudes, later one in ranking. Not Door H: no VISION change, nothing published, no data deleted.
Security test (attitudes `design/TECHNICAL.md` 10): (1) live data: no; the call writes only the authenticated caller's own derived agent voice, refuses `self` and shared spaces, and checks the grants on each touched subject (attitudes store TECHNICAL 7; adversary HELD on attitudes#243, round 2). (2) boundary: no; section 10 gains one requirement id on its Realises line and no Not protected line. (3) undo: no; no release carries it, a revert restores the old state, and what it stores are ordinary statements.
Kind: judgement. Fit: attitudes V1, V6, V7, F-AGT-6; triage F-RNK-1, F-AGT-2. None against found.

## Prompt to Codex (blind)
You are one side of a two-party deliberation about a software design question. Read-only: change no file. You are in a folder that holds the repositories triage, ranking and attitudes (mods on the watane host). Read their design/ documents and code as you need. Do not read any factory/ folder or initiatives/: those hold plans, not contracts.

QUESTION: A triage board must place an item higher for the value of the open items it blocks, and keep that order correct while people and agents keep changing relations, statuses and scores. How should triage's many derived statements reach the shared order in ranking, so that updates are not lost?

FACTS (measured on the built triage feature, 40 items, about 100 relations, 120 ratings):
- Triage states derived values into ranking one statement at a time, each in triage's own agent voice; ranking stores them in attitudes.
- The host delivers at most 256 events per top-level call, shared by work detached from it, and drops the rest (watane host/runtime/TECHNICAL.md 9.3).
- One relation added: 5 statements, all really different; 35 deliveries; none dropped.
- 40 writes plus 10 s: 194 statements attempted, 92 really different (62 priors, 2 prior retractions, 16 preferences, 12 preference retractions). Attitudes emits one changed event per statement, identical ones included, to three mods; ranking emits order-changed as well. One root call delivered 256 and dropped 277, among them 132 order-changed.
- Afterwards the APIs of ranking and triage agreed; an already open ranking page still showed an old order (5 of 40 places). Order events that arrive during a triage pass are dropped by triage, so a person's drag can be missed.
- Two attempts to fix it inside triage alone (one coalescing worker; queueing every order event) made the drops or the read times worse and were reverted.

CLAUSES, verbatim:
attitudes design/VISION.md (whole):
# Attitudes: vision

For people and their agents who want to know what a group thinks, attitudes is the one layer every
collective capability stands on: each perspective is one attitude, and every aggregate over them is
one anyone can check; unlike apps that each keep their own store of votes, scores and arguments.

## Why

watane serves the implicit route to collective rationality; the explicit route arrives later, as
mods on it. The explicit route is people, and now agents, each giving their own
perspective on something, and a group reading an aggregate over those perspectives that nobody
could compute alone.

ComputeNet's prototypes did this five times over, each as its own app: argument maps, rating,
ranking. Under all of them is the same thing: an author holds an attitude toward a subject, and a
view folds the attitudes into an aggregate. Apps should not each rebuild that. They should reuse
capabilities, and capabilities should reuse one layer of attitudes and aggregates.

The layers:

- L1 attitudes: authors (people, and agent voices with a person behind them) hold attitudes toward
  subjects; subjects any mod can reference.
- L2 aggregates: an aggregate is a pure function of the attitudes; worklists and lenses are
  aggregates too; one contract, a recompute engine first.
- L3 capabilities: rating, ranking, deliberation: each its own mod, owning its objects, with kinds,
  aggregates, a worklist, agent roles, one interface for pages, mods and agents, and a page to
  manage and use its objects.
- L4 apps: combine capabilities for a social purpose.

The basic capabilities (rating, ranking, deliberation) do not depend on each other, so no cycle
forms among them. Where two meet, a higher-level capability or an L4 app joins them: it reads one
through its interface and states into the other. A capability never cares whether its authors are
people or agents. That is a lens over the same attitudes: people only, agents only, both.

## Goals

- **V1 One shape.** Every perspective is one attitude: author, subject, kind, value, basis,
  provenance. Capabilities define kinds; nobody defines a second store.
- **V2 Subjects travel, aggregates stay home.** A subject made by one mod can be the subject of
  another: a triage item can be rated, ranked and deliberated. An aggregate is read only through
  its own capability's interface.
- **V3 People and agents, side by side.** An agent states in its own labelled voice, or drafts for
  its person, who confirms. It states an opinion, as a participant would, or an assessment, as a
  judge. Every view can weigh or hide agent voices, and opinions or assessments. Attitudes is a
  capability layer: other mods state attitudes as a person or as an agent, and each attitude
  shows whose it is and which mod stated it. Which mods to trust with that is the person's judgment,
  given when they approve the mod.
- **V4 Aggregates anyone can check.** Every aggregate is a deterministic function of the attitudes
  it reads. Two homes with the same attitudes show the same numbers.
- **V5 Work is visible.** Each capability derives a worklist from its aggregates (what is unrated,
  split, a crux). People and agent roles take work from the same list. Stigmergy inside the app,
  as watane is outside.
- **V6 Engine behind a contract.** The aggregate contract is fixed first; a recompute engine meets
  it; an incremental engine replaces it when an app needs it, checked against the recompute engine.
- **V7 Capability first, and usable on its own.** A capability's interface is its product:
  everything it does, a page, another mod or an agent can ask for. Each capability also has a page:
  a person sees the objects it holds and every attitude behind every number, governs them, and
  works in them. One click starts a demo with agents only. Each step of a capability ships with its
  page, so the step is seen working. All pages share one visual language, so an app that combines
  them looks like one app.

## Non-goals

- **VB1** No votes that bind anyone, no tokens, no money.
- **VB2** No moderation for everyone: a reader's lens can drop an author for themself, nobody
  removes anyone's attitudes.
- **VB3** No chat: attitudes have a kind and a subject, not a thread.
- **VB4** No agent that signs for a person.
- **VB5** No dependency between the basic capabilities; composing them belongs to a higher level.

## Trade-offs

- V4 beats V6 when a faster way to compute would change a number a person has seen.

## Priorities

Ranked.

1. A capability states and reads attitudes, and anyone can check an aggregate over them (V1, V2,
   V4, V5, V6).
2. One person and their agents rate and rank, each capability with its page. Several agent
   perspectives plus the person's own are already "many perspectives, one aggregate" (V3, V5, V7).
3. A real backlog is rated and ranked by agents and the person, through capabilities combined in
   one app (V2, V7).
4. A group sees where it disagrees, on the items that matter most, in a live argument map (V5, V7).
5. Several people, each on their own home, share one aggregate, each signing what they share (V3,
   V4).

## Success

- Every capability states and reads its attitudes in this one layer, and none keeps a second store.
- A subject made by one capability is rated, ranked and deliberated by others.
- A person opens any number to the attitudes behind it, tells people and agent voices apart, and
  switches the lens.
- Two homes that hold the same attitudes show the same numbers, to the last digit.
- People and agent roles take work from one worklist, and no two take the same item at once.
- One click starts each capability's demo with agents only.

## Later

- Aggregates that stay live over large graphs, when an app needs them; the numbers stay the ones the
  first engine gives (V6).


attitudes design/FUNCTIONAL.md F-AGT:
- **F-AGT-6** In a local space, a mod the participant approved to write a kind (F-SAF-1) states attitudes of that kind in the participant's own voice or in an agent voice, as the mod says, and each counts at once. The approval tells the participant that the mod can do this. Attitudes records the voice and the mod that stated it, and asks for no proof that the participant acted. In a shared space, an attitude goes out as the participant's only with the participant's signature on the batch, given in the watane app (F-SHR-3).

attitudes design/store/FUNCTIONAL.md:
- **F-ATT-1** An author states an attitude of a kind on a subject. It replaces that author's earlier attitude of the kind on the subject.
- **F-ATT-2** An author can retract an attitude.
- **F-ATT-3** Each attitude records its provenance: which capability, which role or page, and what it was based on (a transcript line, a comparison, another subject).
- **F-ATT-4** The participant sees every attitude in the space with its author, and can sort it by author.
- **F-ATT-5** Each attitude has a basis: opinion or assessment. A person's attitudes are opinions unless they say otherwise; an agent role states the basis its capability gives it.
- **F-AGT-1** An agent states attitudes in its own voice, always labelled as an agent.
- **F-AGT-2** An agent can instead draft an attitude in its participant's name. It counts as the participant's only after the participant confirms it, and stays marked "agent-assisted". While a participant edits a draft value, live updates preserve the value shown in the edit box. Confirm stores those shown bytes. If that draft changes or is handled elsewhere, the page says so beside the edit and prevents a silent confirmation.
- **F-AGT-3** The participant can confirm, change or drop drafts one by one or as a list.
- **F-AGT-4** The participant can mute an agent voice in a space; its attitudes then count nowhere.
- **F-AGT-5** An agent outside the space's roles (the person's coding agent, a judge service) uses a capability through its interface, as tools, in its own voice or as drafts, with the participant's consent.
- **F-SAF-1** A capability reads and writes only the kinds it declared, in spaces the participant granted it. A declaration gives no access; the participant sees the exact capability identity, space, and read and write kinds when approving access on the attitudes page, and can withdraw that approval. A grant applies to the immediate calling capability.
- **F-SAF-2** Everything in a local space works offline.

ranking design/FUNCTIONAL.md:
- **F-RNK-1** An author opens a ranking in a space with a title and a criterion, and becomes its creator.
- **F-RNK-2** The creator sets who may add entries: every author in the space, or only the creator.
- **F-RNK-3** An entry can be any subject in the space (attitudes `F-SUB-2`). The same subject is the same entry each time it is added.
- **F-RNK-4** The creator chooses the prior: none, tiers, or stated priors, and can change it.
- **F-RNK-5** An author who may add entries can create one directly in the ranking: a title, and optionally a body and a link.
- **F-RNK-6** An entry can be removed by whoever may add entries; its preferences then stop counting, and count again if it is added back.
- **F-PRF-1** An author compares two entries: one over the other, or equal.
- **F-PRF-2** Judging the same pair again replaces the earlier judgement, whichever way round the pair was shown.
- **F-PRF-3** An author can retract a preference, tier or stated prior; the order forgets it.
- **F-PRF-4** When the prior is tiers, an author can place an entry in a tier. Placing it again replaces the earlier tier.
- **F-PRF-5** The order is the same whatever order the preferences arrived in.
- **F-PRF-6** When the prior is stated priors, the creator states a prior per entry, in per-mille with a label. Another mod may state it too, with the creator's consent, as the creator's or as an agent's (F-AGT-7); it names its source, and ranking reads only the value. Under people first, the creator's own prior on an entry counts instead of an agent's.
- **F-ORD-1** Every entry with a preference or a prior has a place. Ties go to the entry in more comparisons, then by id.
- **F-ORD-2** Each entry shows its fused score, tier label, strength, prior, number of comparisons, and each author's own place for it.
- **F-ORD-3** An entry is marked split when the authors who compared it disagree widely on it.
- **F-ORD-4** An author sees what their own comparisons alone say: their order, and each entry's own score on 1 to 9.
- **F-ORD-5** A reader asks for the top k under a lens, and each of the k is marked sure (no entry outside the k could plausibly pass it) or likely.
- **F-API-1** Another mod or an agent does through the interface everything the page does: list, open, govern and archive rankings; create, add and remove entries; compare, tier, state priors and retract; read the order, top-k, own scores, worklist and the attitudes behind any entry or pair. It is told when the order changes.

triage design/VISION.md (whole):
# Triage: vision

Triage is for a person with more work than they can do, and their agents, and later their team: it
puts their work items on one board where agents and people rate and compare them, and weighs the
arguments for the top few before anyone commits to them. Unlike an issue tracker, it never changes the
items; unlike a vote, its order is advice.

## Why

Every team, and every factory of agents, has more work than it can do, and
picks the next items by habit or by whoever spoke last. Triage lets a
person and their agents, and later a team, decide together what matters
most, and be sure of the top before committing to it.

It is also the proof that capabilities combine. Rating, ranking and
deliberation know nothing of each other; triage is where they meet. It
brings work items in as subjects, asks each capability through its
interface, and carries results from one to the next as attitudes it states
in its own labelled voice.

## Goals

- **V1 A first order fast.** Agents rate and compare every item within
  minutes, so the person starts from a draft order, not a blank list.
- **V2 People correct, agents fill in.** The person spends their attention
  where the worklists say it matters: splits, close pairs, cruxes.
- **V3 Sure of the top.** The person can be sure of the top: the arguments
  on whether each top item is among the most important work now are weighed,
  and that answer feeds back into the order.
- **V4 Combines, never re-implements.** Rating, ranking and deliberation
  come from their capabilities, unchanged, and the person can inspect every
  value triage carries between them.

## Non-goals

- **VB1** Not an issue tracker: triage reads items and gives an order; it never
  edits, closes or assigns them.
- **VB2** No decision that binds the team: the order is advice.

## Success

- A person makes a board from a plan of thirty items and, within minutes,
  every item has a place on importance and urgency, and the board has a
  draft order.
- The board sends the person first to where agents disagree or the order is
  unsure.
- When the weighed arguments doubt a top item, it drops out of the top, and the
  item that enters is weighed in turn.
- The person copies the order, with links, into their plan; the source is
  unchanged.

## Later

- Items from the issues of a hosted repository, beside items from a file.
- A team triages one shared space. It waits for spaces shared between
  people.


triage design/FUNCTIONAL.md:
- **F-RAT-1** A new board rates its items on importance and urgency with rating's Eisenhower preset, and effort as a cost dimension. The effort judge runs by default alongside the importance and urgency raters when an agent profile is chosen. Run until placed waits for all three dimensions. The person can add dimensions. Boards made earlier keep their saved dimensions.
- **F-RAT-2** The board shows each item's quadrant (do, schedule, delegate, drop) from importance and urgency, its effort, and its value ÷ effort score together. An incomplete score names the missing side. Earlier boards keep their saved score arithmetic.
- **F-RNK-1** The person and the comparer role can compare two items. The board's ranking takes each item's rating score as its prior, so the order uses both.
- **F-RNK-2** The order shows, per item, how sure it is of its place.
- **F-TOP-1** When the top changes, triage opens a deliberation on each new top item, with the question "is this among the most important work now?".
- **F-TOP-2** A deliberation's answer enters the order as a rating on the dimension "holds up". An item the deliberation doubts can drop out of the top, and the item that enters gets its own deliberation.
- **F-TOP-3** An item leaving the top keeps its deliberation and its history.
- **F-TOP-4** Every value triage carries from one capability to another (score to prior, answer
- **F-AGT-1** On a new board the person chooses which roles run: rater, comparer, the deliberation's roles.
- **F-AGT-2** A new board defaults to people first, beside people only, agents only and both. The person can drag an item or move it with keyboard or controls: its two new-neighbour relations are stated in ranking as the person's and count at once. A drag states only the two neighbour relations; the item's earlier relations stay the person's, so the board may place it away from the drop point. The person can pin or unpin an item and score a dimension from the board, and each counts at once as theirs. Relations and pins constrain the people-first order while agents continue comparing, and a person's score decides its cell ahead of agents' ratings. Triage states as the person only what the person does on its own page. An arriving item stays below a pin; unpinning returns it to the underlying order.
- **F-AGT-3** One worklist merges the capabilities' worklists for the board, most valuable first: a split or divergent rating, a close pair, a crux. The board does not ask the person to review ranking's relation or pin disagreements.
- **F-AGT-4** When an agent's turn cannot start because its claim on an item is held, a batch skips that item and continues. When the participant's live-session limit is reached, the batch stops and says which board is blocked and that the person can start it again later. Other failures remain visible.
- **F-AGT-5** While the page stays open, the person can run the agents until every item is placed: rated, and in its comparisons.
- **F-OUT-1** The person can copy the order as a list with links, to paste into a plan.
- **F-OUT-2** One overview shows every active item under the board's lens, with its status, who set it and when, place, sureness, quadrant, effort and value ÷ effort score. It also names active blockers and how many items the item unlocks. Done items are grouped below active items, apart from items gone from the source. An older board without effort keeps its own columns.
- **F-OUT-3** A caller the person allowed, a toolset agent included, can read a board's current order in one call: each active item's id, title, link, place, sureness, status and ids of items that block it, under the board's default lens. Reading changes nothing.

ANSWER in about 800 words, in this order:
1. Is the question framed fairly? What is missing?
2. The options you see: at least two, including one that changes no document if one exists. For each: which documents or interfaces it changes, how it is undone, arguments for and against, each tied to a clause or a fact.
3. Your choice, and what evidence would change it.
4. Does any option change a VISION clause, narrow what a person can do, or weaken an access check? Name the clause.

## Blind position: Claude (written before reading Codex's)
Choice: O1, one atomic "replace my whole agent set" call in attitudes, a ranking wrapper on it with one order event, then triage on top.
Options I see:
- O1 (above). For: removes the measured cause, one event per statement (triage#220, 28 Dec: 256 delivered, 277 dropped under one root call); all or nothing, so triage needs no pending marks, repair or cache; other mods can use it (attitudes V7). Against: a new public call in two projects, costly to undo once ranking and triage use it; two more slices before the feature.
- O2 ship triage as it stands, limits written down. Changes: triage TECHNICAL and one test assertion. For: soonest. Against: a person's drag can be missed and an open page can stay on an old order, against triage F-RNK-1/F-OUT-2.
- O3 leave out the blocker preferences. No new interface. Against: prior fan-out stays (62 of 92 real differences are priors).
- O4 compute unlocked value only in triage's reads. No provider change. Against: ranking's order would not hold the value, so the board's order and ranking's differ.
- O5 make identical writes no-ops only. Small. Against: the 92 real differences still cost about 276 deliveries, over the 256 cap.
What would change my mind: evidence that a change inside triage or the host alone keeps one relation change and a burst of 40 writes under 256 deliveries without dropping an order event.

## Blind position: Codex
1. **The framing is fair, but “updates are not lost” needs a precise meaning.** The measurements establish event amplification and missed notifications; they do not establish lost stored attitudes. Agreement between the APIs alongside a stale page demonstrates why persistence, derivation and display freshness need separate guarantees.

Specify whether correctness means eventual convergence after changes stop, a bounded delay, or observation of every intermediate order. Also specify recovery when the final event disappears and no further write occurs.

The blocker arithmetic needs its own contract: direct or transitive blocked value, shared descendants, missing scores, and interaction with personal relations and pins. The checked-in triage technical contract (`triage/design/TECHNICAL.md`) currently says blockers do not change the order. The measured feature therefore needs that contract updated independently of its transport.

2. **I see three options.**

**A. Retain individual statements and repair reconciliation using existing interfaces.** For transport alone, this can change no document or public interface. Triage computes the desired statements, sends only actual differences, records accepted progress, and rechecks inputs after a pass. An order event during a pass marks further work pending. Ranking’s page periodically checks the existing `view-version`; consumers can check `order-version`. Recovery must run in genuinely new top-level calls: detaching work retains the exhausted root budget.

This preserves F-ATT-1/2, triage F-TOP-4 and ranking F-API-1. It is undone by reverting the implementation; existing statements remain ordinary inspectable attitudes.

Its attraction is compatibility. Its weakness is cost and liveness: 92 genuinely different statements remain after deduplication, and each retains its fan-out. The two reverted triage fixes reinforce that concern. A page or agent must keep making reconciliation calls; a stored pending flag cannot execute itself. I would consider this a bounded-load fallback, not evidence that the measured workload is solved.

**B. Add generic batch statement interfaces through ranking into attitudes, plus independent reconciliation.** Triage still computes the blocker contribution and states ordinary priors and preferences in its own voice. Ranking still computes the shared order.

Add bounded apply operations covering statements and retractions to ranking’s WIT and attitudes’ WIT, documenting validation, atomicity, retries and notification semantics in their TECHNICAL contracts and triage’s bridge contract. This implements F-API-1 and F-ATT-1/2 without requiring a VISION change.

Each accepted batch should commit its attitude changes together, publish one attitudes invalidation, and avoid ranking emitting an order notification for every constituent statement. A ranking wrapper around today’s individual attitudes calls would leave the main amplification intact.

Use durable, serialised producer generations so an older pass cannot overwrite a newer accepted result. Retries must be idempotent. Scope replacement and retraction to the authenticated producer’s managed statements; never replace the whole ranking. Combine contributions targeting the same voice/subject/kind before submitting them.

Every constituent operation retains its existing access and attribution checks. The batch is not new authority.

This follows attitudes V1 and V6: retain the statement model while improving its engine. It also handles the five genuinely different statements from one relation without pretending they are duplicates.

The cost is coordinated interface evolution and harder conflict handling. Batching alone still cannot guarantee delivery below 256 across an entire feedback cascade. Version checks and periodic reconciliation remain necessary.

Undo it by returning callers to scalar operations while retaining the additive interfaces for compatibility. The stored attitudes require no conversion.

**C. Give ranking a live computed-input provider or move blocker scoring into ranking.** This removes much statement traffic, but changes ranking’s interface and ownership contracts. Ranking would read triage’s graph, statuses or computed aggregate rather than receive ordinary attitudes.

That conflicts with ranking VISION VB4, attitudes F-AGG-4 and triage V4. It couples ranking to another capability’s availability and complicates inspection under V4’s deterministic-aggregate promise. Undoing it requires materialising the inputs back into attitudes and restoring the independent engine. I would reject this unless that architectural change is explicitly desired. Passing a batch of ordinary attitudes does not constitute this option.

3. **I choose B, with recovery designed alongside batching.** Notifications should accelerate reconciliation; losing the last notification must not prevent convergence. Keep desired and acknowledged progress durably, check authoritative inputs again after work, and provide an independent sweep. Keep reconciliation writes outside `read-order`, preserving F-OUT-3.

Validate the complete causal workload, not just deliveries per batch: repeat the measured burst, interleave a personal drag during a pass, drop the final notification, interrupt between commit and acknowledgement, and force stale-worker retries. Verify stored statements, both APIs, top testing and the already-open page.

Evidence that A meets an agreed freshness bound and stays comfortably within the event budget would change my choice. Evidence of batch-driven feedback still exhausting roots would require further delivery work, not a larger queue.

4. **A and B need neither a VISION change nor reduced personal control.** Preserve triage F-AGT-2’s drag, pin and score behavior; F-TOP-4’s labelled voice and lenses; and attitudes F-SAF-1’s immediate-caller grants. Silently forbidding approved self statements would narrow F-AGT-6. Skipping per-item checks would weaken F-SAF-1. C changes the architectural clauses named above.

## Tree
```
Q  How should triage's many derived statements reach the shared order in ranking, so that updates are not lost?
O1 One atomic call that replaces a producer's own agent set, in attitudes, wrapped by ranking with one order event; triage on top.
   changes: attitudes and ranking FUNCTIONAL/TECHNICAL/WIT, triage TECHNICAL. door: C. undo: remove the call while ranking does not use it; afterwards callers return to single calls, stored statements need no conversion.
   + a1 one event per changed set instead of one per statement; removes the measured amplification [both, facts, diagnostic: yes]
   + a2 a pass commits whole or not at all, so triage needs no partial-progress repair [claude, diagnostic: yes]
   + a3 follows attitudes V1, V6 and V7; no VISION change [both, diagnostic: no]
   - c1 a new public interface in two projects, costly to undo once used, and more work before the feature [both, diagnostic: yes]
   - c2 batching does not guarantee convergence: the last event can still be lost, and a pass computed from older inputs can overwrite a newer one; version checks or a later sweep stay needed [codex, diagnostic: no, holds for every option that states into ranking]
   - c3 a set call could remove or reveal statements that are not the producer's [codex, diagnostic: yes]. Evidence: the built call derives the exact agent voice from the host-authenticated caller, refuses `self` and shared spaces, bounds retractions to one first reference and the listed kinds, and checks grants on every touched subject; an adversarial review of it held.
O2 Finish the feature as built with single statements, its limits written down; or repair it with diffing, pending marks and version polling in triage.
   changes: triage TECHNICAL only. door: none. undo: revert.
   + a4 no new interface, soonest [both, diagnostic: yes]
   - c4 92 really different statements in the 40-write run keep their fan-out, about 276 deliveries from attitudes alone [both, facts, diagnostic: yes]
   - c5 a person's drag can be missed (triage F-AGT-2) and an open page can stay old [claude, facts, diagnostic: yes]
   - c6 two attempts to repair it inside triage made drops or read times worse [both, facts, diagnostic: yes]
O3 Ranking reads a computed input from triage, or scores blockers itself.
   + a5 removes most statement traffic [codex, diagnostic: yes]
   - c7 conflicts with ranking VB4, attitudes F-AGG-4 and triage V4 [codex, diagnostic: yes]
O4 Compute the unlocked value only when triage reads.
   + a6 no provider change, no statements for it [claude, diagnostic: yes]
   - c8 ranking's shared order would not hold the value, so two orders differ [claude, diagnostic: yes]
Positions, blind: party 1 O1, party 2 O1.
```

## Round 1: Claude
Strongest case for O2 (not my choice): stored statements and both APIs agreed after the burst; only a page that was already open lagged. One quiet change costs 35 of 256 deliveries. A single person on one board rarely makes 40 writes in seconds, so the limits are met by agents only, and a version poll on the page would hide most of it without any new public interface.
Rebuttal: judge and agent boards are the feature's own path (triage's vision has agents rate and compare), and a drag that is missed is a person's act, not a display delay.
Strongest objection to O1: c2. A set computed from older inputs can overwrite a newer one, and one event can still be lost. Accepted as a cost, and turned into requirements for the ranking wrapper and for triage: one pass at a time per board, inputs read again after a pass, and a page that finds an old order by its version.
Choice: O1, unchanged.
Strongest case for O3: ranking would always be fresh, with no statements to keep in step and nothing to retract. It fails on ranking VB4 and attitudes F-AGG-4. Strongest case for O4: no provider change and no event at all. It fails because the shared order would not hold the value.

## Round 1: Codex
1. **Strongest case for O2.** It keeps the repair inside triage, avoids two new public interfaces, and is easiest to revert. Diffing, serialized recomputation and polling could improve correctness without changing provider contracts. That is attractive if the feature can tolerate delayed convergence. But the measured 92 genuinely different statements still imply about 276 attitudes deliveries—already above the 256 limit, before other traffic. Diffing alone cannot make this workload reliable, and two local repair attempts worsened drops or reads.

2. **Strongest objection to O1.** Atomic replacement protects the output transaction, not the freshness of its inputs or delivery of its notification. An older pass can atomically replace a newer result; a lost final event can leave triage or an open page stale indefinitely. O1 removes the measured amplification, but that alone does not establish “updates are not lost.”

3. **O1’s cons.**

   - **c1 — Accepted cost.** Two public interfaces require design, compatibility work and lasting maintenance once consumers adopt them. The benefit justifies that cost because the measured overload remains after eliminating redundant statements. Keeping existing statement storage makes rollback cheaper, although it does not erase interface commitments.
   - **c2 — Still open and blocking an unconditional reliability claim.** Batching does not rebut this objection. Ranking already documents version polling for consumers without event subscriptions, and explicitly says its marks support equality comparison, not ordering (ranking TECHNICAL (`ranking/design/TECHNICAL.md:518`)). O1 needs equivalent convergence safeguards for the bridge and page.
   - **c3 — Rebutted for the bounded implementation described in the supplied evidence.** Its authenticated voice, refusal of `self` and shared spaces, first-reference/kind boundary, and checks on every touched subject answer the ownership objection. This is consistent with attitudes’ authenticated provenance and voice separation (store TECHNICAL (`attitudes/design/store/TECHNICAL.md:36`)) and stored-space/kind checks (store TECHNICAL (`attitudes/design/store/TECHNICAL.md:409`)). The rebuttal depends on preserving those checks through ranking’s wrapper.

4. **I still choose O1**, with the requirements below binding its implementation. No argument changes my choice. O3 contradicts ranking’s independence and the rule that outside values enter as stated attitudes (F-AGG-4 (`attitudes/design/aggregates/FUNCTIONAL.md:15`)); O4 leaves the shared order incomplete. O2 does not remove the demonstrated overload.

5. **Requirements for O1 to work.**

   - **Exact ownership and scope.** Ranking authenticates the upstream producer and preserves its distinct agent voice. Replacement covers only that producer’s statements for one ranking and the declared kinds. Omitted entries may retract only within that boundary. Grants cover additions, changes and retractions; caller-supplied provenance confers no authority.
   - **Whole-set commit.** Validate the complete request before committing. A failure leaves the prior set intact. Reject oversized requests explicitly; never truncate them. Equal sets produce no writes or notifications.
   - **Bounded notification work.** Ranking emits one order notification after a changed set commits, coalescing its direct notification and the corresponding attitudes echo. Verify total host deliveries—including downstream handlers—under the measured workload; one emitted event alone does not prove compliance with the cap.
   - **Freshness and recovery.** Serialize passes per producer/scope, detect inputs changing during computation, and prevent an older pass from overwriting a newer one. Track successful completion only after acceptance. Independently reconcile source state so a dropped final event is eventually repaired. Poll authoritative versions while pages remain open and reconcile on reopening. Human actions must refresh their resulting order directly, preserving F-AGT-2 (`triage/design/FUNCTIONAL.md:53`).

## The six conditions
1. Same option at the end: yes (O1, both).
2. Changes of choice explained: yes (none).
3. Diagnostic cons rebutted or accepted: yes. c1 accepted by both, c3 rebutted. c2 (batching alone does not guarantee convergence) stays open against any claim that updates can never be lost. It does not tell the options apart, since each option that states into ranking has it; it binds the next two slices as the requirements below.
4. VISION kept, no Door H: yes.
5. Deciding facts backed: yes, measured on the real host (triage#220, the investigation of 2026-12-28).
6. Steelmanned by a side that did not choose it: yes (O2 by both, O3 and O4 by Claude).

## What binds the next slices
- Ranking's wrapper: the producer keeps its own voice; only its statements for one ranking and the listed kinds; all or nothing; one order event per changed set, the echo from attitudes included; an equal set sends nothing.
- Triage: one pass at a time per board; inputs read again after a pass, so an older pass never has the last word; an order event during a pass is not dropped; recovery when the last event is lost; open pages find an old order by its version. Measured as total deliveries on the 40-write run.

Undo: until ranking uses the call, revert attitudes#243. Afterwards callers go back to single calls first; stored statements need no conversion.
