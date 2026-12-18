# Parameter calibration (emulated)

Status: emulated calibration done 2026-12-15
(`simulation/calibrate_v2_params.py`). **Emulation, not market
evidence:** synthetic hourly geometric-Brownian BTC paths, fixed seeds,
zero drift, 200 paths × 52 weeks, funding held at zero, maker fee
1.5 bps on the resize delta (taker 4.5 bps = exactly 3× the fee
column). No real price, funding, flow or venue data enters *this
calibration*. The re-run on real data was done on 2026-12-17
(docs/REAL_HISTORY.md, 2020-2026); the forward readings, real flow
and a real venue remain post-v1.0 limits. Nothing here changed a
shipped default by itself: the five sub-decisions proposed here were
adopted by the decision council on 2026-12-15
(docs/OWNER_DECISIONS.md) — deviation band 10%, depeg pause
q < 0.98, stablecoin payout, 25% insurance split. Labels below such
as "shipped 5%" or "shipped 0" describe the state when this was
measured, not the current defaults.

## Deviation band — the main finding

With weekly batching, **not** resizing intra-week makes the weekly
NAV return exactly −1× the BTC weekly return (minus fees): holders
enter and exit only at the batch, so intra-week leverage drift does
not distort anyone's payoff. Every deviation resize therefore
*creates* tracking error against −1× weekly (path dependence /
volatility decay) and pays fees; what it buys is a cap on effective
leverage and margin-tail insurance. The band is insurance, and the
table prices it (annual vol 60%; 40% and 90% in the script output,
same ordering):

| band | tracking err (bps/week RMS) | leverage dev. (bps RMS) | resizes/yr | fees (bps NAV/yr) |
|---|---|---|---|---|
| 1% | 96.1 | 158 | 1,840.5 | 74.00 |
| 2% | 95.1 | 222 | 666.1 | 44.85 |
| 3% | 93.9 | 294 | 354.4 | 32.32 |
| **5% (shipped)** | **89.9** | **444** | **167.0** | **21.32** |
| 7% | 84.1 | 588 | 109.0 | 16.38 |
| 10% | 72.3 | 789 | 76.4 | 13.02 |
| weekly only | 0.2 | 1,224 | 52.0 | 10.32 |

Reading: at the shipped 5%, leverage just before a trigger is at most
≈1.05/0.95 = 1.105× (hourly checks, no jumps in GBM — a gap through
the band is the unmodelled case). At 10% that cap is ≈1.22×, fees fall
39% and tracking error 20% versus 5%; weekly-only is cheapest and
exact but lets leverage reach 1.5× on a +20% week and leaves the
margin tail (below) unmanaged intra-week.

**Proposal for the owner's decision (not adopted): widen the band to
10%** as tail insurance rather than a tracking device, keeping the
crank permissionless. Keeping 5% is defensible if capping leverage
near 1.1× matters more than ~8 bps/yr of fees plus decay; removing
the crank is not proposed — it is part of the approved package and
the only intra-week margin defence. DECIDED 2026-12-15 (docs/OWNER_DECISIONS.md #2):
1000 bps is the deploy default; the paragraph above is the proposal record.

## Cash buffer (shipped 10%)

Margin posted = (1 − buffer) × NAV. Adverse move exhausting margin
(emulated maintenance 5% of notional, no intra-epoch top-up):
0% buffer → +90.5%, 5% → +85.7%, **10% → +81.0%**, 20% → +71.4%.
The 10% buffer also pays net weekly redemptions up to 10% of NAV
without a margin withdrawal (the vault can withdraw margin at
settlement anyway). **Keep 10%**: moving to 5% buys 4.7 points of
margin tail and halves payout cash; 20% costs 9.6 points of tail.

## Dust, drift band, cutoff

- Dust US$ 10 is 10 bps of a US$ 10k NAV, 1 bp at US$ 100k, 0.1 bp
  at US$ 1M. Fine at any plausible launch size; below ~US$ 100k NAV
  it equals the whole drift band, which argues for a launch NAV
  floor rather than a smaller dust.
- Drift band 100 bps (post-resize release): the pre-fee target
  overshoot is at most the maker fee on the delta (≤1.5 bps of the
  delta, far inside 100 bps of target), so the band's real job is
  tolerating partial fills. Keep 100 bps.
- Cutoff 1h before epoch end: no emulated basis to change it; it
  bounds how stale queued-flow information can be at pricing while
  leaving a usable final hour. Keep, revisit with real flow data
  (post-v1.0).

## Insurance split (0 when measured; 25% adopted 2026-12-15)

Cannot be calibrated without a flow assumption, and none is invented
here. Arithmetic for the decision: at fee 10 bps, a split `s` over
gross weekly flow `f` (fraction of NAV) accrues `s × f × 10 bps` of
NAV per week to the fund. E.g. `s = 50%`, `f = 10%` ⇒ 0.5 bp/week ⇒
~26 bps/yr, reaching a 2%-of-NAV fund in ~7.7 years from fees alone —
slow enough that seed capital (`depositInsurance`), not the split,
decides early coverage. Default was 0 when this was written; the council adopted 25% of
fees at deploy (docs/OWNER_DECISIONS.md #5) — slow either way.
