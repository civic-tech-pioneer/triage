# Triage: vision

Why this app exists and what comes first. With `FUNCTIONAL.md` (what) and
`TECHNICAL.md` (how) it is this mod's spec chain, in that order of truth.
Status: incubating (`../projects.toml`). It is the first L4 app on the
attitude layer (`../attitudes/design/VISION.md`).

## Why

Every team, and every factory of agents, has more work than it can do, and
picks the next items by habit or by whoever spoke last. Triage lets a
person and their agents, and later a team, decide together what matters
most, and be sure of the top before committing to it.

It is also the proof that capabilities combine. Rating, ranking and
deliberation know nothing of each other; triage is where they meet. It
brings work items in as subjects, asks each capability through its
interface, and carries results from one to the next as attitudes it states
in its own labelled voice. ComputeNet already ran this on its own backlog
(`../computenet` `demo/alignment/TRIAGE.md`): Eisenhower axes, a heuristic
machine rater, a coding agent comparing pairs, a bias-safe worklist.

## Goals

- **T1 A first order fast.** Agents rate and compare every item within
  minutes, so the person starts from a draft order, not a blank list.
- **T2 People correct, agents fill in.** The person spends their attention
  where the worklists say it matters: splits, close pairs, cruxes.
- **T3 Sure of the top.** The top three each go into a deliberation ("is
  this among the most important work now?"); its answer feeds back into
  the order.
- **T4 Combines, never re-implements.** Rating, ranking and deliberation
  come from their capabilities, unchanged, through their interfaces. Every
  value triage carries between them is an attitude anyone can inspect.

## Order of work

Matches the foundation's stages 2 to 5.

1. Items from a file (a factory `PLAN.md`, a list), rated on importance and
   urgency by the person and rater roles; quadrants and a score.
2. Ranking: pairwise comparisons by the person and a comparer role; one
   order from ratings and comparisons.
3. Deliberation on the top three, its answer fed back as a rating.
4. Items from GitHub issues (a network grant to `api.github.com`).
5. A team triages one shared space (foundation stage 5).

## Non-goals

- Not an issue tracker: triage reads items and gives an order; it never
  edits, closes or assigns them.
- No decision that binds the team: the order is advice.
