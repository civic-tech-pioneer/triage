# Triage: technical

How triage does what `FUNCTIONAL.md` says. It calls `../attitudes` and
three capabilities through their interfaces; it computes one aggregate of
its own.

## 1. What it owns and what it calls

| Part | Owner |
|---|---|
| items as subjects of type `item`, from a source | triage |
| the board's settings (source, dimensions, roles, lens) | triage, private storage |
| scores, splits, quadrants, the rating worklist | `../rating` |
| the order from comparisons with the score as prior, the comparison worklist | `../ranking` |
| credence and cruxes of the top items | `../deliberation` |
| the merged worklist and the top's feedback | triage's aggregate below |

## 2. The flow

```
source ─► items ─► rating scale (importance, urgency) ─► score₀ ─► ranking prior ─► order₀
                                                                                    │ top 3
                       deliberation per top item ◄──────────────────────────────────┘
                                │ answer (per mille)
                                ▼
          rating input dimension "holds up" ─► score ─► ranking prior ─► order (final)
```

The credence reaches the order through rating's input dimension
(`../rating/design/TECHNICAL.md`, `rating.dim` with `input`), not as an
attitude, so the feedback is an edge of the aggregate DAG
(`../attitudes/design/TECHNICAL.md` section 4). It is not a cycle: the
deliberations open on `top3(order₀)`, where `order₀` is ranking over the
scale without the input dimension; the final order uses the full scale.
Items without a deliberation leave the input unset, which rating treats as
unrated on that dimension. An item can leave the final top while its
deliberation stays open on `order₀`'s top.

## 3. Its aggregate

`triage.worklist` v1: the union of the three capabilities' worklists for
the board, each item's priority normalized to [0, 1] by its own capability,
ordered by priority, with ties broken by item position in the order.
Claims (`F-WRK-3`) are the foundation's.

## 4. Sources

| Source | Read as | Grant |
|---|---|---|
| a markdown file | one item per top-level list entry or heading | a file the person picks |
| GitHub issues (stage 4) | one item per open issue | network: `api.github.com` |

An item's subject key is a hash of the source and the entry's stable id
(heading text, issue number), so a reload maps onto the same subjects
(F-ITM-2).

## 5. Parts

- Logic: sources, the board, `triage.worklist`.
- Page: built from the attitudes UI kit (`../attitudes/design/TECHNICAL.md`
  section 6): the board (quadrants, order with certainty, top with credence),
  the merged worklist, the lens switch.
- Grants: calls to `attitudes`, `rating`, `ranking`, `deliberation`; their
  events; private storage; later the network grant above.

## 6. Tests

Contract tests fake the three capabilities: a reload keeps attitudes, a top
change opens exactly the new deliberations, a low credence drops an item
out of the final top, the merged worklist order.

## 7. Open questions

- **Q1** Is `order₀`-then-final the right feedback, or should the top be
  recomputed until it is stable? Default: one pass; stable top is the
  incremental engine's job, if ever.
- **Q2** Rating's spec does not yet say how a score treats an input
  dimension with no value (items outside the top). Triage assumes
  "unrated on that dimension"; rating must confirm it, or triage maps a
  missing answer to a neutral ½.
