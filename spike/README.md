## S607 (spike): where a built-up import still grows with spaces

`SPIKE S607`, triage, branch `slice/S607`, builder claude. Collective-stack P34. Throwaway: never merge. The deputy reads this and closes the PR.

### The answer in short

Triage's own calls and state do not grow. The growth is in **attitudes**: every call it authorizes reads its whole `attitudes-v2-access` record (approvals for every identity in every space), and `declare` loads every space's shard. The **watane host** then charges about 0.1 ms per KB for each `state.get`. **rating.add** multiplies that, because it makes about 2,000 attitudes reads for a 30-item import. **ranking**'s `changed` handler grows the same way with its single `ranking-index` value, but it runs beside the import, not in it.

Call counts are almost the same fresh and built-up. What grows is the cost of each call, and the growth matches the bytes read.

### Method

- The S597 slow proof's flow (`tests/regress_S597_import_slope.py`: the same seed board, the same 30 + 10 item boards per other space, the same Chromium page import) on the pinned provider set, driven by `spike/s607_probe.py`. It measures fresh, then 4, then 16 populated spaces in one home.
- A wall-time timer (`spike/s607.rs`) on every provider call triage makes, on every exported call of attitudes, rating, ranking and deliberation, and on each provider's calls into attitudes (timed by the caller). The provider timers are patches on scratch copies of the pinned commits (`spike/providers/*.patch`); no provider repository was changed.
- Each Wasm call runs in a fresh instance, and guest stderr is dropped. So each call's timings are merged into the mod's own state, with one put and commit at the end of its outermost exported call. They are read back through a hijacked read (`get("s607-trace")`).
- Runs were local, in this cloud container. I did not run the CI `proof` job: each step needed one, and the local baseline already reproduces CI's shape.

| run | what | file |
|---|---|---|
| baseline | the S597 proof unchanged, 0 and 16 spaces (and 0 and 4) | `spike/results/baseline_uninstrumented_0-16.log` |
| run 3 | the main table: 0, 4 and 16 spaces | `spike/results/run3_*` |
| run 2 | attitudes' host reads per key, reads included, 0 and 16 spaces | `spike/results/run2_*` |
| run 4 | rating's and ranking's own state reads, 0 and 16 spaces | `spike/results/run4_*` |
| run 1 | discarded: its triage timer commits made the page refetch `get` about 25 times per import | `spike/results/run1_*` |

### Totals (the page import's `api.open-board`, seconds)

| | fresh | 4 spaces | 16 spaces |
|---|---|---|---|
| CI, S597 (from the ledger) | 3.9 (page) | | 22.8 (page), 17.9 in `open-board` |
| local, uninstrumented | 3.11 / 3.53 | 6.49 | 15.62 |
| local, instrumented (run 3) | 3.96 | 5.99 | 16.84 |

### Per-call timing: fresh vs 4 vs 16 spaces (run 3, ms, timed by the caller)

**On the import's path, under `open-board`:**

| call | owner | fresh | 4 spaces | 16 spaces | growth at 16 |
|---|---|---|---|---|---|
| `open-board`, measured inside triage | triage | 3,387 | 4,856 | 13,134 | **+9,747** |
| `rating.add` ×1 (30 subjects) | rating, attitudes | 2,468 | 3,091 | 7,096 | **+4,628** |
| `ranking.add` ×1 | ranking, attitudes | 567 | 778 | 2,096 | **+1,529** |
| `rating.allow_kind` ×1 (calls `attitudes.declare`) | rating, attitudes | 26 | 237 | 1,266 | **+1,240** |
| `rating.open_scale` ×1 (calls `attitudes.declare`) | rating, attitudes | 39 | 252 | 1,222 | **+1,183** |
| `attitudes.declare` ×1 (triage's own) | attitudes | 5 | 91 | 587 | +582 |
| `after_import` (bridge, test-top) | triage, rating, ranking | 88 | 156 | 315 | +227 |
| `attitudes.subject` ×30 | attitudes | 131 | 169 | 274 | +143 |
| `rating.scales` ×1 | rating | 14 | 17 | 108 | +94 |
| triage's own state (`board` ×7, `update` ×34) | triage | 13 | 21 | 45 | +32 |

The growth of the rows below `open-board` adds up to +9.6 s, which accounts for the +9.7 s in `open-board`.

**Below them: provider → attitudes calls, per call (count × ms each):**

| call | fresh | 4 spaces | 16 spaces | growth at 16 |
|---|---|---|---|---|
| rating → `attitudes.get` | 1,910 × 0.7 | 1,930 × 1.3 | 1,982 × 3.5 | **+5,553** |
| rating → `attitudes.current` | 137 × 6.5 | 157 × 7.5 | 209 × 16.9 | **+2,646** |
| rating → `attitudes.declare` | 2 × 5 | 2 × 93 | 2 × 418 | +826 |
| ranking → `attitudes.subject` | 35 × 9.1 | 35 × 10.6 | 35 × 20.6 | +404 |
| ranking → `attitudes.state` | 32 × 8.2 | 32 × 9.2 | 32 × 19.5 | +363 |
| `attitudes.declare`, inside attitudes | 3 × 4.3 | 3 × 92 | 3 × 472 | +1,402 |

**Inside attitudes: host reads per key (run 2 and run 4, fresh → 16 spaces):**

| key read | bytes per read | ms per read | reads (run 2; its page refetched, so a clean import reads fewer) |
|---|---|---|---|
| `attitudes-v2-access` (approvals and declarations) | 3.1 KB → 28.5 KB | 0.3 → 2.3–2.8 | 6,035 → 6,721 (one for each authorized call; about 2,400 in a clean import) |
| `attitudes-v2-space:<space>` (one space's shard) | 29–39 KB → 44–52 KB | 3.1–3.5 → 4.2–5.9 | 827 → 1,090 (`declare` reads every shard) |
| `attitudes-v2-subject:<id>` | 0.2 KB | ≈ 0.02, flat | about 13,000 |
| `decode_state` (JSON decode, all keys) | | ≈ 0.01–0.02, flat | about 20,000 |

**Beside the import, not on its path** (attitudes emits `changed` without waiting: `attitudes-emit.changed` takes 0 ms; 89–90 events per import):

| handler | fresh | 16 spaces | where the growth is |
|---|---|---|---|
| ranking `changed` | 2.8 ms/event | 26–31 ms/event (+2.1–2.5 s in total) | `ranking-index` read 3 times per event: 3.8 KB → 96 KB, 0.4 → 9.3 ms per read |
| rating `changed` | 1.8 ms/event | 6–7 ms/event (+0.4 s) | `attitudes.changed_spaces` 0.7 → 4.2 ms, and its marker 0.5 → 7.5 KB |
| deliberation `changed` | 1.1 ms/event | 4.2 ms/event (+0.3 s) | `attitudes.changed_spaces` 0.7 → 3.7 ms |

### The calls that grow, and who owns each

1. **attitudes: one access record for every space.** The pinned commit is `5d0e9c0`.
   - Every authorized call reads `attitudes-v2-access` whole: `authorize` (`logic/src/lib.rs:1611`) → `read_access` (`:803`, `:796`) → `host_get` (`:727`).
   - Every write rewrites that whole record: `save_space_with` (`:1226`) puts `data.clone()` minus the shard.
   - The record holds `approvals[identity][space]` for each identity (`logic/src/access.rs:104`), so it grows about 1.6 KB per populated space (3.1 → 28.5 KB).
   - This is why `get` goes 0.7 → 3.5 ms, `current` 6.5 → 16.9 ms, and `subject`/`state` about 9 → 20 ms, with flat call counts. It is the cross-space growth tracked in attitudes#199: P30 split the subjects into per-space shards, but access stayed one record.
2. **attitudes: `declare` loads every space.**
   - `declare` (`:2497`) calls `load()` (`:731`), which runs `load_with` (`:760`–`:785`): it reads every space shard to change one declaration. It takes 4 → 472 ms per call.
   - A new board calls it 3 times: triage once, and rating's `open_scale` and `allow_kind` once each. That costs +1.4 s at 16 spaces.
3. **watane host: `state.get` costs about 0.1 ms per KB** (about 10 MB/s): 28.5 KB → 2.3–2.8 ms, 52 KB → 4.2–5.9 ms, 96 KB → 9.3 ms, 0.2 KB → 0.02 ms. The cost does not depend on how big the store is: small keys stay flat at 16 spaces. This rate multiplies every whole-record read above.
   - The timing is taken in the guest around `state::get` only, so it includes the canonical-ABI copy of the `list<u8>`. JSON decoding is timed separately and stays near 0.
   - Confidence: medium. 10 MB/s is far below a memory copy, so the cost is likely in the host's read path, but I did not profile the host.
4. **rating: `add` is quadratic within a space** (pinned commit `9c6df8a`).
   - For each subject, `add` (`logic/src/lib.rs:1470`) calls `matching_entry` (`:536`). That calls `entries()` (`:437`), which reads every INCLUDE and makes 2 attitudes reads per inclusion. Then `add` loops over the INCLUDEs again with `ensure_kind` (`logic/src/model.rs:53`).
   - Result: about 1,900 `attitudes.get` for 30 subjects. This does not grow with spaces, but it multiplies item 1 about 2,000 times. Even fresh, it is 2.5 s of the 3.4 s `open-board`.
   - rating also re-declares on every `open_scale` and `allow_kind`, which puts item 2 on the path twice.
5. **ranking: one `ranking-index` value for all rankings in all spaces** (pinned commit `214b250`).
   - It is read 3 times per `changed` event (`logic/src/lib.rs:161`, `:1423`, `:1498`) and grows 3.8 → 96 KB, so the handler goes 2.8 → 26–31 ms per event.
   - It is off the import's path, but it is host load, and it is the "provider still walks every space" case.
   - `ranking.add`'s own growth (+1.5 s) is mostly item 1, through its attitudes `subject` and `state` calls.
6. **Not a cause:**
   - triage's own state: 41 reads and writes, 13 → 45 ms in total.
   - deliberation: +0.3 s, off the path.
   - `continue-import` and the page's single `get`.

### Recommendation for the next part

1. **A demand on attitudes (largest share, about 6–7 s of the +9.7 s):**
   - Shard the access record per space, or per identity and space, so that `authorize` reads only the grant it checks and a write rewrites only its own space's grant.
   - Make `declare` touch only the declarations record, not `load()`.
   - This is attitudes#199. The spike's evidence is that the record is about 1.6 KB per space and read about 2,400 times in a clean 30-item import.
2. **A demand on rating, which helps fresh imports too:**
   - In `add`, find existing entries through an index. The cell index already works this way. That replaces a per-subject walk of every INCLUDE.
   - Declare only when the kinds change.
   - This takes rating.add's thousands of attitudes reads down to tens. Without item 1 it still costs about 2.5 s fresh; with item 1 unfixed, it multiplies item 1.
3. **A question for watane:** why does `state.get` cost about 0.1 ms per KB? Ask for a host-side profile of a 30–100 KB `get`. If the cost is the host's, a fix there shrinks items 1, 2 and 5 at once. Confidence medium (see above).
4. **A demand on ranking, later:** shard `ranking-index` per space, or read it once per event instead of 3 times. It is off the import's path, so it is lower priority.

Order: 1 → 2 → 3 → 4. Items 1 and 2 together should bring the 16-space import near the fresh time. Item 3 is a multiplier worth asking about now, because it costs little to ask.

### Caveats

- Local container numbers, not CI. CI is slower, but has the same shape. Run-to-run spread at 16 spaces: `open-board` 13.1–16.8 s instrumented, 15.6 s uninstrumented.
- The timers add one state commit per outermost exported call. That inflates absolute numbers a little and equally fresh and built-up; cheap attitudes reads are timed by their callers to keep it small.
- Handlers run concurrently, so the handler rows overlap the import in wall time.

### What is on the branch (throwaway)

- `logic/src/s607.rs` and the wrapped calls in `logic/src/lib.rs`, `ranking_adapter.rs` and `deliberation_adapter.rs`: triage's timers, plus `get("s607-trace" | "s607-reset")`. They break no behaviour, but they are not meant to pass the gate.
- `spike/`:
  - `s607_probe.py` (the driver) and `table.py` (log → tables);
  - `wrap.py`, `wrap_state.py` and `guard_exports.py` (the source rewriters);
  - `providers/*.patch`: the timers on the pinned providers;
  - `results/`: raw logs and tables.
- To reproduce:
  1. `python3 scripts/provider_pins.py <dir>`, then copy it and apply `spike/providers/*.patch` to the copy.
  2. `PROVIDERS_DIR=<copy> python3 spike/s607_probe.py 0,4,16`, then `python3 spike/table.py <log>`.
