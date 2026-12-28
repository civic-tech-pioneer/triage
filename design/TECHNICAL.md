# Triage: technical

How triage does what `FUNCTIONAL.md` says. It calls `../attitudes` and
three capabilities through their interfaces, carries values between them
(section 2), and computes one aggregate of its own.

## 1. What it owns and what it calls

Realises: –  the split of ownership between triage and the capabilities it calls (V4).

Triage is a `watane:host@0.2.0` mod: its world imports the 0.2.0 host,
rating 0.3.0 and the 0.2.0 interfaces of attitudes, ranking, deliberation and agent sessions,
from the provider set pinned in section 6. Its calls
are async.

| Part | Owner |
|---|---|
| items as subjects of type `item`, from a source, and their blocker graph | triage |
| the board's settings (source, dimensions, roles, lens) | triage, private storage |
| scores, splits, quadrants, the rating worklist | `../rating` |
| the order from comparisons and the stated prior, the comparison worklist | `../ranking` |
| the answer and cruxes of the top items | `../deliberation` |
| the score-to-prior, blocker-to-preference and answer-to-rating attitudes, the merged worklist | triage (section 2, section 3) |
| agent proposal requests, saved subjects and confirmation gate | triage with `mods:agent/sessions` and Attitudes (section 4) |

`read-order(board)` exports the current order through one call. It uses the board's stored
population, reads rating scores and ranking standings for that board, and returns active placed
items in standings order followed by active unplaced items in board order. Each row has item id,
title, link, status, a one-based place (none for an unplaced item), and sureness ("not placed yet" for an
unplaced item). It returns no bodies. Both provider reads must succeed before any rows are
returned. The call writes no state or provider data (F-OUT-3).
Each row also lists the ids of its currently active blockers, so a caller can find work free to start in one read.
Under the people-first lens, a ranking row is placed when it has a fused score,
ranking marks it `sure`, or its `places` include the person's current place
(`self`, place above zero) from confirmed relations or pins. Triage keeps
ranking's order for those rows in the board, top-three test, and `read-order`.
A new board with no scores, relations, or pins remains unplaced and opens no
deliberation question. The page still gives unplaced rows move and pin controls.
The saved board lens also keeps the selected basis; absent basis on an older
call or board means `both`.

**Board status (F-ITM-8).** `set-status(board, subject, status)` accepts `none`,
`start-requested`, `in-progress`, or `done` for an item registered on that board,
including a source item currently gone. It stores the host's `caller.who()` and
WASI wall-clock milliseconds. The status map lives under `board-status:<board-id>`;
whole-board saves never serialize it. Every board read loads that key, and `get`
rechecks it after provider awaits before returning. A status set during an old
`get`, change handler or import save therefore survives. The active status is
null in `get` and `read-order` when absent or set back to `none`; `get` keeps
that last change separately as `set-back` so the page can show who set it back
and when. Invalid status and foreign or unknown item are refused before a write. No status is sent to another
capability. Done items are filtered at triage's order, worklist, top and read-order
boundaries. Their ratings, relations, pins and question remain in the providers.
The page names a gone source item separately from done and gives done items a
closed overview group with a Set back action. Crossing into or out of done
starts the top test in a detached async task after the status commit; a slow or
refused deliberation cannot delay or fail `set-status`. The task emits a later
board event when it finishes.

**Board blockers (F-ITM-9).** `set-blocker(board, blocker, blocked, present)` stores or removes one directed relation. The key `board-blockers:<board-id>` holds at most 1024 relations, independent of whole-board saves. The host supplies caller and wall-clock milliseconds. A read after provider awaits reloads that key, so late status and blocker changes survive a stale board response. The writer refuses unknown, foreign, gone or done items when stating a new relation, self-blocking and any relation that closes a path back to its blocker. It checks the full saved graph, including relations hidden while an endpoint is done or gone, so a restored endpoint cannot reveal a circle. The refusal identifies a hidden relation and why it is hidden. The conflict-checked state commit prevents two simultaneous writes from both making a cycle. Errors carry item ids; the page renders titles. Removing an absent relation or one with a gone endpoint succeeds; restating an existing relation with an inactive endpoint leaves it as is. An active restatement updates its caller and time. Done and gone endpoints make a stored relation inactive until they return. The board view lists active relations with caller and time; `read-order` lists active blocker ids. No relation changes a rating, order, top test or source.

## 2. The flow

Realises: F-RNK-1, F-TOP-*, F-AGT-1

```
source ─► items ─► rating scale (importance, urgency, effort, holds up) ─► scores
                                                                     │ triage states
                                                                     ▼
              ranking (comparisons + prior) ◄──── ranking.prior per item
                    │ top 3
                    ▼
              deliberation per top item ─► answer ─► triage states
                                                     rating "holds up"
```

The capabilities never read each other. Triage states carried values through
ranking's `prior-as` and rating's `rate-as` with voice `agent`; the providers
name the immediate caller as `local/triage`. The score source is
`rating scores@1 <scale>` (on an effort board followed by `; own <milli> + unlocks <milli>`) and the answer source is `deliberation answer@1
<question>`. These values count at once and stay outside people-only. A
person's own stated value on the same item wins under people-first:

- **Score to prior.** On rating's `scores-changed`, triage reads the
  scale's scores under the board's lens and states, through ranking's
  interface, `prior-as` for each item. A missing score retracts triage's prior. New boards use
  `round(1000 · score / (1 + score))`, so value equal to effort sits at 500
  and reciprocal scores sit equally far above and below it. An override
  is treated as a ratio in milli units. Boards saved before this change keep
  `1000 · score / 9`, or their former override mapping. The board stores a
  flag when first made; old records default to the former mapping. An item without a score gets no
  prior.
  For a board with effort, active blocker relations extend the numerator with the value of each
  distinct reachable, active, rated item. Triage rounds Rating's decimal value, factor and cost to
  thousandths once and computes `(own + unlocked) · factor / cost`; the integer prior is
  `round(1000 · weighted / (weighted + cost))`. A missing cost uses one, as the displayed
  ratio does. An override is a ratio and bypasses the addition on that item, while its rated
  value still contributes to its blockers. A done, gone or unrated item contributes zero;
  inactive edges stop reachability. Triage states each active edge through Ranking's `prefer-as`
  as one agent opinion (`a` above `b`) and retracts it when the edge becomes inactive or is removed.
  A preference can place an unscored blocker without giving it a prior, and can lower the blocked
  item beyond its plain rating score; the overview's `blocked by` relation explains that effect.
  One graph is built per bridge pass. Before calling Ranking, the bridge saves its intended
  priors and preferences with pending markers in the board; it clears a marker only after
  Ranking accepts the statement. A retry restates pending intents. An item with an accepted
  prior keeps its last accepted parts and ratio while a new prior is pending; an item with
  no accepted prior shows no unlocked part. Retractions remain recorded until Ranking accepts
  their removal. The bridge saves the batch intent and then the accepted results once per batch.
  If a newer pass saves its results before an older pass tries to save, the older pass marks its successful statements or
  retractions against the current board for the next bridge to repair. A prior whose milli has
  not changed is not restated just to update its source; its recorded parts and ratio move
  to the current carried values, while Ranking's source may lag. A kept board with an old
  prior records its plain parts until a changed value is accepted. Done items leave the visible order and triage retracts their own agent prior, then
  restates it if they return. Status and blocker writes answer after their state commit and
  trigger the bridge in the background. A refused bridge is reported in the board's provider
  notice and retried on the next open or provider event. A page rating waits for Rating's
  score and that item's own Ranking prior; its blockers' changed priors settle after the reply.
  Immediately after a set-back,
  the person sees the saved status and Rating's row as it stands then; a still-running
  top answer can change that row on its later event without changing the saved status.
  The plain own value of an item without earlier accepted parts uses the same milli precision
  as the accepted row, so a set-back alone does not change it.
  When an item becomes done, the visible order omits it immediately; the newly exposed
  top can briefly appear without a question. The background work opens that question
  before the slower Ranking bridge, then tests the top again after the bridge can move it.
  Each bridge reloads board
  status and relations after Rating's awaited score read. A board worker runs the bridge,
  top test, legacy refresh and page notice after a committed change. It starts a detached
  first pass half a second after the last request in a rapid relation burst, or within two seconds
  of the first waiting request while writes continue. Each worker makes one pass and ends.
  The first request during a pass starts a detached waiter from that request's own host call;
  later requests only combine their work bits. When the current pass releases the gate, that
  waiter claims at most one more pass with its own event-delivery budget. An order change during
  a pass requests a top test and page notice, including a person's pin or comparison. Provider
  event handlers enqueue work and answer without
  waiting for a worker they did not start. A pass that changes nothing sends no page event.
  An unchanged top answer or provider issue makes no board write.
  The settle gate saves duplicate work; it does not make overlapping bridge statements correct.
  A five-second lease lets the next read or event recover after a cut,
  and a newer worker's lease cannot be cleared by an older worker. Its scheduling record
  uses a separate state key, so it cannot rewrite items during a source reload. A read under
  another lens starts no settle.
  A top test can finish after a source reload. Its saves merge only changed
  question, ungoverned, answer, held and holds-up fields into the current board, so a late provider reply
  cannot restore an item that the reload removed.
  A background top test retries a state conflict without recording a busy alert; a test
  the person explicitly started still reports its failure.
  An earlier event's late reply uses
  the newer graph. A source removal retracts preferences touching an item before removing that
  item's Ranking entry, and saves the retracts before removal so a retry resumes. An absent
  prior or preference counts as already retracted. A board without effort keeps its prior mapping
  and has no blocker preferences. The Ranking comparer role states in its distinct
  `agent:local/ranking/comparer-<profile>/<profile>` voice, while triage's preference uses
  triage's distinct delegated agent voice; stating or retracting a blocker pair cannot replace
  that comparer answer.
  A kept board recognises a person-confirmed old score prior only when its source is exactly
  `<triage host identity>: rating scores@1 <this board's scale>`. The scan, later refresh and
  reclaim check share this rule. It checks the person under a population-both, basis-both lens.
  A bridge cache records a score or answer only after its provider accepts the statement;
  a refused replay remains retryable on the next open. The board remains readable and reports
  the refusing provider, with an Attitudes access link for permission failures.
- **Answer to rating.** On deliberation's `changed`, triage reads the
  question's answer and rates the item on "holds up" (VALUE, weight 1;
  the board's scale names the bridge voice judge of that dimension),
  milli `1000 + 8 · p` for an answer of `p` per mille. Items never put to a
  deliberation stay unrated on "holds up", which rating leaves out of
  their score (rating `F-RAT-2`). For the same reason this
  bridge states through rating's `rate-as` with basis `assessment`. Triage
  gives its host-provided mod identity only the "holds up" dimension to judge. A changed answer
  replaces its prior statement. It reads the answer and section 3's cruxes
  under deliberation's full lens. The dimension is added when the first answer
  arrives; no ordinary rater role is configured for it.

**Opening.** After an import, on ranking's `order-changed`, and on
`test-top`, triage takes the first three items of the order under the
board's lens and opens a deliberation on each that has none: C4's
`open(space, item, none, ["This is among the most important work now."])`,
the item as subject (so deliberation needs the participant's read grant on
triage's item kind) and that one position as the root whose credence is
`p`. The first opened question causes Deliberation to declare `judge-claim` and `judge-edge` in Attitudes. For a Judge board, Deliberation waits for those roles and retries its judge step after the owner enables both roles in that space; no further triage call is needed. The board's Judge choice is saved on creation and governs only its own questions, so a board without Jev configured has no Jev judge even if the space has those roles enabled.
The board view's `tested.judge-waiting` field reads Deliberation's question scoped impressions and marks a Judge row until Jev speaks; a failed Deliberation read leaves that advisory field false. The briefs' "no WIT changes" yielded to the deputy's waiting-row ruling.
Right after each open, triage `govern`s the question with the roles the board names
(`proposer`, and `judge` as `jev`; F-AGT-1). The question is kept per item
and never removed, so an item that leaves the top keeps its deliberation
(F-TOP-3) and one that comes back re-enters its own, never a second one;
C4's `open` is idempotent per subject as well. A refused `open` or `govern`
never fails the import: the board keeps it as `test-issue`, and `test-top`
retries. A question whose `govern` was refused stays in the board's
`ungoverned` set (it is not opened again); each `test-top` governs it again,
and `test-issue` clears only once none is left.
If opening a later item is refused mid-pass, items opened earlier in that
pass may stay ungoverned until the next `test-top`, which governs them (the
`ungoverned` set).

**Carried values and the order.** A stated "holds up" rating changes the
score, whose stated prior changes the order without another confirmation.
Drafts from older releases remain pending in Attitudes. A board saved by the
older release replays its current bridge values once as triage; previously
confirmed values remain the person's until that person uses the board's
reclaim control for priors or Attitudes for "holds up".

This settles without a fixed point: an item gets at most one deliberation,
opened when it first enters the top (F-TOP-1), and its "holds up" rating
moves only when that deliberation's answer does. The set of deliberated
items only grows, so the top settles after at most one pass per item.

## 3. Its aggregate

Realises: F-AGT-3

`triage.worklist` v1: the union of the three capabilities' worklists for
the board, each item's priority normalized to [0, 1] by its own capability
(rating's per-mille priority is divided by 1000; ranking's maximum 10000
is divided by 10000), emitted as per-mille. F-AGT-3's rows come first: rating's
splits and divergences, ranking's close pairs when offered and deliberation's cruxes, ordered by
priority; the coverage rows (rating's `rate`, ranking's `cover`) follow, by priority.
Ties are broken by item position in the order. Triage reads ranking's ordinary
coverage rows with taker `triage`; the board does not read or
show ranking's personal review questions. The pinned ranking counts a taker's
own comparisons for coverage. Triage does not compare in the `triage` voice, so
its `next-pairs` rows remain `cover` and no close-pair rows reach this board.
A rating row's reason starts with
its dimension's name (`importance: …`), so one item's rows per dimension differ.
Rating's rows for "holds up" are left out: the deliberation stands for that
dimension. Deliberation's part is each tested item's cruxes (C4 `cruxes`,
the lens of section 2): need `crux`, reason the node's text, priority its
value of information divided by 2 (at most 2 for one root), so in [0, 1].
Claims (attitudes `F-WRK-3`) are the foundation's.

## 4. Sources

Realises: F-ITM-*

| Source | Read as | Grant |
|---|---|---|
| a markdown file | one item per top-level list entry or heading | a file the person picks |
| exported target-work file | one item per entry in a versioned JSON object | a file the person picks |
| GitHub issues (Later) | one item per open issue | network: `api.github.com` |

The target-work export (`scripts/export_target_work.py`, unshipped, Python 3.11 or later) reads
plans and ledgers from local checkouts and open issues through `gh`, and writes one UTF-8 JSON
file outside every repository it reads. It has two forms:

- `--collection <watane-mods checkout> --output <file>` exports every project that the checkout's
  `projects.toml` lists and does not mark `archived`, and the ledgers in its `initiatives/`. It
  reads the files as they are on disk, so the checkouts are pulled first.
- `--repo <owner/repo> --plan <PLAN.md> --output <file>` exports one project's plan and issues.

The file's `format` is `triage-target-work-v1`; `entries` is an array of objects with string `id`,
`title`, `body`, and `link`. A plan or ledger entry's link points to its line on main, an issue's
link is its own web URL.

| Entry | Id with `--collection` | Id with `--repo` |
|---|---|---|
| ledger part, or story without parts | `ledger:<ledger>:<part or story id>` | none |
| plan item (`## Slices`, `## In flight`, `## Sketched`) | `<project>:plan:<slice>` | `plan:<line>`, with the slice when several share a line |
| issue | `<project>:issue:<number>` | `issue:<number>` |

The collection's ids hold no line number, so an item keeps its attitudes when lines move. The two
forms give different ids: a board stays with the form it was made from. A ledger row is finished
when its status, outside parentheses, has a clause that starts with done, built and a date,
dropped, parked or no longer needed. A plan item is left out when a ledger names its slice, when
its heading names an initiative part, or when `factory/DONE.md` has it as a heading. A ledger row
with another number of cells is skipped and named on standard error.

The export excludes upkeep work and truncates each body to 4096 characters before JSON encoding.
The parser accepts this version only, treats every body
as data, and uses the entry id and source label for stable subject keys. It rejects duplicate ids
and malformed entries. This format is local to triage, so a later exporter can change it with the
parser in one slice.
The export bounds each body, not the whole file; dozens of hostile open issues can push it past the source size limit, and the person recovers by labelling or closing them.

**Proposals (F-ITM-6).** A board request sends one text input to the pinned
`mods:agent/sessions.role-turn(key, profile, text)` call. The page supplies a
per-request key; the person supplies a permitted tool-less profile and a prompt. Triage prefixes the
board id to the role-turn key, so it cannot replay a turn onto another board.
A retry after a refused grant or commit conflict reuses that key; an invalid
answer or changed input starts a fresh key. Role failures cross as `role_turn:<variant>:<cause>`, where
the variants are `not-allowed`, `refused`, `unavailable`, `failed`, and `unreadable`.
The answer is a JSON array, optionally in a `json` code fence, of at most five
objects with only `title` and `body` strings. A title must contain non-whitespace text,
have no format or invisible characters, and is at most 200 characters; a body
is at most 4096 characters and 8192 UTF-8 bytes. The answer
is limited to 32 KiB before parsing. Triage rejects the whole malformed answer
before making any subjects. Each valid
title is trimmed before the subject is allocated. On an older board, triage
checks the proposal read grant before spending an agent turn; an ungranted ask
returns `not_granted` without making a subject or proposal row. The person
approves the grant in Attitudes and asks again. Each valid entry becomes a C1
`item` subject and a draft of triage's owned
`triage.proposal` kind, with value byte `1`, in the person's name. The subject
is stored on the board before the draft call so a refused draft can be retried
without allocating another subject. Triage reads its own kind's C1 `history`:
`pending` stays in the proposals list, `declined` leaves it, and `confirmed`
allows registration with rating and ranking. No agent response or local board
flag can substitute for C1 confirmation. The page links to Attitudes with the
board space and `#drafts`. A confirmed proposal has a private key outside the
source keyspace. Reload reconciles source entries without removing proposals,
and neither route writes the source. The UI renders titles and bodies as text;
the copied order escapes markdown labels as for imported entries. The
participant must grant triage its proposal kind as well as `item` in C1. The view
uses `pending` for a draft awaiting a decision and `not-sent` for a refused draft;
a later get retries a `not-sent` row using its saved subject when a draft fails
after a granted ask. A confirmed proposal
is no longer in the proposals list and enters the order; a declined one is hidden.
Board items expose `proposed` so the page can label accepted agent work when a
source item has the same title.

Only triage's page may call `open-board`, `reload`, or `continue-import` to
change a board's items.

**Items made on the board (F-ITM-7).** `add-item` takes a title, optional body
and optional web link (empty strings mean absent). The page caller must use
`page` identity. Title and body use the proposal field bounds; a link is at most
2048 bytes and, when present, is an HTTP or HTTPS address without whitespace or
control characters. Triage trims the title, creates an `item` subject, and
saves it under a private `board:` key before calling both Rating and Ranking.
A refused provider call leaves that subject pending but hidden from board views
and reads. `add-item` retries every pending board item before proceeding;
`continue-import` advances the source import before its retry. An add with the
same fields returns its original subject,
including after a continuation completes its registration. Only registered
items are marked `made-on-board` in the board view. Source reconciliation excludes
these keys, so a reload leaves them active and never writes to the source.
A refused item is added once access returns when the person returns to the page,
also when the person retries with edited fields. The page keeps the refusal notice
until a read shows the registered item, then shows Added. `continue-import` returns
the first error. A provider that keeps refusing
one pending item can still stop later `add-item` calls on that board.

Triage hashes the source and entry's stable id (heading text or issue
number) into a private key-to-subject map. The first level-one heading before
any entry is the document title and is skipped; other headings remain entries.
An item's title is that text as a person reads it: link and image text kept,
their targets, emphasis, code marks and a heading's closing hashes dropped;
an entry with no such text is not an item. The key stays on the raw text, so a
reload keeps boards made before.
An item links back to its line (`<source>#L<n>`): with a web address as the
source label the page opens it in a new tab; a file on the device shows the
place as text, since the page cannot open it. C1 allocates the subject id; a
reload uses the map to keep that id and every attitude on it (F-ITM-2).
The file is parsed in one call, then triage registers items in batches of at
most 30, the first during `open-board` and the rest through `continue-import`;
the page finishes those calls before showing the
board. A page visit stops after 1024 non-true `continue-import` replies and
reports the import as incomplete; reloading the page resumes it. This cap
counts healthy progress too. The import status shows no count because a
non-true reply does not prove that an item registered. Each
allocated key and subject is saved before provider registration so
a failed grant resumes the same item on retry.
Opening a board sets up rating's scale and ranking's ranking, and registers an item with
both, even when one of them refuses: each provider declares its kinds on that call, so one
approval round in Attitudes covers all of them, and the call returns the first refusal. The
page tries a refused Create board again when the person comes back to it (section 5).
The new scale opens Rating's Eisenhower preset with a third dimension, effort
(COST, weight 1000). A retry fills missing default dimensions without dropping
ones already present. With a rater profile, importance and urgency use opinion
rater roles and effort uses an assessment judge role. A saved board reuses its
scale and never gains effort merely by loading or reloading it. `get` relays
Rating's score, cost, missing sides and quadrant; Rating computes the quadrant
from importance and urgency under the same lens.

Private state keeps an ordered `board-index` of board ids, spaces, sources and provider ids,
and a `board-state:<id>` value for each board. The first write on a home with the legacy
`boards` array copies its boards to these keys in one commit; the old array remains as a
backup. Later changes to one board commit only that board's key unless its header changes;
a changed header rewrites its index entry in the same commit, and adding a board extends
the index. Provider change handlers use the index to find matching boards before reading
their state, so an import in one space does not repeatedly read or rewrite other boards.

## 5. Parts

Realises: F-RAT-*, F-RNK-1, F-RNK-2, F-RNK-4, F-AGT-1, F-AGT-2, F-AGT-4, F-OUT-1, F-OUT-2, F-ITM-6, F-ITM-7, F-ITM-8, F-ITM-9

- Logic: sources, the board, `triage.worklist`, proposal subjects and the confirmation gate.
- Board detail: `inspect-ratings(board, subject)` checks the subject is an active board item, then calls rating `inspect` for each dimension and returns the current stated ratings and pending drafts with dimension, author, voice, basis, state, value and source. The page shows these through the kit table; the host-derived triage voice identifies its carried answer rows. The order can compare any two active items, and marks changed positions for about 1.5 seconds; motion follows reduced-motion preferences.
- Page: built from the attitudes UI kit (`../attitudes/design/store/TECHNICAL.md`
  section 6): the board (quadrants, order with certainty, top with each answer),
  the merged worklist, the shared kit's lens switch and the proposals list.
  Its overview table lists every active item under the board's lens, with place,
  sureness, quadrant, effort and value ÷ effort score, plus status, caller and time. An effort
  board's rating row includes the last `own-value`, `unlocked-value` and ratio recorded after
  Ranking accepted triage's prior for the explanation below a score. A pending bridge shows
  the earlier plain score or accepted parts, never a new part inferred for display. Under
  people only the row shows no unlocked part and the plain Rating score;
  a board without effort keeps its columns and shows one effort prerequisite line when it has
  blockers. The table uses the kit's row rules within one
  panel, with quadrant, effort and score pills. Older-board value notices appear
  just below the board toolbar, before the add-item and overview panels. At 375 px it scrolls sideways
  while the title cell wraps.
  A new board saves `people-first` as its population; older boards keep their
  saved population. Drag or the order row's keyboard and move controls send the
  new predecessor and successor to `move-item`; triage checks that they are
  adjacent in the current order without the moved item and states
  `prefer-as(predecessor, item)` and `prefer-as(item, successor)` through C3.
  A drag states only the two neighbour relations; the item's earlier relations
  stay the person's, so the board may place it away from the drop point.
  Pin and unpin call C3 `pin-as`; score calls C2 `rate-as`. A refusal to
  state as `self` leaves no draft and points to Attitudes. None changes a source.
- Grants: calls to `attitudes`, `rating`, `ranking`, `deliberation`, `mods:agent/sessions`; their
  events; private storage; for GitHub issues (Later), the network grant above.
  Triage subscribes to rating's `scores-changed` and ranking's `order-changed`
  and emits `board-changed` for its page after recomputing the bridge, and to
  deliberation's `changed`, after which it bridges the answer.
  The page gets the next pair from ranking's `next-pairs`, then awaits one
  `role-turn` with that pair named. Each rater likewise awaits one rating
  `role-turn`. Triage's `run-comparer` takes a `skip` list of pair IDs and selects
  the first pair outside that list; role-turn failures cross triage's boundary
  as their WIT variant names, with `claim-held:<pair>` for a held comparer pair.
  A dropped page call cancels its turn and releases its claim;
  after a reload the person starts the batch again. There is no completion
  retry or per-board pending-turn storage.
  The batch runs show their progress (n of N) and end with what they did, or
  that no pairs are left. Each batch awaits one turn before starting the next.
  Run until placed traverses each active item and rateable dimension with enabled raters, then
  awaits comparer turns until no pair remains; it refreshes the board and reports completion only
  when the order has no unplaced items. It uses the same progress line and failure handling as
  the bounded batches, while the page remains open (F-AGT-5).
  A `claim-held` failure skips that item and continues; `session-limit` stops
  the batch and names its blocked board with an invitation to start again later
  (F-AGT-4). Other failures remain visible. A participant holds at most four
  live agent sessions (agentic-harness 9.5, Slots).
  The page allows one board `api.get` at a time; refresh requests made during
  that read coalesce into at most one queued read. This keeps an import refresh
  and a nearby `changed` event from overlapping under host 0.2.0.
  The page finds its board through the logic: mod windows keep no browser
  storage once closed (watane app, mod windows are private), so the page calls
  `list-boards` (id, space and source of each board triage holds) on load: a
  kept board stays shown, else the newest; with more than one, a Board choice
  lists them all and switches between them. The order lists every active item: the placed ones as ranking gives them, then
  the items not placed yet, with a note on how they get placed. A loaded board
  sets the form's space and source label. A Create board refused with
  `not_granted` names the space to approve and is tried again, without a click,
  when the person comes back to the page. The page keeps that request in the
  browser's storage, so a reload tries it again too; when the browser refuses to
  keep it, the notice says a reload loses the request, and a reload drops the
  notice with it (#71). A failed load of an older board can prevent retry of a
  saved pending board after reload (accepted, Decisions). A board grant notice is
  checked again when the person comes back to the page, since no event tells the
  page that Attitudes approved; a refused board load names all four mods the
  board reads.
  An unavailable deliberation is explained in plain language. A later board
  grant notice replaces the old Test top action error so only one alert shows.
  A Test top while the board itself cannot be read can show the stored
  deliberation notice instead of the board grant notice (accepted, Decisions).

## 6. Tests

Realises: –  how the requirements above are tested.

Contract tests fake the three capabilities: a reload keeps attitudes, a top
change opens exactly the new deliberations, a score change restates the
priors, a low answer drops an item out of the top and its successor gets a
deliberation, the merged worklist order.

**Provider interfaces.** `wit/deps/` holds copies of the providers' interfaces (attitudes,
rating, ranking, deliberation, agent, and through them system-one, gateway and vault),
the host's, `watane-workflow`, and the WASI 0.3 packages. They are
what `watane-dev add` writes from the exact provider set pinned in `provider-wit.yml`,
with the watane-dev that triage's CI pins (`factory-ci.yml`, host 0.2.0).
The provider pin moves only explicitly, so a provider's `main` moving does
not break every triage PR. The background top test uses the imported
`wasi:clocks/monotonic-clock` for 20 ms pauses between `conflict` retries,
up to three attempts after status is committed (P3.2).
`scripts/provider_pins.py` materializes the set for both the drift job and the item-read proof
job (`tests/regress_S345_triage_item_read.py`); `scripts/provider_wit.py --write` refreshes the
copies, and without `--write` checks them, failing with the name of each provider whose copy
drifted. CI runs the 300-item board (import, load under both lenses, refresh after
a confirmed rating) against the pinned provider set. The S613 proof runs Deliberation with the pinned System One scripted fake, checks space-scoped judge grants and the confirmed answer-to-rating bridge, and never needs a Jev key.

The kept ST14 slow proof compares a fresh 30-item page import with one after
16 spaces holding 30-item and 10-item boards. It reports both times and the
`open-board` share, and guards the built-up import at 4.7 s: twice the slowest
of three CI runs on watane v0.2.0 with the fixed provider pins. CI measured
fresh → after 16 spaces at 0.58 → 0.83 s (`open-board` 0.42 → 0.63 s),
0.94 → 1.34 s (0.71 → 1.08 s), and 1.36 → 2.35 s (0.92 → 2.06 s).
Two of three runs met the 1.5× ST14 target; one did not (1.73×).
A local S607-style call probe on the same pins measured `ranking.add` at
0.240 → 0.319 s and `rating.add` at 0.235 → 0.311 s, fresh → 16 spaces.
Both provider calls still grow with other spaces; the 1.5× story target remains open.

S629 user-sim medians on the same providers (8 items, 6 scored, four runs): `rate`
0.242 s versus 0.077 s on origin/main (3.1×). Since S640, `rate` also waits
for Rating's score read and the rated item's own Ranking prior; on a quiet
board the round 3 measurement was 0.54 to 0.63 s. `rate` until a prior moved
0.248 s versus 0.166 s (1.5×); `add-item` 0.219 s versus 0.118 s (1.9×).
Main's 0.166 s includes confirmation of a score draft, while its prior remains a draft.
The round 4 40-item judge-board probe measured 0.34 s for a rate on a heavily blocked item
while an agent wrote relations and statuses; that run still reached the host event limit.

## 7. Known limits

Realises: F-AGT-2, F-AGT-3, F-AGT-4, F-TOP-1, F-ITM-1

- **Ranking close pairs on the board (#189).** The pinned ranking counts a taker's
  own comparisons for coverage. Triage uses taker `triage` and makes no comparisons
  in that voice, so its worklist offers only ranking `cover` rows. The board does
  not show ranking's personal review questions. F-AGT-3's close-pair outcome waits
  for a provider call that can count the person's comparisons without exposing
  those questions to another mod.

- **Sessions can block another board.** The session limit belongs to the
  participant across boards and mods. Live turns on board A, or in other mods, can fill it; a
  run on board B then receives `session-limit`, even though B starts its own
  raters one at a time. Triage names B and stops that batch (F-AGT-4).

- **Two pages that continue the same import at once.** Their `continue-import`
  calls can race on the commit of triage's own `boards` state. Triage returns
  `conflict` for that case, distinct from `state_unavailable`; the page retries
  the failed import step once from the latest board state. A second conflict
  says the board is busy and invites another try. Each state write is explicitly
  committed before the next awaited provider call. With ranking S544, S559 and
  scoped writes pinned at `214b2506`, concurrent continuations finish and
  subsequent board reads do not keep a `ranking-index` conflict until reload (ranking#131).
  S559 also avoids an `order-changed` flood on a built-up stack. A retried step
  can still leave an orphan attitudes
  subject if its commit conflicts after subject creation; the board and
  ranking remain consistent, but that subject is not reclaimed.

- **Provider fake arguments are not observable in contract tests.** Contract tests
  cannot see the arguments sent to provider fakes; the one-line wrappers'
  arguments are pinned only by review. Refusal contracts do catch
  omitted real provider calls.

- **Provider reads still cost the whole space.** Rating reads no whole space per
  entry, so a 300-item board imports, loads under both lenses, and refreshes
  after a confirmed rating. A read in a space with many attitudes still costs
  time in proportion to the whole space, until attitudes shards its space reads
  per subject (attitudes#35).
- **Stored lens during a switch.** The page follows the board's stored population
  except while a `set-lens` request is in flight.

- **Deliberation needs a read grant on items.** C4 opens an outside subject only
  once the participant approved deliberation's read of its kind; without it the
  board shows `not_granted` and "Test the top again".
- **A home's first board needs two approval rounds.** Rating and ranking declare their read
  of triage's item kind only once their scale and ranking exist, so on a home where no board
  was made before, the second attempt asks for those reads (three attempts in all). A new
  space on a used home needs one round. So the Attitudes page
  shows ranking's and rating's read of `local/triage#triage.item` only in the second
  round; there it can be approved (#60, checked by
  `tests/regress_S345_triage_item_read.py`).
- **The page links to one question.** Tested rows and cruxes link to Deliberation
  with `?space=&question=`; Deliberation reads both parameters.

## 8. Open questions

Realises: –  the questions the human answers.

- **Q1 Bridge voice under a lens.** Settled for this slice: the bridge is
  the provider's `agent` voice for `local/triage`. People-only leaves it out;
  people-first prefers the person's own value. The bridge reads under the
  board's saved lens as before.

## 9. Security boundaries

Realises: F-TOP-4, F-AGT-1, F-AGT-4, F-RAT-*, F-RNK-1, F-OUT-3, F-ITM-6, F-ITM-8

The section `factory/config.toml` `boundaries` names. It restates what the code already does and
must keep doing; it adds no promise beyond sections 2 and 5.

1. **Read authority.** Triage reads attitudes only through rating, ranking and deliberation, whose
   own checked C1 reads decide what comes back (their `scores`, `worklist`, `inspect`, `answer`
   and `cruxes`, under the board's lens); its direct attitudes calls declare its kinds,
   register item subjects, draft proposals, and read history of its own proposal kind.
   Whatever the board shows, bridges or emits (`board-changed`, the
   merged worklist, `inspect-ratings`) comes from those returns, scoped to the board's own space,
   scale and ranking, and `inspect-ratings` answers only for an item that is active on the board
   (`item_not_on_board` otherwise). A space the caller cannot read is never named or counted.
   Files: `logic/src/lib.rs` (`bridge`, `bridge_answer`, the three change handlers,
   `inspect-ratings`, the worklist), `logic/src/ranking_adapter.rs`,
   `logic/src/deliberation_adapter.rs`.
   `read-order` also crosses this boundary: it must complete both checked rating and ranking
   reads under the saved lens before returning active board items. Its rows carry only item ids,
   titles, links, places, sureness and status, so this call avoids returning bodies.
   Not protected: a toolset agent with the host's token reads every board triage holds;
   the grant is the providers', per space. Board ids can be worked out from space and source,
   and `list-boards` also names them. Withdrawing a read kind not needed by rating or ranking
   for their own checked reads (for example `subject.item`, `rating.cell`, `ranking.tier`,
   or `triage.item`) can still leave titles and links readable as unplaced rows.
   Not protected: the page alone sets an item's link; `copy-order` does not
   escape markdown punctuation in that link. A JSON source already accepts
   arbitrary links, so a crafted link can change markdown pasted from the
   person's own clipboard.
   Files: `logic/src/lib.rs` (`read_order`, `order_entries`).
   A proposal declaration reads `triage.item` as well as `triage.proposal` because history resolves both kinds.
2. **Who states.** Only triage's own page may call the exported `rate`,
   `prefer`, `move-item` and `pin` paths that state as `self`. Internal bridges
   state as `agent` through the providers and name their score or question
   source. `self_state_not_granted` leaves no draft. Ranking and rating trust
   triage's assertion that its page action was the person; the host checks only
   the immediate mod caller. `use-triage-values` is page-only and retracts
   only stored prior subjects that the old bridge left stated as the person.
   This "only" covers triage's own paths; another mod with C3's grant and the person's self-state consent may state as `self` through Ranking or Rating directly.
   Any caller of `get`, including another mod, may start a kept-board replay, which writes only in triage's agent voice and configures only triage's judge.
   Not protected: the 'holds up' count may include a person's own agent-assisted value on a bridged item. It feeds only the count and the Attitudes link, never a retract.
   Not protected: a person may edit the per-mille when confirming an old triage draft; the source remains triage's, so the reclaim button takes it back.
   Files: `logic/src/lib.rs`, `logic/src/ranking_adapter.rs`, `ui-src/src/App.tsx`.
   Not protected: a page from another origin can set triage's drag type;
   the person must drop it, and triage checks that the subject is on the board.
   Not protected: a reload that exhausts twelve conflict retries can leave an active item out of Ranking until the next reload; the provider notice shows the failure.
3. **Agent role turns.** A rater or comparer acts only through one awaited rating or ranking
   `role-turn`, for a role the board enabled (`rater_disabled`, `comparer_disabled` otherwise).
   A done item is refused by `run-rater` as `item_done`, and `run-comparer`
   skips pairs with a done item on either side before starting a turn.
   Pinned ranking `next-pairs` calls `worklist`, whose `count.min(100)` caps
   agent results at 100 even for a larger count; on a larger board, 100
   ineligible pairs can still hide a usable one (P3.6).
   A rater or comparer turn that ends after its item is set done still counts;
   its result stays hidden while the item is done (P2.7).
   `refused`, `unavailable`, `failed`, `claim-held` and `session-limit` cross triage's boundary
   under their own names; `session-limit` stops the batch, `claim-held` skips one item (F-AGT-4).
   Files: `logic/src/lib.rs` (`run_rater`, `run_comparer`, `rater_failure`, `comparer_failure`).

4. **Judge grants per space.** The owner enables Deliberation's `judge-claim` and `judge-edge` roles in Attitudes for one space at a time; triage never enables either role. A board's Judge choice governs only that board's questions, naming Jev when checked and no judge when unchecked. A claim impression requires `judge-claim`, an edge impression requires `judge-edge`, and an enabled role in one space does not grant another. Files: `ui-src/src/App.tsx` (the choice and space link), `logic/src/deliberation_adapter.rs` (`govern`), `tests/regress_S613_judge.py` (served grant proof).

   Not protected: if governing a question succeeds but saving the cleared
   `ungoverned` marker conflicts, retry can govern it again and may start another
   round if the prior one ended, bounded by the number of conflicts (R2.4).
   If the save immediately after `deliberation::open` conflicts, the question
   is not recorded and a retry can open a second question for that item (P3.3).
   Not protected: Deliberation opens a question with Jev as its default judge and schedules its first step one second later. Triage now governs each question immediately after its open, but a delayed or interrupted call between open and govern can still leave the default judge active. Deliberation needs governance as part of open to close this interval.

`logic/src/source.rs` only parses text handed to it and holds no read or write authority.

5. **Proposal acceptance.** Triage accepts one bounded, parsed text answer from
   `mods:agent/sessions.role-turn` and creates only new `item` subjects with
   drafts of its own proposal kind. It cannot call `owner.confirm`. It adds a
   proposal to rating and ranking only when C1 history reports that draft as
   `confirmed`; a pending or dropped draft remains outside the order. The
   source reload preserves accepted proposal keys and never writes a source.
   Not protected: retracting an accepted proposal in Attitudes leaves its registered item in the order.
   Not protected: a concurrent reload or propose can be lost when get saves its proposal snapshot.
   Not protected: two simultaneous kept-board reads, or a read and a provider change event, can save stale whole-board snapshots over one another. The lost fields can be legacy counts, items, or import progress, the same gap as concurrent reload or propose.
   Not protected: whether a proposer profile has no tools is a harness policy decision, not a triage check.
   Not protected: a proposal title made only of combining marks or default-ignorable characters; the person sees its body and must confirm it.
   Not protected: a top test can use its earlier board snapshot while a status
   change marks an item done, and can open a question for that now-done item
   (R1.1); the stored status and question are retained.
   Not protected: if a draft succeeds but saving its id conflicts, a later get may create a duplicate draft.
   Not protected: a write grant without a read grant leaves a confirmed proposal appearing pending.
   Not protected: a partial grant (proposal write or item read withheld) passes the
   pre-turn check; the turn is spent and one row waits as `not-sent` until the grant
   is complete (S616 R3.1, #180).
   Not protected: a self prior stated between use-triage-values' inspect and retract may be taken back.
   Files: `logic/src/lib.rs` (`propose`, `sync_proposals`, `reconcile`,
   `advance_import`), `logic/src/proposals.rs`, `ui-src/src/App.tsx`,
   `proof/S616.py`.

6. **Rating bridge judge.** The scale opener configures the host's own identity for triage as an
   agent judge only for that board's "holds up" dimension. It checks the
   provider's current configuration on a kept scale before adding the grant.
   Rating enforces that an agent assessment uses a dimension the creator gave
   that mod to judge. No ordinary rater or other dimension gets this grant.
   Not protected: `open_scale` can reuse a scale titled `Triage: <source>` made by another mod; its scores can feed triage's priors, and its creator-only judge configuration can refuse replay.
   Files: `logic/src/lib.rs` (`holds_up_dimension`, `ensure_bridge_judge`,
   `bridge_answer`), `proof/S629_kept.py`.

6. **Board status writes.** Only the host-named caller can be recorded by
   `set-status`; an allowed toolset caller may update any board item. The host
   limits which functions its token may call. A stale board read or save cannot
   overwrite the separate status map. Not protected: a toolset agent with the
   host's token can set the status of any item on every board triage holds.
   Not protected: a background top test started by a toolset caller can make a
   person's concurrent set-lens or add-item write return `conflict`; no write is
   lost (R2.2). Setting items done in sequence lets that caller choose when each
   next item enters the top under the board's roles (R2.3). A conflicting
   save after open can repeat the question and round for that item (P3.3).
   A preview checks host refusal by sending the real `set-status` with an invalid
   bearer (401) and a token on another toolset endpoint (403), then reading the
   unchanged status. Not protected: a call through another mod importing this
   interface records `mod:<slug>`, not the original agent (R1.2).
   Not protected: a toolset listing the whole `triage:api` interface gains
   `set-status` on upgrade without a new approval (R1.3).
   Files: `logic/src/lib.rs` (`set_status`, `write_status_in`, `get`,
   `read_order`), `wit/world.wit`.

7. **Board blocker writes.** `set-blocker` records only the host-named caller. It checks both endpoints and the full directed graph before one conflict-checked state commit. On an effort board an active relation changes the agent prior and preference in Ranking, so an allowed toolset agent can move the order. The page shows the relation and unlocked arithmetic; the person can remove the relation. Their own values still win under people first, and people only excludes the agent bridge. It never changes the source. Not protected: a toolset agent with the host's token can state and remove what blocks what on every board triage holds. A toolset listing the whole `triage:api` interface gains `set-blocker` on upgrade without a new approval. Not protected: after a hard kill, a planted preference can remain in Ranking until the next read or provider event starts a bridge; the first read can briefly show the old order. Not protected: when two passes for one board overlap and their Ranking calls interleave, a prior or blocker preference in triage's voice, including one whose relation was taken back, can stay in Ranking until that score or relation changes again; the board does not show it. Files: `logic/src/lib.rs` (`set_blocker`, `write_blocker_in`, `bridge_scores`, `get`, `read_order`), `logic/src/ranking_adapter.rs`, `ui-src/src/App.tsx`, `wit/world.wit`.

## Decisions

Realises: –  the rules in force with their reasons.

| Rule in force | Reason | Cost to undo |
|---|---|---|
| Carried values state in triage's agent voice; old confirmed values stay the person's until reclaimed. | Provider direct-state calls now name the mod and enforce its voice. | One call site per bridge. |
| A failed load of an older board can prevent retry of a saved pending board after reload. | Rare; the person can make the board again. | A retry that skips the failed board. |
| A Test top while the board itself cannot be read can show the stored deliberation notice instead of the board grant notice. | Both notices name an action in Attitudes. | Order the notices by cause. |

## Not designed yet

- GitHub issues as a source (section 4): not designed yet; the slice that adds the source designs it.
