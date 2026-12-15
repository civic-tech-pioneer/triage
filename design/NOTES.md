# Triage: notes

A record, not a contract: the history that used to sit in `TECHNICAL.md` and `FUNCTIONAL.md`, and
where each rule came from. Read it to learn why; the rule in force is in the contract.

- D-SBR (Deputy, 2026-12-02): while watane has no interaction signatures (D-AUTH, JF2-V7), the
  score-to-prior and answer-to-rating bridges draft for the person's confirmation. Now TECHNICAL 2,
  Decisions, and FUNCTIONAL F-TOP-4; the bridge in triage's own voice is under Not designed yet and
  FUNCTIONAL Later. TECHNICAL Q1 was "settled for the interim by D-SBR".
- The initial lens leaves "both" only on a rating made through `triage.api.rate`: chosen by the S275
  build team (review r2), merged with S275, recorded in S285. The page follows the stored population
  except while `set-lens` is in flight (S321).
- Accepted limits: a failed load of an older board blocking a saved pending board's retry (S345); a
  Test top showing the deliberation notice instead of the board grant notice (S339); provider fake
  arguments pinned only by review (S393 R1.1).
- Provider reads: rating S351 removed its per-entry whole-space override read; S355 runs the 300-item
  proof in CI. The contract said a large space could "exhaust fuel"; watane's calls have no fuel
  limit (host HOST-F-7), so the limit now reads as time in proportion to the space.
- Two approval rounds on a home's first board: S294 spike, three attempts, down from four; checked by
  `tests/regress_S345_triage_item_read.py` on attitudes 859872e.
- Provider pins: S413 and watane-mods#37 (`provider_wit.py`); the pin moves with the 0.2.0 migration
  (async-first part T).
- S538 (async-first part T): host and provider calls moved to 0.2.0; one awaited role turn replaced
  split run/complete calls, completion retries and per-board pending-turn storage. A dropped page
  call releases its claim, so the person starts the batch again. The current rules are in
  TECHNICAL 1, 5, 6 and 7 and FUNCTIONAL F-AGT-4.
- Deliberation's read grant on items: deliberation's known limit S269.3.
- The vision's order of work: steps 1 to 3 (items from a file, ranking, deliberation on the top
  three) are built; 4 (GitHub issues) and 5 (a team in one shared space, foundation stage 5) wait,
  listed under FUNCTIONAL Later and VISION Later.
- The vision named its prior art: ComputeNet ran this on its own backlog (`../computenet`
  `demo/alignment/TRIAGE.md`), and called triage the first L4 app on the attitude layer, status
  incubating (`../projects.toml`).
