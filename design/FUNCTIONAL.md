# Triage: functional

What triage does, without technology. The terms of
`../attitudes/design/FUNCTIONAL.md` (its Terms) hold here.

## 1. Terms

| Term | Meaning |
|---|---|
| board | One triage: a space, its items, and its settings. |
| item | A piece of work brought in from a source, as a subject of type `item`. |
| source | Where items come from: a file the person picks (later also a GitHub repository). |
| order | The board's ranking of its items, from ratings, comparisons and deliberations. |
| top | The first three items of the order. |

## 2. Requirements

### 2.1 Items (serves V1)

- **F-ITM-1** The person makes a board from a source. Each entry becomes an item with a title, a body and a link back to the source.
  A markdown file's first level-one heading before any entry is its document title and does not become an item. When an entry carries its own web link, that link is its item's link.
- **F-ITM-2** Reloading the source adds new source items and marks removed source items as gone; attitudes on existing items stay.
- **F-ITM-3** Triage never changes the source.
- **F-ITM-4** A small export, kept outside the shipped mod, writes target work to a file triage reads, for one project or for every project of a collection at once: the unfinished parts of the collection's initiative ledgers, the stories in them that are not split into parts yet, the main-line items of each `factory/PLAN.md`, and the open issues not labelled upkeep. Each entry has a title, a body and a link to its line or issue. Work that is finished, dropped or parked is left out, as are upkeep issues, and a part and the slice that builds it are one entry.
- **F-ITM-5** An entry's body is bounded and escaped, so no body splits into extra items or changes another item.
- **F-ITM-6** From a board, the person can ask an agent to propose new work. Each proposal is a new subject with an agent-assisted draft in the person's name. The board shows pending proposals separately and links to Attitudes for the person to confirm or drop each one. Only a confirmed proposal becomes an item in the order and can be rated or compared; a dropped proposal leaves no trace in the order. The agent cannot confirm its own draft or change an existing item.
- **F-ITM-7** The person can add an item on a board in one step with a title and optional body and link. It is marked as made on the board, exists only on that board, joins rating and ranking, and survives a reload of the source. Invalid or oversized fields are refused before creating an item; provider refusals can be retried with the same item.

- **F-ITM-8** The person or an allowed caller, including a toolset agent, sets one board item to no status, start requested, in progress or done. The board keeps the newest status with the host-named caller and time; an unknown item or status is refused. Done leaves the order, worklist, top test and read-order but stays visible in the overview. Set back, it returns with its existing attitudes and question. Status survives source reload, including disappearance and return, and never changes the source.
- **F-ITM-9** The person or an allowed caller, including a toolset agent, states or removes that one active board item blocks another. Triage records the host-named caller and time. Self-blocking, cycles, unknown, foreign, done and gone items are refused when stating a new relation without changing the board. Removal also works after an item is gone. A done or gone endpoint makes its saved relation inactive until restored; hidden relations still count when checking a new relation for cycles and the relation limit. The saved relation survives source reload and never changes the source.

### 2.2 Rating and ranking (serves V1, V4)

- **F-RAT-1** A new board rates its items on importance and urgency with rating's Eisenhower preset, and effort as a cost dimension. The effort judge runs by default alongside the importance and urgency raters when an agent profile is chosen. Run until placed waits for all three dimensions. The person can add dimensions. Boards made earlier keep their saved dimensions.
- **F-RAT-2** The board shows each item's quadrant (do, schedule, delegate, drop) from importance and urgency, its effort, and its value ÷ effort score together. An incomplete score names the missing side. Earlier boards keep their saved score arithmetic.
- **F-RNK-1** The person and the comparer role can compare two items. The board's ranking takes each item's rating score as its prior, so the order uses both.
- **F-RNK-2** The order shows, per item, how sure it is of its place.
- **F-RNK-4** On a board with effort, a scored blocker gets its own value plus the value of every distinct, open, rated item it unlocks directly or transitively, divided by its own effort. A factor dimension multiplies the combined value. A descendant counts once for this blocker even if two paths reach it, and fully for each of its blockers; its rated value counts even when the person has overridden that descendant's score ratio. Done, gone and unrated descendants add nothing. A done item keeps its own prior. A person's score override stays as set on that item. Triage carries these priors into Ranking with no relation preferences: only the blocker's prior moves because of a relation. A blocked item keeps the place its own value gives it. The person's comparisons, pins and scores take precedence under people first, and people only leaves triage's voice out. Changed scores, effort, status and relations restate the affected values; an unscored item has no prior. Older boards keep their existing order.

### 2.3 The top (serves V3, V4)

- **F-TOP-1** When the top changes, triage opens a deliberation on each new top item, with the question "is this among the most important work now?".
- **F-TOP-2** A deliberation's answer enters the order as a rating on the dimension "holds up". An item the deliberation doubts can drop out of the top, and the item that enters gets its own deliberation.
- **F-TOP-3** An item leaving the top keeps its deliberation and its history.
- **F-TOP-4** Every value triage carries from one capability to another (score to prior, answer
  to "holds up") counts at once, with no confirmation. It is labelled as triage's own agent voice,
  never the person's, and names where it came from, so the person can open it in that capability's
  page. A lens of people only leaves it out. What the person states on the same item outranks it
  (F-AGT-2).

### 2.4 People and agents (serves V2)

- **F-AGT-1** On a new board the person chooses which roles run: rater, comparer, the deliberation's roles.
- **F-AGT-2** A new board defaults to people first, beside people only, agents only and both. The person can drag an item or move it with keyboard or controls: its two new-neighbour relations are stated in ranking as the person's and count at once. A drag states only the two neighbour relations; the item's earlier relations stay the person's, so the board may place it away from the drop point. The person can pin or unpin an item and score a dimension from the board, and each counts at once as theirs. Relations and pins constrain the people-first order while agents continue comparing, and a person's score decides its cell ahead of agents' ratings. Triage states as the person only what the person does on its own page. An arriving item stays below a pin; unpinning returns it to the underlying order.
- **F-AGT-3** One worklist merges the capabilities' worklists for the board, most valuable first: a split or divergent rating, a close pair, a crux. The board does not ask the person to review ranking's relation or pin disagreements.
- **F-AGT-4** When an agent's turn cannot start because its claim on an item is held, a batch skips that item and continues. When the participant's live-session limit is reached, the batch stops and says which board is blocked and that the person can start it again later. Other failures remain visible.
- **F-AGT-5** While the page stays open, the person can run the agents until every item is placed: rated, and in its comparisons.

### 2.5 Output (serves V1)

- **F-OUT-1** The person can copy the order as a list with links, to paste into a plan.
- **F-OUT-2** One overview shows every active item under the board's lens, with its status, who set it and when, place, sureness, quadrant, effort and value ÷ effort score. For an item with unlocked value it explains both parts, such as “value 3 + unlocks 9”. It also names active blockers and how many items the item unlocks. Done items are grouped below active items, apart from items gone from the source. An older board without effort keeps its own columns and says once that unlocked value needs effort scores.
- **F-OUT-3** A caller the person allowed, a toolset agent included, can read a board's current order in one call: each active item's id, title, link, place, sureness, status and ids of items that block it, under the board's default lens. Reading changes nothing a person or agent stated; triage may first update values it works out itself.

## 3. Journeys

**Alice triages the factory plan.** Alice makes a board from
`factory/PLAN.md` with 30 items and lets the rater and comparer run. After
three minutes every item has a quadrant and a draft order. The worklist
opens with "split on urgency: item 12" (two agents disagree). She rates it,
then compares the four closest pairs it offers.

**The top is tested.** The top three each get a deliberation. The proposer
finds a strong con for item 2: it depends on an unanswered question. Its
answer drops to 0.4, item 2 falls to fifth, item 4 enters the top and
gets its own deliberation. Alice copies the order into the plan.

## 4. Later

- Items from GitHub issues.
- A team triages one shared space.
