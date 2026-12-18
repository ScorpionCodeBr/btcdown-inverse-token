# Performance — measured response time and hostile-input cost

Response speed is quality, so it is measured, not assumed. Measured
2026-12-18 on a shared, CPU-throttled VM (Python 3.12.3, other work
running; load average swung from 0.5 to 10 during the session), so
**process CPU time is the comparable number** and wall time is given
only where it was taken. On this machine wall time ran roughly 2-4x
CPU time under contention; an unthrottled desktop should be closer to
the CPU column. Medians of 3-5 runs unless stated. Only numbers
actually measured appear here.

## Main paths (real committed data: 15,154 4h bars, 7,578 funding)

| Path | CPU median | Wall median (same runs) |
|---|---|---|
| `simulate.py --summary` (the first screen) | 0.13 s | 0.28 s |
| `simulate.py` full, 169 scenarios + 142 thesis CSVs | 2.41 s | 5.01 s |
| `real_history.py` full report (1,392 engine runs) | 4.05 s | 10.46 s |
| `crank_bounty.py --remeasure` | 1.82 s | 6.12 s |
| `crank_bounty.py --check` | 0.03 s | 0.08 s |
| `test_real_history.py` | 0.11 s | 0.30 s |
| `backtest_m9.py` self-check | 0.06 s | 0.10 s |
| `intelligence_triggers.py` (seeded GBM, fixed size) | 6.90 s | 15.67 s |
| `calibrate_v2_params.py` (seeded GBM, fixed size) | 45.0 s, one run | 84.5 s, one run |

The reference example was confirmed in the same runs: BTC -50% gives
DOWN US$ 150.00 and NAV US$ 135,000.00, and the full simulation's
`results.csv` came out byte-identical to the committed one. The two
GBM scripts are offline research with fixed internal sizes, not user
or CI paths; `calibrate_v2_params.py` is the slowest script in the
repo and is named as such, not hidden.

Inside the engine, loading and computing separate cleanly:

| Piece | CPU median |
|---|---|
| `load()` — both real CSVs, parsed and overlapped | 50 ms |
| `run()` full history, pure weekly+band (NAV, weekly batch, cranks) | 22 ms |
| `run()` full history, stop-only intelligence | 32 ms |
| `run()` one 26-week window | about 2 ms |
| `report()` — 335 overlapping 26-week windows x 4 variants, years, episodes | 3.66 s |

The report is slow because the work is real: overlapping windows
replay the same bars under four rule sets. It grows linearly with
history at a fixed window size, now that the quadratic term below is
gone.

## Hostile and pathological cost (synthetic copies, offline)

There is **no regular expression anywhere** in the main Python paths,
so there is no ReDoS surface. The standard library already bounds
several parsers, verified rather than assumed: a 1 MB CSV field is
refused by the `csv` field limit (131,072 bytes) in 1.7 ms; a
5,000-digit integer is refused by Python's 4,300-digit limit in
0.1 ms; JSON nested 100,000 deep raises `RecursionError` in 0.7 ms.

Scaling of the data paths (CPU):

- `load()` is linear: 52 ms at 15,154 bars, 571 ms at 10x, 6.02 s at
  100x (1.52 million bars). No size cap is declared on the local CSVs:
  a bigger file costs proportionally more memory and time. Unbounded,
  not "fast" — the committed snapshot is about 550 KB.
- `backtest_m9.py` load plus tracks is linear: 11 ms at 2,500 daily
  rows, 129 ms at 25,000. It rejects non-increasing dates and
  non-positive closes.
- Duplicate or shuffled rows used to be kept silently (10x duplicates
  loaded 151,540 bars; shuffled prices produced a different result
  with no error). Since 2026-12-18 `load()` refuses stamps that are
  not strictly increasing, in both files, with a loud `ValueError`;
  the committed snapshot already satisfies that, so no measured
  result changed. The forward register is dict-based, so duplicates
  collapse and order does not matter there.

Three real pathological costs were found and fixed on 2026-12-18,
each with a regression test in `simulation/test_real_history.py`:

1. **Epoch loop (hang).** `run()` counted weekly epochs due by looping
   once per week of gap: 10,000 weeks 1.2 ms, 1,000,000 weeks 90 ms,
   10,000,000 weeks 714 ms — and a CSV timestamp has no practical
   bound, so one absurd row could hang the engine effectively
   forever (a 10^18 ms stamp is 1.65 billion weeks). The count is now
   O(1) arithmetic: 10^12 and even 10^30 weeks settle exactly, in
   under 0.1 ms.
2. **Funding rescan (quadratic term).** Every `run()` rescanned the
   funding register from the start to find its entry, so a report paid
   windows x funding. One 26-week run at the end of the register:
   2.8 ms with 7,578 settlements, 14.7 ms with 82,578, 113 ms with
   757,578. Entry is now found by bisection: 1.9 / 3.9 / 26 ms on the
   same inputs, and the full report dropped from 4.17 s to 3.66 s CPU
   (`report()` itself; the script 4.53 s to 4.05 s). What remains at
   757,578 settlements is the defensive `sorted()` copy (27 ms
   measured alone) — O(funding) at C speed, kept on purpose so an
   unsorted register cannot silently misprice a run.
3. **Gap enumeration (memory).** The forward register's missing-bar
   and missing-hour checks built a list over the whole span: 10,000
   steps 0.7 ms, 1,000,000 steps about 110 ms, and one 10^15 ms stamp
   would have meant 69 million bars or 278 million hours in a list.
   Spans past 2,000,000 steps (over 900 years of 4h bars, 228 years of
   hourly funding) are now a loud `ValueError`. The pre-fixed reading
   dates and criterion are untouched.

Third-party bytes are capped the same way: HTTP responses and the
decompressed monthly funding archive are refused past 16 MB (a
97 KB archive decompressing to 100 MB read in 605 ms before; it is
now refused in 91 ms without being held whole). Real pages and
archives here are well under a megabyte.

Equivalence, not vibes: before and after the fixes, the full
real-history report, every variant over the full history and sampled
windows, reversed-funding runs, epoch-edge cases and gap checks were
dumped and hashed — byte-identical (SHA-256
`85cf04bb26efa4ec8068a5432c761757a33a2fdd8015e3729e882301f4c604b5`).
Speed was not bought by cutting a test, a check or a cost.

## Honest limits

- Local CSVs have no declared size cap; cost and memory are linear in
  file size, which is unbounded. `simulate.py` reads 142 committed
  thesis CSVs the same way.
- `run()` still copies and sorts the funding list per call (above).
- `report()` slices calendar years by rescanning all bars per year
  (51 ms of the 3.66 s today); linear in years x bars, worth fixing
  only if the history grows by orders of magnitude.
- The frozen thesis scripts (`simulation/sim_t*.py`) were not
  performance-audited; they are historical evidence files with fixed
  internal sizes, not user paths. Contract gas and on-chain limits
  are a separate measurement, not this document.
- Network paths were not timed live (no collection was run for this);
  only their read caps were tested, offline.

## How to re-measure

```sh
time python3 simulation/simulate.py --summary
time python3 simulation/real_history.py        # committed snapshot, offline
time python3 simulation/test_real_history.py   # includes the pathological regressions
time python3 simulation/crank_bounty.py --remeasure
```

Prefer CPU time (`user` + `sys`) over wall time on a shared machine,
take medians of at least three runs, and re-check the reference
example and the report text after any optimization: same outputs,
same rejections, or it is not an optimization.
