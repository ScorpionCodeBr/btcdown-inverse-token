# Simulation — BTCDOWN Inverse

Pure Python simulation (stdlib only) of the -1x NAV with daily rebalancing.

## How to run

```bash
python3 simulation/simulate.py
```

Nothing needs installing. The script prints the tables for the 169 scenarios in the
terminal (26 core scenarios computed here, 27–169 cross-referenced from the
`sim_t*.py` thesis scripts) and saves `simulation/results.csv`.

## Model

Between rebalances, with P0 equal to the period's reference price:

```
NAV(P) = NAV0 * (2 - P / P0)
DOWN_price = NAV / supply
redemption_in_BTC = NAV / P
```

Each day the PnL is realized and P0 becomes the current price. The NAV's
return on a day is -1x the BTC return that day.

## Funding (optional parameter)

The vault settles perp funding in wBTC on every operation
(`settleFunding`, inside `_settle`): positive funding (the short receives)
adds to the NAV, negative funding (the short pays) subtracts from it, and
funding paid that exceeds the NAV zeroes it. The simulation models this with
an optional daily rate in basis points, `funding_bps_per_day` (default 0, so
the existing scenarios are unchanged). Each day, after the price move, the
funding settled is:

```
funding_usd = funding_bps_per_day / 10_000 * 2 * NAV_at_start_of_day
```

The factor 2 is the short notional (2x the NAV). A negative rate means the
short pays funding and the NAV falls; a positive rate means the short
receives funding and the NAV rises. If the NAV is already zero (terminal
vault), funding no longer touches it — in the vault, realized funding with
no holders goes to the insurance fund instead. See `docs/ECONOMICS.md`
("Fees and funding") for the vault-side rules.

## Execution costs (net return)

Scenarios 1–7 are gross: the mock settles PnL for free. Scenarios 8–9 price
a full daily settlement on a real perp, so the same price paths can be read
net. Scenarios 10–11 price the same cost model at maker fees with a
settlement frequency: `settle_every_n_days` (default 1) charges the
settlement cost only on days that are multiples of it — the gross NAV is
still marked to market every day; only the realization of PnL (and its cost)
is less frequent. Day 0 never settles. Scenario 13 combines the weekly
maker settlement with positive funding (see "Scenarios" 12–13). The cost model
(`daily_settlement_cost_usd` in `simulate.py`, optional
`costs` parameter of `nav_after` / `run_series`) is:

```
settlement_cost_usd = 2 * NAV_at_start_of_day
    * (2 * position_fee_bps_per_side + 2 * price_impact_bps
       + borrow_bps_per_day) / 10_000
```

The factor 2 is the short notional (2x the NAV); the second factor 2 is the
two trades of a full settlement (close the position, reopen it). Defaults are
Hyperliquid taker fees: 0.045% per side (4.5 bps), no borrow, no impact —
0.18% of the NAV per day, which compounds to −48.2% per year if settled in
full every day. GMX v2 (0.05–0.07% per side) is 0.20–0.28% of the NAV per day
(−51.8% to −64.1% per year); Hyperliquid maker (0.015% per side) is 0.06% per
settlement — 0.06% per day if settled daily (−19.7% per year) but only
−3.1% per year if settled weekly (52 settlements a year). The cost is deducted after the price move and the funding, on the NAV at
the start of the day, and floored at zero like funding. The USDC→wBTC swap on
realized short profit and the keeper fee are not in this model — they are
extra cost, not zero (see "Limitations").

## Explicit rebalance fee (Tese 9)

The fee that pays for the settlement costs left over after Teses 1 and 3,
instead of pretending the 0.10% flow fee covers the rebalance (it does not).
Two forms, both charged on the NET track only (`fees` parameter of
`nav_after` / `run_series`) — the gross NAV never pays them, so the fee's
drag is the gap between the gross and net columns:

```
annual_fee_usd = NAV_at_start_of_day * annual_fee_bps / 10_000 / 365
performance_fee_usd = funding_usd_that_day * funding_perf_fee_pct / 100
    (only when the funding is positive — the short receives)
```

Both are deducted after the price move, the funding and the settlement cost,
on the NAV at the start of the day, and floored at zero like funding and
costs. Neither is charged on a terminal (zero) NAV. What the fee takes is
collected in `reserve_usd`, the running total in `results.csv` — the money
that would pay the settlement costs. The sizing is the point of scenarios
14–15: a 20% performance fee on the +21.9%/year simple funding baseline
sends +4.38%/year to the reserve, against a weekly maker cost of −3.1%/year,
so it more than funds the rebalance; a 1%/year NAV fee funds only about a
third of that cost (1.0 / 3.1 = 0.32), so without funding revenue the fee
would have to be about 3.1%/year to fully pay for the weekly rebalance.

## Spot-loan hedge limit (Tese 6)

The model generalizes to any short size: with BTC collateral and a short of
`s` times the NAV, `NAV(P) = NAV0 * (s + (1 - s) * P / P0)` and the net
exposure is `1 - s`. The −1x target needs `s = 2` (collateral +1, short
−2). A spot loan can only borrow up to the venue's LTV — about 80% on
Aave — so the biggest short it can fund is `s = 0.8` and the net exposure
stays `+0.2x`: the token still moves WITH BTC. The parameter is
`short_multiple` (default 2.0) in `nav_after` / `run_series`; funding and
settlement costs scale with it too, because the notional is `s * NAV`.
Scenarios 16–17 are gross (no costs, funding or fees) because the point is
the exposure sign, not the cost: on the −50% day the loan version LOSES
10% (NAV 81,000, DOWN 90, redemption 1.8 BTC) where the real DOWN gains
50%, and on the sideways path it GAINS 0.73% (NAV 90,656.45) where the
real DOWN loses 8.77% — each 2-day cycle multiplies the NAV by 1.02 x
0.9818 = 1.00145, the decay of a +0.2x long running in reverse. Even at
85% LTV the net exposure is +0.15x, still long. The spot loan cannot
replace the perp as the hedge at any LTV below 200% — and no lending
venue offers that.

## Realistic volatility (M3) and the full cost stack (C3)

Scenario 3's sideways path swings ±10% every day. That is a
high-volatility regime, not a typical month: the −8.77% in 10 days, and the
−24.1% a month extrapolated from it (three 10-day blocks), overstate the
decay a holder should expect in ordinary conditions. The decay scales with
the square of the daily move — each 2-day cycle multiplies the NAV by
(2 − 1.10) × (2 − 1/1.10) = 0.9818 at ±10%, but by (2 − 1.02) ×
(2 − 1/1.02) = 0.99922 at ±2% — so the volatility regime matters more than
the horizon. At ±2% a day (stylized realistic daily moves: BTC realized
volatility of roughly 40–60% a year is about 2–3% a day) the same 30-day
sideways window costs only −1.17%. The decay is real — it is the model,
not the execution — but the report's headline monthly figure is a
high-volatility figure, not a typical-month figure.

Scenarios 8–9 priced only the position fee. The borrow fee and price
impact parameters existed in the cost model (`borrow_bps_per_day`,
`price_impact_bps` in `daily_settlement_cost_usd`) but no scenario ever
used them, so the borrow fee was unmodeled in practice (adversarial review
finding C3). Scenario 19 prices the full stack on the realistic-volatility
path: taker 0.045% per side + borrow 2 bps/day + impact 2 bps = 0.30% of
the NAV per day, −66.6% a year if settled in full every day — worse than
the −48.2% taker-only figure. The 2 bps figures are illustrative
sensitivity parameters, not venue quotes; the point is that the model now
prices them, and that the funding baseline (+0.06% of the NAV per day)
does not cover the full stack.

## Intermediate volatility (±5%) — the ladder

Scenarios 3, 18 and 23 are the same 30-day sideways idea at three daily
moves — ±10%, ±2% and ±5% — so the decay's square law is now measured at
three points, not two. Each 2-day cycle multiplies the NAV by
(2 − 1.10) × (2 − 1/1.10) = 0.9818 at ±10%, by (2 − 1.05) ×
(2 − 1/1.05) = 0.99524 at ±5%, and by (2 − 1.02) × (2 − 1/1.02) =
0.99922 at ±2% — so the monthly decay is −24.06% at ±10%, −6.91% at
±5% and −1.17% at ±2%. Scenario 23 ends at a NAV of 83,781.36 (DOWN
93.09, redemption 0.9309 BTC), between scenario 3's 82,110.34 and
scenario 18's 88,946.97. Scenario 24 is the ±5% path NET of the same
full daily settlement stack as scenario 19 (taker 0.045% per side +
borrow 2 bps/day + price impact 2 bps = 0.30% of the NAV per day): the
stack costs the same per day as on the ±2% path, so the gap to scenario
19's NET NAV (81,276.09) is pure volatility — the heavier decay at ±5%
takes the NET NAV to 76,535.21 (−14.96%, NET DOWN 85.04, NET redemption
0.8504 BTC). Over its 30 days the ±5% path NET of the full stack loses
more than the ±10% path lost NET of taker-only costs in 10 days
(−10.42%, scenario 8): the longer horizon and the heavier stack
outweigh the lighter decay. The ladder's message, NET as well as gross:
the volatility regime, not the horizon, decides what a sideways month
costs.

## Liquidation boundary (C1)

The gross model zeroes the NAV at +100% in one period — that is the
model's floor, not the liquidation. On a real perp the short is
liquidated at about +50% in one period: the short notional is 2x the NAV
and the margin is in dollars, so the short's loss of 2x the move equals
the whole margin at +50%. The margin cannot be in wBTC to dodge this:
on GMX v2 a short takes stablecoin collateral — wBTC posted as margin is
swapped to USDC — and on Hyperliquid the margin asset is USDC as well,
so on both candidate venues the margin is fixed in dollars and does not
appreciate with BTC. An earlier note in `RELATORIO_VIABILIDADE.md`
argued the boundary was ~+98% by pricing the liquidation with wBTC
margin via the GMX v2 SDK formula; that premise does not apply to a
short on GMX v2 (shorts take stablecoin collateral), so the note was
corrected — see the report's Adendo. The boundary is per rebalance
period, not per total move: a +60% rise spread over two days (+25.2%
then +27.8%, BTC's largest daily gain since 2014 first) survives both
days with daily rebalancing and ends at a NAV of 48,605.04, because
neither day's move crosses +50%. The model uses +50% as the optimistic
boundary — maintenance margin and liquidation fees pull it slightly
below. Scenarios 20–22 carry a LIQ track (`liquidation_boundary`
parameter of `run_series`, `liq_nav_usd` in `results.csv`): the gross
model with the boundary applied, zero from the day a period's rise
reaches it, terminal. Scenario 20 is the +50% day of scenario 2:
gross NAV 45,000, LIQ NAV 0 — the reference example's +50% row is the
model's number only. Scenario 21 is scenario 5's path: the +60% day 1
already crosses the boundary, so the LIQ NAV is zero from day 1, not
36,000 then 14,400 — scenario 5's −84% is fiction on a real perp, the
real loss is −100% on day 1. Scenario 22 is +45% in one day, just below
the boundary: gross and LIQ NAV are both 49,500 (DOWN 55, redemption
0.3793 BTC) — five points of rise separate keeping 55% of the NAV from
keeping nothing, so the boundary is a cliff, not a slope.

## USDC depeg and redemption-swap stress (M6)

Scenarios 25–26 quantify the two stress cases the adversarial review
finding M6 asked for — both for the Tese 11 USDC-collateral design, not
the current wBTC-collateral one. Under Tese 11 the whole NAV is in USDC,
so a depeg cuts the NAV by the depeg itself, whatever BTC does: USDC
traded at $0.87 in March 2023, a 13% depeg. And redeeming in BTC means
the vault market-buys wBTC with USDC at exit, so the swap cost scales
with the redemption multiple — in the +159% scenario the vault must buy
7.44x the deposited BTC on the open market, in a crash, when liquidity
is thinnest.

Scenario 25 holds BTC flat at 90,000 for 10 days and moves only the peg
(`peg` parameter of `run_series`, `peg_nav_usd` in `results.csv`): 1.00
on days 0–1, 0.87 on days 2–8, back to 1.00 from day 9. The PEG NAV
falls to 78,300 (DOWN 87, redemption 0.87 BTC) for the seven depegged
days and recovers in full when the peg does — the loss is only realized
by a holder who redeems during the depeg. The venue is assumed to keep
marking USDC at $1.00 (as Hyperliquid does), so the short's margin is
untouched; if the venue marked to the depegged price, the margin would
fall 13% too and the liquidation boundary would tighten — a
second-order effect, not modeled here.

Scenario 26 is scenario 4's path with a 100 bps stress impact on the
exit swap (`redemption_swap_bps` parameter, `swap_nav_usd` in
`results.csv`): the SWAP redemption is 7.3644 BTC instead of 7.4388, a
0.0744 BTC haircut (US$ 2,334.37), 2.48x the 0.03 BTC the same 100 bps
costs on scenario 1's 3 BTC redemption — the cost scales with the
redemption multiple. The 100 bps is an illustrative stress assumption,
not a venue quote: at 10 bps the redemption is 7.4313 BTC, at 500 bps
7.0668 BTC. Combined with the depeg, the two stresses multiply:
0.87 x 0.99 = 0.8613.

## Scenarios

1. BTC 90,000 -> 45,000 (-50% in 1 day): NAV 90,000 -> 135,000, DOWN
   100 -> 150, redemption 3 BTC.
2. BTC 90,000 -> 135,000 (+50% in 1 day): NAV 90,000 -> 45,000, DOWN
   100 -> 50, redemption 0.33 BTC.
3. Volatile sideways BTC for 10 days (ends at 90,000): NAV falls 8.77%
   (volatility decay), DOWN goes to 91.23, redemption 0.9123 BTC.
4. BTC falls 10% a day for 10 days (to 31,381.06): NAV rises 159.37%
   (to 233,436.82), DOWN goes to 259.37, redemption 7.4388 BTC.
5. BTC rises 60% a day for 2 days (to 230,400): NAV falls 84% (to
   14,400), DOWN goes to 16, redemption 0.0625 BTC. Without rebalancing the NAV
   would have zeroed; with it, it doesn't zero — in the gross model.
   On a real perp the +60% day 1 already crosses the +50% liquidation
   boundary (C1) and the short is liquidated: see scenario 21, where the
   same path ends at a LIQ NAV of zero on day 1 instead of 14,400.
6. BTC 90,000 -> 180,000 (+100% in 1 day): NAV 90,000 -> 0, DOWN
   100 -> 0, redemption 0 BTC. The vault is terminal: once the NAV zeroes
   there is no recovery, even if BTC falls back afterwards. This is the
   terminal-vault case from `docs/RISKS.md` §1 (and the whitepaper §5 table).
7. Same volatile sideways prices as scenario 3, but the short pays funding
   of −10 bps/day: NAV falls 10.60% over the 10 days (to 80,460.42), DOWN
   goes to 89.40, redemption 0.8940 BTC — versus −8.77% / 82,110.34 /
   0.9123 BTC without funding. The extra −1.83 points is the funding cost:
   each day the short pays 0.20% of the NAV at the start of the day
   (10 bps on the 2x short notional). Worked example, day 1: BTC +10% moves
   the NAV 90,000 -> 81,000, then funding of −10 bps × 2 × 90,000 = −180
   settles, leaving 80,820.00.
8. Same volatile sideways prices as scenario 3, NET of a full daily
   settlement at Hyperliquid taker fees (0.045% per side = 0.18% of the NAV
   per day): NET NAV falls 10.42% over the 10 days (to 80,624.06), NET DOWN
   goes to 89.58, NET redemption 0.8958 BTC — versus −8.77% / 82,110.34 /
   0.9123 BTC gross. The settlement cost alone is −1.65 points in 10 days;
   at this daily rate it compounds to −48.2% per year.
9. Same prolonged drop as scenario 4, NET of the same full daily settlement:
   NET NAV rises 155.16% over the 10 days (to 229,644.95), NET DOWN goes to
   255.16, NET redemption 7.3179 BTC — versus +159.37% / 233,436.82 /
   7.4388 BTC gross. The drop is large enough that the trade stays very
   profitable net; the gap (+159.37% gross vs +155.16% net) is the
   settlement cost paid each day.
10. Same volatile sideways prices as scenario 3, NET of a weekly settlement
    (every 7 days) at Hyperliquid maker fees (0.015% per side = 0.06% of
    the NAV per settlement): NET NAV falls 8.83% over the 10 days (to
    82,055.60), NET DOWN goes to 91.17, NET redemption 0.9117 BTC — versus
    −8.77% / 82,110.34 / 0.9123 BTC gross. Over 10 days only day 7 settles,
    so the drag is a single 0.06% charge (day 7: 85,179.62 → 76,661.66 by
    price, minus 51.11 of settlement cost, leaving 76,610.55); the −3.1%
    per year is the extrapolation of that per-settlement cost, not
    something the 10 days measure directly.
11. Same prices and maker fees as scenario 10, but settled every day: NET
    NAV falls 9.32% over the 10 days (to 81,612.20), NET DOWN goes to
    90.68, NET redemption 0.9068 BTC. The comparison with scenario 10
    isolates the frequency effect at the same fee level: ten daily maker
    charges cost about 9x the single weekly one over these 10 days, and
    the annualized drags are −19.7% (daily) vs −3.1% (weekly) — the two
    numbers the viability report's Tese 3 claims, now verified in
    simulation.
12. Same volatile sideways prices as scenario 3, but the short RECEIVES
    funding of +3 bps/day on the 2x notional (+0.06% of the NAV per day):
    the Hyperliquid baseline of the viability report's Tese 5 (+21.9% per
    year simple, +24.5% compounded). NAV falls only 8.21% over the 10 days
    (to 82,611.21), DOWN goes to 91.79, redemption 0.9179 BTC — versus
    −8.77% / 82,110.34 / 0.9123 BTC without funding. The funding added
    +500.87 over the 10 days. Worked example, day 1: BTC +10% moves the
    NAV 90,000 -> 81,000, then funding of +3 bps × 2 × 90,000 = +54
    settles, leaving 81,054.00. Note the baseline rounds the observed 2025
    figure up slightly: +21.2%/year is 0.058%/day of the NAV, i.e. 2.90
    bps/day on the notional, not 3.00.
13. Same prices and funding as scenario 12, NET of the weekly maker
    settlement of scenario 10: the combined account of Teses 3+5 (funding
    revenue minus the weekly settlement cost). NET NAV falls 8.27% over
    the 10 days (to 82,556.18), NET DOWN goes to 91.73, NET redemption
    0.9173 BTC — above scenario 3's gross NAV (82,110.34) and above
    scenario 10's NET NAV (82,055.60), which had the same settlement cost
    but no funding. On day 7 the funding received (+51.29) exactly cancels
    the weekly settlement cost (51.29), because both are 0.06% of the NAV
    at the start of the day — at this baseline, one day of funding pays
    one weekly settlement. The +0.051%/day combined figure from the report
    (funding +0.06%/day minus the weekly charge amortized over 7 days) is
    the same arithmetic, now checked against a simulated path.
14. Same prices, funding and weekly maker settlement as scenario 13, plus
    the explicit rebalance fee of the viability report's Tese 9 in its
    performance-fee form: 20% of the positive funding received is diverted
    to the reserve instead of the NAV. NET NAV falls 8.38% over the 10 days
    (to 82,455.84), NET DOWN goes to 91.62, NET redemption 0.9162 BTC —
    below scenario 13's NET NAV (82,556.18, the fee takes a slice of the
    funding) but above scenario 10's (82,055.60, same settlement cost, no
    funding). The reserve ends at US$ 99.13 — about 1.9x the single weekly
    settlement cost (51.29), so the fee paid for the rebalance and left a
    surplus. Worked example, day 1: BTC +10% moves the NAV 90,000 ->
    81,000, funding of +54 settles with 20% diverted (+10.80), leaving
    81,043.20.
15. Same prices, funding and weekly maker settlement as scenario 13, plus
    the explicit rebalance fee in its annual-fee form: 1%/year on the NAV,
    charged daily. NET NAV falls 8.30% over the 10 days (to 82,533.26),
    NET DOWN goes to 91.70, NET redemption 0.9170 BTC — just below scenario
    13's NET NAV (82,556.18) and above scenario 10's (82,055.60). The
    reserve ends at US$ 22.64 — about 44% of the single weekly settlement
    cost (51.29), not enough to pay for it alone. Annualized, 1%/year funds
    only about a third of the −3.1%/year weekly maker cost (1.0 / 3.1 =
    0.32), so without funding revenue the fee would have to be about
    3.1%/year to fully pay for the rebalance. Worked example, day 1: BTC
    +10% moves the NAV 90,000 -> 81,000, funding +54 settles in full, then
    the annual fee (90,000 x 1% / 365 = 2.47) is charged, leaving 81,051.53.
16. The −50% day of scenario 1, but the short is only 0.8x the NAV: the
    biggest short a spot loan can fund at an 80% LTV (Aave), the viability
    report's Tese 6. Net exposure +0.2x, so the token LOSES 10% on the day
    BTC falls 50%: NAV 90,000 -> 81,000, DOWN 100 -> 90, redemption 1.8
    BTC — where the real DOWN gains 50% (NAV 135,000, DOWN 150,
    redemption 3 BTC). The mirror day (+50%) gains 10% instead (NAV
    99,000, DOWN 110, redemption 0.7333 BTC): a hedge that pays when BTC
    rises is a long, not an inverse token.
17. Same volatile sideways prices as scenario 3, with the same 0.8x short:
    NAV GAINS 0.73% over the 10 days (to 90,656.45), DOWN goes to 100.73,
    redemption 1.0073 BTC — where the real DOWN loses 8.77% (82,110.34 /
    91.23 / 0.9123 BTC). Each 2-day cycle multiplies the NAV by 1.02 x
    0.9818 = 1.00145. Worked example, day 1: BTC +10% moves the NAV
    90,000 -> 91,800; day 2: BTC −9.09% moves it 91,800 -> 90,130.91.
    Same path, opposite sign: the loan hedge behaves like a small long
    position, not like DOWN.
18. Realistic-volatility sideways BTC for 30 days (alternates +2% / −1.96%,
    ends at 90,000): NAV falls 1.17% (to 88,946.97), DOWN goes to 98.83,
    redemption 0.9883 BTC — against −8.77% / 82,110.34 / 0.9123 BTC in 10
    days at ±10% (scenario 3). Each 2-day cycle multiplies the NAV by 0.98
    x 1.0196 = 0.99922. Worked example, day 1: BTC +2% moves the NAV
    90,000 -> 88,200; day 2: BTC −1.96% moves it 88,200 -> 89,929.41.
19. Same realistic-volatility path as scenario 18, NET of the full daily
    settlement cost stack (taker 0.045% per side + borrow 2 bps/day + price
    impact 2 bps = 0.30% of the NAV per day): NET NAV falls 9.69% over the
    30 days (to 81,276.09), NET DOWN goes to 90.31, NET redemption 0.9031
    BTC — below scenario 3's gross NAV (82,110.34), so the heavier per-day
    cost outweighs the lighter decay, but above scenario 8's NET NAV
    (80,624.06), so the realistic path still loses less overall than the
    ±10% path at taker-only costs. At this daily rate the drag compounds to
    −66.6% per year. Worked example, day 1: BTC +2% moves the NAV 90,000
    -> 88,200, minus the 270.00 settlement cost, leaving 87,930.00.
20. The +50% day of scenario 2, with the liquidation boundary (C1):
    gross NAV 45,000 (DOWN 50, redemption 0.3333 BTC), LIQ NAV 0 —
    the short loses 2 x 50% = 100% of the margin, so the position is
    liquidated and the vault is terminal. The reference example's +50%
    row is the model's number only; on a real perp the holder keeps
    nothing from that day.
21. Same path as scenario 5 (+60% a day for 2 days), with the
    liquidation boundary: gross NAV 36,000 on day 1 and 14,400 on day 2,
    LIQ NAV 0 from day 1 — the +60% day 1 already crosses the +50%
    boundary. Scenario 5's −84% is the gross model's number; on a real
    perp the loss is −100% on day 1.
22. BTC +45% in 1 day, just below the +50% boundary: gross and LIQ NAV
    are both 49,500 (DOWN 55, redemption 0.3793 BTC) — the short loses
    2 x 45% = 90% of the margin and survives with 10% to spare. Five
    points of rise separate keeping 55% of the NAV (scenario 22) from
    keeping nothing (scenario 20): the boundary is a cliff, not a slope.
23. Intermediate-volatility sideways BTC for 30 days (alternates +5% /
    −4.76%, ends at 90,000): NAV falls 6.91% (to 83,781.36), DOWN goes
    to 93.09, redemption 0.9309 BTC — between −24.06% a month at ±10%
    (scenario 3) and −1.17% at ±2% (scenario 18). Each 2-day cycle
    multiplies the NAV by 0.95 x 1.0476 = 0.99524. Worked example, day
    1: BTC +5% moves the NAV 90,000 -> 85,500; day 2: BTC −4.76%
    moves it 85,500 -> 89,571.43.
24. Same intermediate-volatility path as scenario 23, NET of the full
    daily settlement cost stack (taker 0.045% per side + borrow 2 bps/day
    + price impact 2 bps = 0.30% of the NAV per day): NET NAV falls
    14.96% over the 30 days (to 76,535.21), NET DOWN goes to 85.04, NET
    redemption 0.8504 BTC — below scenario 19's NET NAV (81,276.09),
    so the gap is pure volatility (the stack costs the same per day on
    both paths), and below scenario 8's NET NAV (80,624.06), so the
    ±5% path NET of the full stack loses more in 30 days than the ±10%
    path lost NET of taker-only costs in 10 days. Worked example, day
    1: BTC +5% moves the NAV 90,000 -> 85,500, minus the 270.00
    settlement cost, leaving 85,230.00.
25. USDC depeg stress (M6, Tese 11): BTC flat at 90,000 for 10 days,
   USDC at $0.87 on days 2–8 (March 2023 low) and back to $1.00 from
   day 9 — under the USDC-collateral design the whole NAV is in USDC,
   so its true USD value is NAV x peg. The PEG NAV falls 13% to
   78,300 (DOWN 87, redemption 0.87 BTC) for the seven depegged days
   and recovers in full when the peg does (90,000, DOWN 100,
   redemption 1.0000 BTC from day 9) — the loss is only realized by a
   holder who redeems during the depeg. The venue is assumed to keep
   marking USDC at $1.00, so the short's margin is untouched; if it
   marked to the depegged price, the margin would fall 13% too and the
   liquidation boundary would tighten.
26. Redemption-swap stress (M6, Tese 11): the same prolonged fall as
   scenario 4 (BTC −10% a day for 10 days, gross redemption 7.4388
   BTC), with a 100 bps stress impact on the exit swap — under the
   USDC-collateral design, redeeming in BTC means the vault
   market-buys wBTC with USDC at exit, so the swap takes 1% of the
   NAV (US$ 2,334.37). The SWAP redemption is 7.3644 BTC (SWAP NAV
   231,102.45, SWAP DOWN 256.78) — a 0.0744 BTC haircut, 2.48x the
   0.03 BTC the same 100 bps costs on scenario 1's 3 BTC redemption:
   the cost scales with the redemption multiple, and the biggest
   redemptions happen exactly in a crash, when liquidity is thinnest.
   The 100 bps is an illustrative stress assumption, not a venue
   quote: at 10 bps the redemption is 7.4313 BTC, at 500 bps 7.0668
   BTC. Combined with the depeg, the two stresses multiply: 0.87 x
   0.99 = 0.8613.
27. T15 put-vault comparison (tese radical T15, integrada 2026-12-11):
   not computed by `simulate.py` — cross-referenced from
   `sim_t15_puts.py` / `results_t15_puts.csv` (Black-Scholes deep
   in-the-money puts, strike 1.33x spot at roll, 30-day expiry, IV
   60%, spread 50 bps on premium) and printed as Scenario 27. The
   put vault survives the +50% day (NAV US$ 68,740.38, −23.62%,
   redemption 0.5092 BTC) and the +100% day (NAV US$ 85,591.64,
   −4.90%, redemption 0.4755 BTC) where the perp is liquidated to
   zero — but that survival is the tracking error: −23.62% instead
   of the −50% target, −4.90% instead of −100%. On a realistic
   sideways year it costs −20.65%/yr (NAV US$ 71,411.02; theta
   −US$ 7,073.19, gamma +US$ 2,888.43, execution −US$ 4,331.24),
   vs −54.20%/yr for daily perp settlement and ~−7.6%/yr for the
   USDC weekly package. The ATM variant is rejected: −94.04%/yr
   (NAV US$ 5,367.24) and it gains +11.43% on the +50% day. Full
   analysis in `teses-radicais/T15_opcoes-puts.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 15).
28. T16 DLC-vault comparison (tese radical T16, integrada 2026-12-11):
   not computed by `simulate.py` — cross-referenced from
   `sim_t16_dlc.py` / `results_t16_dlc.csv` (peer-to-peer Discreet Log
   Contract on Bitcoin L1: vault locks 1 BTC, provider locks 2 BTC,
   7-day legs, payout NAV(P)/P capped to the 3 BTC locked, 5-of-7
   FROST oracle set over a 1-hour TWAP) and printed as Scenario 28.
   The DLC survives the +50% day (NAV US$ 45,000, exactly the model)
   that liquidates the perp, keeps −1x exact inside the covered range
   and decays less sideways (S3: US$ 88,363.64 vs model US$ 82,110.34),
   but the crash gain is capped and compounds only weekly (S4:
   US$ 164,137.15 vs model US$ 233,436.82) and two +60% days inside one
   leg still zero it (S5: US$ 0 vs model US$ 14,400). At the
   SATD-default 3% APY premium it costs −6.58%/yr of NAV (premium
   6.00% + on-chain 0.58%); the breakeven premium vs the section-10
   package is −5.11% APY. A failed roll leaves the vault unhedged
   (long BTC) until a new provider is found — US$ 34,996.98 missed on
   the crash path. Full analysis in `teses-radicais/T16_dlc-p2p.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 16).
29. T17 monthly-target comparison (tese radical T17, integrada 2026-12-11):
   not computed by `simulate.py` — cross-referenced from
   `sim_t17_mensal.py` / `results_t17_mensal.csv` (same NAV formula,
   NAV(P) = NAV0 * (2 − P/P0), re-anchored once per 30 days instead of
   every day; M8 re-anchors at a ±20% band; M5-1x is the same rally
   with a 1x short on USDC collateral) and printed as Scenario 29.
   Monthly maker settlement costs −0.72%/yr (2x) or −0.36%/yr (1x,
   USDC), cheaper than the USDC weekly package (−1.55%/yr), and
   sideways months end exactly flat (M1–M3: US$ 90,000) where the daily
   token loses −1.17% (±2%), −6.91% (±5%) and −24.06% (±10%). But the
   effective daily leverage drifts: −1.50x at +20% month-to-date,
   −0.375x at −45%, and the +50% liquidation boundary becomes per
   month — a steady +2%/day rally liquidates the 2x vault on day 21
   (M5: LIQ US$ 0; day 20 NAV US$ 46,264.73, leverage −2.891x), while
   the daily token survives at US$ 49,093.59. In a steady crash the
   monthly token underpays (M4: US$ 130,906.41, +45.45%, vs daily
   US$ 163,022.54, +81.14%; 23 of 30 days outside the promise band);
   on a V-shape round trip it wins (M6: flat vs daily −1.68%). The
   20% band variant survives the rally (M8: US$ 42,875.08, −52.36%,
   NET US$ 42,776.34, 3 settlements, max leverage −1.561x); the 1x
   USDC variant survives too (M5-1x: US$ 16,977.46, NET US$ 16,950.46)
   but its leverage drifts to −9.602x. Borrow is time-based and is NOT
   saved (2 bps/day = −13.59%/yr; monthly taker 2x + borrow =
   −15.43%/yr); funding at the 2026 rate pays for the monthly
   settlement ~15x over (M9: +US$ 826.20 funding, NET US$ 90,772.20,
   +0.86%). Full analysis in `teses-radicais/T17_alvo-mensal.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 17).

30. T18 signal-based rebalancing comparison (tese radical T18,
   integrada 2026-12-11): not computed by `simulate.py` —
   cross-referenced from `sim_t18_sinal.py` / `results_t18_sinal.csv`
   (same NAV formula, NAV(P) = NAV0 * (2 − P/P0), but re-anchored only
   when |7-day BTC momentum| ≥ 5% — 10% in the strict T18-S variant —
   with a 14-day backstop; USDC maker cost 0.03%/settlement, funding
   zero) and printed as Scenario 30. In quiet sideways the signal sits
   still and avoids decay (30 days at ±2%: NAV US$ 89,947.09, −0.06%,
   2 settlements, vs daily US$ 88,149.45, −2.06%, and weekly
   US$ 89,751.03); in trends it tracks better than the weekly calendar
   (crash −10%/day ×10: +102.31% vs weekly +93.35%, daily +158.67%;
   seeded regime year: −8.44% vs weekly −37.46%, daily −15.64%). But
   the 5% threshold is too sensitive for a ~2%/day market: 136 and 146
   fires on the two seeded years, −4.00%/yr and −4.29%/yr execution
   drag against the weekly package's −1.55%/yr. The strict 10% variant
   beats weekly on cost in the random-walk year (−1.16%/yr, 39 fires,
   NAV US$ 163,906.58) and not in the regime year (−2.46%/yr, 83
   fires, NAV US$ 84,825.70). Three failure modes are structural: at
   ±5% sideways 11 of 12 T18 fires whipsawed (momentum cannot tell a
   periodic oscillation from a trend); the 7-day window is blind for
   the first 6 days of a trend (−21.79% behind daily on crash day 7);
   and a +45% single-day jump leaves NAV US$ 49,500 with or without
   the signal — the C1 liquidation boundary does not move. The vol
   variant (T18-V) is worse everywhere it differs and is discarded in
   the thesis. Verdict: do not adopt as written; keep as a candidate
   trigger and let the real-history backtest (M9) decide the strict
   variant. Full analysis in `teses-radicais/T18_rebalanceamento-por-sinal.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 18).

31. Path-correlated funding (M8 of the adversarial review, disposed
   2026-12-11): scenarios 7 and 12–15 charge funding as a constant
   bps/day, but real funding follows the perp–spot premium, which
   follows market direction — positive in rallies (the short
   receives while losing), negative in crashes (the short pays
   while winning): a partial hedge of the directional PnL. Scenario
   31 models funding = 1.53 + 300·r bps/day on the 2x notional
   (r = the day's BTC return; 1.53 bps/day is the 2026 baseline,
   5.6%/yr on the notional with 20.1% of hours negative — a
   distribution, not a constant; the 300 slope is an illustrative
   sensitivity, NOT calibrated — calibrating it is M9 backtest
   work), gross of execution costs, against funding zero and the
   constant +3 bps/day of scenarios 12–15. Crash −10%/day ×10:
   correlated NAV US$ 221,630.90 (funding paid US$ 7,947.60) vs
   US$ 233,436.82 at zero and US$ 234,713.24 at constant +3 — the
   constant overstates the crash gain. Rally +5%/day ×10:
   US$ 55,791.21 (funding received US$ 2,422.03) vs US$ 53,886.32
   at zero and US$ 54,227.63 at constant — the short is more
   resilient than the constant model says. Sideways scenario-3
   path: US$ 83,039.95, above constant +3 (US$ 82,611.21), because
   +10% days pay +31.53 bps while −9.09% days charge −25.74 bps.
   Neither tail changes the Tese 1/4/7 recommendations; funding
   quoted without the path is incomplete.

32. T19 paired UP/DOWN vault comparison (tese radical T19, added
   2026-12-11): not computed by `simulate.py` — cross-referenced from
   `sim_t19_pareado.py` / `results_t19_pareado.csv` and printed as
   Scenario 32. A second token, UP, deposits on the long side of the
   same vault (7-day epochs, NAV_DOWN = NAV0·(2 − P/P0)); there is no
   external short — no venue, funding, margin, bridge (M7) or async
   execution (Tese 4). Two variants share the DOWN payoff: stable 1:1
   (USDC pools, NAV_UP = 2·NAV0 − NAV_DOWN; breaks BTC backing,
   redemption needs the scenario-26 swap) and BTC 1:2 (DOWN 1 BTC,
   UP 2 BTC, UP is a +2x token that zeroes at −50% per epoch; 1:1 in
   BTC cannot pay the DOWN claim at −50% — US$ 135,000 owed by a
   US$ 90,000 pool). Against the weekly USDC perp package the paired
   vault saves only the maker drag (−1.55%/yr; flat 28d US$ 90,000
   vs perp US$ 89,892.05) and forfeits positive funding (perp+funding
   US$ 90,277.94 flat, US$ 32,665.63 in the +5%/day rally vs paired
   US$ 31,637.69) while paying no negative funding in a crash
   (−10%/day ×14: paired US$ 208,402.23 vs perp+funding
   US$ 201,541.00). The terminal boundary does not move (+100% in an
   epoch zeroes both). The binding constraint is demand for UP, and
   re-pairing is pro-cyclical: after a −50% epoch only 33.3% of the
   DOWN pool re-pairs without US$ 90,000 of new UP money. Verdict:
   hybrid layer candidate, not a perp replacement. Full analysis in
   `teses-radicais/T19_vault-pareado-up-down.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 19).

33. T20 dated quarterly futures comparison (tese radical T20, added
   2026-12-11, quantifying Tese 13 of the viability report): not
   computed by `simulate.py` — cross-referenced from
   `sim_t20_futuros.py` / `results_t20_futuros.csv` and printed as
   Scenario 33. USDC collateral, 1x short, weekly steps over 52
   weeks: the weekly perp package (full settle 0.03% of NAV plus
   funding at the 2026 baseline +5.6%/yr on the notional) against a
   quarterly future with weekly delta adjustment (maker 0.015% on
   the delta only, quarterly roll 0.03% of NAV, basis locked at
   entry instead of floating funding) and the same future held
   unadjusted for the quarter. At a neutral basis of +5.6%/yr the
   delta-adjusted future ends the flat year at US$ 95,094.49 vs the
   perp's US$ 93,708.98, with a break-even basis of +4.13%/yr;
   backwardation at −10%/yr leaves it at US$ 81,353.04. The gap is
   the weekly full-settle fee the delta adjustment avoids — and a
   perp can delta-adjust too, so the measured advantage belongs to
   the package's cost model, not to futures; what futures buy is
   carry locked per quarter, paid with centralized-venue custody.
   The unadjusted future is T17 with a quarter: it wins sideways
   (US$ 94,176.61 vs US$ 83,847.63) and loses in trends (crash
   US$ 164,980.29 vs US$ 330,267.45). Full analysis in
   `teses-radicais/T20_futuros-datados.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 20).

34. T21 volatility-target leverage comparison (tese radical T21,
   added 2026-12-11): not computed by `simulate.py` —
   cross-referenced from `sim_t21_vol.py` / `results_t21_vol.csv`
   and printed as Scenario 34. Questions the fixed -1x target:
   adaptive L = clip(3.5%/RMS(last 4 weekly returns), 0.25, 1.0)
   on the weekly USDC package, against fixed L=1 and fixed L=0.5
   (the honest -0.5x ruler). Adapt wins only the sustained violent
   sideways (+10%/-9.09% weekly: US$ 79,088.18 vs 58,200.46
   fixed-1 and 76,880.63 fixed-0.5) and pays with the crash
   (-10%/wk x13: US$ 185,750.88 vs 323,097.62 fixed-1, 42% of the
   gain given up; crash after volatility: US$ 132,447.68, below
   even fixed-0.5). It dies on the week-1 +100% ambush like
   fixed-1 (fixed-0.5 survives with US$ 45,942.78) and is blind to
   a calm +2%/week trend (L stays 1 all year, US$ 32,812.03). The
   rule is symmetric — it cannot tell good volatility (crash) from
   bad (sideways); no vol target wins both (2.5% target: sideways
   US$ 81,772.31, crash US$ 170,025.96). Verdict: no vol-target
   product; if a lower-leverage series ever exists it should be
   fixed -0.5x, and leverage reduction should be asymmetric
   (Tese 7). Full analysis in
   `teses-radicais/T21_alavancagem-por-volatilidade.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 21).

35. T22 collateral-yield comparison (tese radical T22, added
   2026-12-11): not computed by `simulate.py` — cross-referenced
   from `sim_t22_yield.py` / `results_t22_yield.csv` and printed as
   Scenario 35. Questions idle collateral: the collateral is the
   short's margin, so segregating a fraction f to earn yield
   (illustrative y=4%/yr, not a quote) shrinks margin to (1-f)*NAV,
   lowers the weekly liquidation boundary to +(1-f) and leaves a
   floor of f*NAV after liquidation. Yield is just f*y per year
   (flat: SEG-0.5 US$ 95,600.17 vs 93,708.98 base) and does not fix
   sideways decay — break-even is 16.67%/yr on the segregated half
   (86.42%/yr volatile sideways). The large effect is the floor:
   +100% week 1 leaves SEG-0.5 at US$ 47,767.02 while base and
   on-margin yield zero; SEG-0.75 even "wins" a +30%/week rally by
   liquidating in week 1. That is a knock-out with floor, bought
   with intraday whipsaw (+60% intraday closing flat: base 90,000,
   SEG-0.5 45,000-61,875 depending on keeper timing) and
   third-party risk on the collateral (a 20% haircut on the
   segregated half erases 5.3 years of yield). Verdict: yield is
   not a viability argument; segregation, if ever, is a named
   knock-out product competing with Tese 7. Full analysis in
   `teses-radicais/T22_rendimento-do-colateral.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 22).

The script has a check at the end that fails if scenarios 1 and 2 don't
match the reference example exactly, if scenario 6 doesn't zero the NAV, or
if scenario 7 doesn't end below scenario 3 with the expected numbers. It
also checks scenarios 8–9: same prices as scenarios 3–4, so their gross NAV
must be identical and their net NAV strictly lower every day after day 0,
with the day-1 and final net values checked against hand-computed and
independently cross-checked (Decimal) numbers. It also checks scenarios
10–11: same prices as scenario 3, so their gross NAV must be identical; the
weekly scenario's net NAV must equal the gross one on days 1–6 and drop
below it from day 7 on, the daily one must be below the gross one every day
after day 0, and the day-7 (weekly) / day-1 (daily) and final net values are
checked against hand-computed and independently cross-checked (Decimal)
numbers, including the −3.1% (weekly) and −19.7% (daily) annualized drags.
It also checks scenarios 12–13: scenario 12 has no costs, so its net NAV
must equal its gross NAV, and it must end above scenario 3 (funding
received); scenario 13's gross NAV must equal scenario 12's, its net NAV
must equal the gross one on days 1–6 and drop below it from day 7 on, and
it must end above scenario 10's NET NAV and above scenario 3's gross NAV,
with the day-1 (scenario 12) / day-7 (scenario 13) and final values checked
against hand-computed and independently cross-checked (Decimal) numbers,
including the +21.9%/year simple (+24.5% compounded) funding baseline and
the 2.90 bps/day conversion of the observed 2025 figure. It also checks
scenarios 14–15: same prices, funding and weekly settlement as scenario 13,
so their gross NAV must equal scenario 12's, and their net NAV must be below
the gross one every day after day 0 and end below scenario 13's NET NAV but
above scenario 10's, with the day-1 / day-7 and final net values and the
final reserves checked against hand-computed and independently cross-checked
(Decimal) numbers, including the fee sizing — a 20% performance fee on the
+21.9%/year funding baseline is +4.38%/year into the reserve against a
−3.1%/year weekly maker cost, and a 1%/year NAV fee covers only about a
third of that cost. It also checks scenarios 16–17: on the −50% day the
0.8x-short NAV must be 81,000 (DOWN 90, redemption 1.8 BTC) — below the
starting NAV where scenario 1's is above it — and the mirror +50% day,
checked inline, must give 99,000 (DOWN 110, redemption 0.7333 BTC); on
the sideways path the 0.8x-short NAV must end at 90,656.45 (DOWN 100.73,
redemption 1.0073 BTC), above scenario 3's gross NAV and above the
starting NAV, with the day-1 (91,800.00) and day-2 (90,130.91) values
checked by hand and the final values cross-checked in Decimal; and the
default `short_multiple` = 2.0 must still give 135,000 on the −50% day.
The LTV arithmetic is checked too: −1x needs 200% LTV, and at 80% (85%)
the net exposure is +0.2x (+0.15x) — still long. It also checks scenarios
18–19: scenario 18 must end at a NAV of 88,946.97 (DOWN 98.83,
redemption 0.9883 BTC), above scenario 3's gross NAV, with the day-1
(88,200.00) and day-2 (89,929.41) values checked by hand and the monthly
decays checked as −1.17% at ±2% a day against −24.1% at ±10% a day; and
scenario 19's NET NAV must end at 81,276.09 (NET DOWN 90.31, NET
redemption 0.9031 BTC), below scenario 18's gross NAV every day after day
0 and below scenario 3's gross NAV at the end but above scenario 8's NET
NAV, with the day-1 (87,930.00) and day-2 (89,390.33) net values checked
by hand, the full cost stack checked as US$ 270.00 a day on a US$ 90,000
NAV, and its annualized drag checked as −66.6% against −48.2% for the
taker fee alone. It also checks scenarios 20–22: scenario 20's gross
NAV must still be 45,000 (the same as scenario 2's — the boundary does
not touch the gross model) while its LIQ NAV is zero; scenario 21's
gross NAV must be 36,000 on day 1 and 14,400 at the end while its LIQ
NAV is zero from day 1; scenario 22's gross and LIQ NAV must both be
49,500 (DOWN 55, redemption 0.3793 BTC). The boundary arithmetic is
checked too — a 2x short loses 100% of the margin at +50% and 90% at
+45% — and the per-period nature of the boundary: a +60% rise spread
over two days (+25.2% then +27.8%, 1.252 x 1.278 = +60.01% in total) must survive both days and end at
a NAV of 48,605.04, because neither day's move crosses +50%. It also
checks scenarios 23–24: scenario 23 must end at a NAV of 83,781.36
(DOWN 93.09, redemption 0.9309 BTC), between scenario 3's gross NAV and
scenario 18's, with the day-1 (85,500.00) and day-2 (89,571.43) values
checked by hand and the monthly decays checked as −1.17% at ±2% a day,
−6.91% at ±5% and −24.06% at ±10%; and scenario 24's NET NAV must end
at 76,535.21 (NET DOWN 85.04, NET redemption 0.8504 BTC), below scenario
23's gross NAV every day after day 0 and below scenario 19's NET NAV
(81,276.09) and scenario 8's NET NAV (80,624.06), with the day-1
(85,230.00) and day-2 (89,032.88) net values checked by hand. It also checks scenarios 25–26: scenario 25's gross NAV must stay 90,000 every day (BTC flat) while its PEG NAV is 78,300.00 (DOWN 87.00, redemption 0.8700 BTC) on days 2–8 and back to 90,000 from day 9 — a 13% depeg cuts the NAV 13% (US$ 11,700) regardless of BTC; and scenario 26's gross NAV must equal scenario 4's (233,436.82, redemption 7.4388 BTC) while its SWAP NAV is 231,102.45 (SWAP DOWN 256.78, SWAP redemption 7.3644 BTC) — a 0.0744 BTC haircut, US$ 2,334.37, 2.48x the haircut on scenario 1's redemption at the same 100 bps — with the combined depeg x swap factor checked as 0.87 x 0.99 = 0.8613 and the swap sensitivity checked at 10 bps (7.4313 BTC) and 500 bps (7.0668 BTC).

36. T23 staggered-tranches comparison (tese radical T23, added
   2026-12-11): not computed by `simulate.py` — cross-referenced
   from `sim_t23_escalonado.py` / `results_t23_escalonado.csv` and
   printed as Scenario 36. Questions the single weekly anchor of
   the section-10 package: seven tranches, each rebalancing on a
   different weekday, keep the same proportional maker cost
   (0.03% of NAV/week) but the aggregate NAV exists daily, so
   mint/redeem can be daily instead of the T+7 batch wait. Daily
   partial compounding ties flat (US$ 93,693.06 vs 93,693.04) and
   sideways, wins the crash (134,576.50 vs 133,082.89) and
   survives a fast rally far better (+10%/day x7: 24,080.81 vs
   4,900.21, no tranche liquidated). But a +100% one-day gap
   zeroes all seven tranches, phase luck is not diversified
   (10-day net-zero cycle amplitude 7,594.33 vs 7,117.16), the
   entrant buys average exposure (L_eff != 1, ~4x right after a
   +60% jump) and fixed keeper/gas cost is paid 7x per week.
   Verdict: candidate variant of the section-10 package, decided
   with it. Full analysis in
   `teses-radicais/T23_tranches-escalonadas.md`; decision summary
   in `DECISOES_TESES_1_4_7.md` (Tese 23).

37. T24 numeraire comparison (tese radical T24, added 2026-12-11):
   not computed by `simulate.py` — cross-referenced from
   `sim_t24_numerario.py` / `results_t24_numerario.csv` and printed
   as Scenario 37. Questions which numeraire the -1x target uses:
   the package is -1x in USD but about -2x in BTC near the anchor
   (-10% BTC week redeems +22.22% in BTC; crash redeems 14.1234 BTC
   vs 3.4523 for exact -1x-in-BTC anchoring). The BTC-anchored
   target has weekly USD factor 1-r^2 (rally +2%/wk and slide
   -2%/wk both end at US$ 88,146.97) — a linear BTC accumulator,
   not a USD inverse token. Daily delta hedging super-replicates
   its concave payoff (intraweek whipsaw 2.1637 BTC; +100% jump
   leaves US$ 90,277.40) and dies on a second +60% jump in the
   same week. Verdict: keep -1x in USD, name the numeraire in the
   docs; any BTC series is decided against T15, with the section-10
   package. Full analysis in `teses-radicais/T24_numerario-btc.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 24).

38. T25 smoothing-reserve comparison (tese radical T25, added 2026-12-11):
   not computed by `simulate.py` — cross-referenced from
   `sim_t25_reserva.py` / `results_t25_reserva.csv` and printed as
   Scenario 38. Questions whether each week/cohort must stand alone:
   retain part of good weeks' gains in a cash reserve and spend it on
   bad weeks (SUAVE retains 30% of gains, covers 50% of losses; FORTE
   50%/100%). Smoothing creates no money — totals differ from the
   package only by cash drag (volatile sideways US$ 62,373.44 vs
   58,200.46; crash US$ 279,922.07 vs 323,097.62, -13.4%) — and the
   insurance only exists for whoever already gained: a week-1 +100%
   ambush zeroes everything (reserve not yet funded, unlike T22's
   pre-funded floor), while crash-then-ambush leaves US$ 54,971.93.
   Path order matters at identical package results (crash-first vs
   rally-first differ by US$ 11,550.99) — that gap is transfer
   between cohorts, and pricing the reserve into mint/redeem removes
   it, leaving plain post-gain deleveraging. Verdict: do not adopt as
   mutual insurance; if the effect is wanted, name it as explicit
   post-gain deleveraging with Tese 7. Decide with the section-10
   package, Tese 7 and T22. Full analysis in
   `teses-radicais/T25_reserva-suavizacao.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 25).

39. T26 price-band comparison (tese radical T26, added 2026-12-11):
   not computed by `simulate.py` — cross-referenced from
   `sim_t26_banda.py` / `results_t26_banda.csv` and printed as
   Scenario 39. Questions the calendar clock of the section-10
   package: re-anchor when BTC moves +/-band from the anchor
   (checked at the daily close, 364 days). Narrow bands are a regime
   bet and lose badly — +/-7% daily oscillation makes BANDA-5 fire
   daily (US$ 15,996.94 vs package 73,799.63) and +/-12% does the
   same to BANDA-10 (US$ 745.64 vs 47,654.81). A wide band with the
   7-day age cap is a circuit breaker instead: BANDA-25 ties the
   package on 11 of 14 paths, loses only an extra settle on the +60%
   ambush, and saves the fast intraweek rally (+10%/day x7:
   US$ 37,745.54 vs 4,901.34). No age cap never re-anchors in
   oscillation (US$ 95,013.00, 1 epoch) — the T17 extreme with an
   unbounded mint/redeem queue. A +100% gap zeroes every variant.
   Verdict: archive narrow bands; wide band as a package circuit
   breaker, decided with the section-10 package and T23, after the
   M9 trigger-frequency measurement. Full analysis in
   `teses-radicais/T26_banda-de-preco.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 26).

40. T27 multi-venue split comparison (tese radical T27, added
   2026-12-11): not computed by `simulate.py` — cross-referenced
   from `sim_t27_multivenue.py` / `results_t27_multivenue.csv` and
   printed as Scenario 40. Questions the single-venue premise of
   the section-10 package: split the short 50/50 or 4x25% across
   independent venues with segregated margin (weekly, 52 weeks;
   _c variants add an illustrative US$ 5/venue/week fixed cost).
   Splitting buys severity, not mean — expected loss is p of NAV
   for any split (linearity), the mean is strictly worse with
   fixed cost (flat DIV-50-C US$ 93,178.54 vs UNICA 93,708.98),
   P(total loss) falls from p to p^2 while P(any loss) rises from
   p to ~2p. A one-venue failure zeroes UNICA and leaves DIV-50
   at US$ 46,854.49 (flat, week 1 or 27 — scale invariance) or
   US$ 161,548.81 after the crash; systemic failure zeroes every
   split; a 4-week halt in the +60%/+60% ambush kills only the
   frozen slice (DIV-50 US$ 7,520.94). Verdict: a scale decision —
   split when the fixed cost per venue is noise against NAV, if
   the criterion is surviving one counterparty event rather than
   expected loss. Decide with the section-10 package and Tese 4.
   Full analysis in `teses-radicais/T27_short-multivenue.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 27).


41. T28 lending-loop short comparison (tese radical T28, added
   2026-12-11): not computed by `simulate.py` — cross-referenced
   from `sim_t28_emprestimo.py` / `results_t28_emprestimo.csv` and
   printed as Scenario 41. Reopens Tese 6 under the section-10
   package: with USDC collateral the short is 1x NAV, so borrowing
   BTC, selling it and supplying the proceeds (the loop, cap
   E*LTV/(1-LTV) = 4x NAV at illustrative LTV 80%) reaches -1x —
   Tese 6 died of BTC collateral, not of borrowing (gross EMP-1.0:
   -50% => US$ 135,000, +50% => US$ 45,000). What bites is the
   liquidation boundary (+60%/epoch for EMP-1.0 at illustrative
   LT 80%, +80% EMP-0.8, +140% EMP-0.5, vs +100% package) and carry
   with the sign flipped (net 2*y_s - y_b = +1%/yr illustrative vs
   +5.6%/yr funding; flat EMP-1.0 US$ 89,497.38, EMP-1.0-S0
   US$ 84,281.99, package US$ 93,708.98; breakeven needs
   2*y_s - y_b = 5.6%). Liquidation leaves a floor (+70% ambush
   closes at US$ 28,800.00 vs package alive at US$ 28,183.28);
   +100% gap zeroes EMP-1.0 and package, EMP-0.8/0.5 survive as
   -0.8x/-0.5x. A 4-week 30%/yr borrow spike costs EMP-1.0
   US$ 1,708.91 flat. Verdict: not a package substitute at these
   grades; value is correcting the Tese 6 record and a candidate
   slice/contingency route. Decide with the section-10 package,
   Tese 4 and T27. Full analysis in
   `teses-radicais/T28_emprestimo-com-loop.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 28).

42. T29 funding-gated exposure comparison (tese radical T29, added
   2026-12-11): not computed by `simulate.py` — cross-referenced
   from `sim_t29_funding_gate.py` / `results_t29_funding_gate.csv`
   and printed as Scenario 42. Quantifies the Tese 5 monitor:
   GATE-0/GATE-10 switch exposure off and MEIA halves it when
   trailing 4-week funding is below the threshold (regime funding
   grades illustrative, not measurements; baseline +5.6%/yr is
   M2). Flat at -20%/yr funding the gate saves (GATE-0
   US$ 89,599.96 vs package US$ 72,512.68), but negative funding
   comes with the crash (M8), so the gate switches the hedge off:
   crash -10%/wk x13 at -20% funding GATE-0 US$ 101,280.89 vs
   package US$ 304,807.91, MEIA US$ 177,456.97; slow slide
   -2%/wk at -10% funding GATE-0 US$ 93,199.22 vs
   US$ 224,928.53. It only wins the perverse regime (rally
   +2%/wk with -10% funding: US$ 86,019.54 vs US$ 27,980.14),
   GATE-10 never fires at -5.6/-10%/yr, and whipsaw funding
   (-20/+20% in 4-week blocks) makes GATE-0 lose to the package
   (US$ 86,439.69 vs US$ 87,219.96, 13 toggles) through its own
   lag. Verdict: not a neutral carry filter — it trades the
   product's purpose for carry; venue/mechanism switching
   preserves -1x. Decide with the section-10 package, Tese 5
   and T27, after M9 measures funding regimes. Full analysis in
   `teses-radicais/T29_funding-gate.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 29).

43. T30 swing pricing / anti-dilution levy comparison (tese radical
   T30, added 2026-12-11): not computed by `simulate.py` —
   cross-referenced from `sim_t30_swing.py` /
   `results_t30_swing.csv` and printed as Scenario 43. Questions
   the flat 0.05%–0.1% mint/redeem fee: unwinding a fraction q of
   the vault costs claim·(s + k·q) with illustrative impact k
   (1% calm, 5% stress; BTC price flat to isolate flows), and under
   the flat fee the excess is socialised to whoever stays. Small
   flows barely dilute (10% stress redemption leaves stayers at
   US$ 99.94/token; 5%/week bleed for 52 weeks at US$ 99.32), but a
   90% stress redemption leaves stayers at US$ 59.50 under flat vs
   US$ 100.00 under swing (1% cap: US$ 67.60), a 9×10% sequential
   run leaves US$ 95.56 vs US$ 100.00, and a +200% NAV mint dilutes
   existing holders to US$ 97.78. Swing protects stayers but not
   the first-mover premium (99.40 vs 97.40/token across the run);
   netting offsetting 50% mint/redeem in the weekly batch saves
   the full US$ 1,965.00 gross cost. Verdict: netting now (no
   promise change), swing as a pre-committed scale trigger above a
   flow threshold, parameters only after M4 measures real impact.
   Decide with the section-10 package and Tese 4. Full analysis in
   `teses-radicais/T30_swing-pricing.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 30).

44. T31 front-running the rebalance comparison (tese radical T31,
   added 2026-12-11): not computed by `simulate.py` —
   cross-referenced from `sim_t31_frontrun.py` /
   `results_t31_frontrun.csv` and printed as Scenario 44. Questions
   the predictable weekly batch: the delta trade is deterministic
   (2·|r| of anchor NAV, NAV and price public), cost modelled as
   N·(s + (i+f)·q) with s = 0.015% maker and i = f = 1%
   illustrative (M4 decides; nothing bites at US$ 90k).
   Predictability costs where the delta is large (volatile fixo
   US$ 56,846.91 vs no-front-run ruler US$ 59,044.05, extraction
   US$ 1,301.53/yr, turnover 7.5× NAV0; +60% ambush single trade
   costs US$ 2,607.06), not where the clock is exact (flat: all
   variants within US$ 5). Delayed defences (aleat/twap7) beat even
   the ruler in volatile sideways (US$ 61,684.55/US$ 62,818.53) and
   lose to fixo in every trend — delay is a regime bet, not
   execution. Immediate defences buy what they promise: privado
   between fixo and ruler everywhere (volatile US$ 57,935.46),
   leilao/RFQ (0.10% illustrative spread) best at large q (ambush
   US$ 38,041.87) and worst at small q (small sideways
   US$ 93,075.26, below fixo). Verdict: no delay as defence;
   immediate defence above a size threshold if scale arrives,
   parameters only after M4/M9. Decide with the section-10 package
   and Tese 4. Full analysis in
   `teses-radicais/T31_frontrun-rebalanceamento.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 31).

45. T32 inverse contract / BTC margin comparison (tese radical T32,
   added 2026-12-11): not computed by `simulate.py` —
   cross-referenced from `sim_t32_inverso.py` /
   `results_t32_inverso.csv` and printed as Scenario 45. Questions
   whether the +50% liquidation frontier (C1) belongs to the design
   or to the margin currency: a coin-margined inverse perp (2x
   short, dollar contracts, BTC margin) has equity in BTC of
   2·P0/P − 1, worth exactly the model NAV 2·P0 − P in dollars, but
   zeroing only at +100% (+98% at 1% maintenance margin) instead of
   +50% — the frontier doubles while collateral and redemption stay
   in BTC. Without liquidation linear2 and inverso2 are identical
   to the cent (flat US$ 97,567.75 both) under the same illustrative
   grades — inverse-venue fees and funding are not quoted and
   inverse funding is a different market, so the carry gap vs the
   package (flat US$ 93,708.98; funding −20% US$ 58,370.57 vs
   US$ 72,512.68) is an assumption, not a finding. A +60% ambush or
   intra-week spike zeroes linear2 and leaves inverso2 at
   US$ 39,152.99 / US$ 97,567.75; the USDC depeg path hits only the
   package (US$ 81,526.81). Liquid inverse perps are mostly
   centralised (custodial BTC margin, ADL) and scarce on-chain;
   none is quoted. Verdict: the format is proven, the venue is not
   — quote a real inverse venue before any design, decide against
   the section-10 package and Tese 4. Full analysis in
   `teses-radicais/T32_contrato-inverso.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 32).

48. T35 keeper liveness comparison (tese radical T35, added
   2026-12-12): not computed by `simulate.py` — cross-referenced
   from `sim_t35_keeper.py` / `results_t35_keeper.csv` and printed
   as Scenario 48. Questions whether the weekly batch must happen
   on time: a missed batch freezes q and drifts leverage
   L = (1+r)/(1-r) from the anchor (+50% -> 3x; -50% -> 0.333x), so
   the +100% frontier is reached by compounding ordinary weeks.
   Variants semanal / miss1 / flat1 (dead-man close) / bounty
   (permissionless rescue, illustrative 0.1% of NAV) / atraso2 /
   atraso4 (chronic slip). One calm miss is cheap (flat miss1
   US$ 93,736.96 vs semanal US$ 93,708.98); continuation kills
   (+50%/+50% miss1 zero vs semanal US$ 23,477.69; +10% then ambush
   +90% miss1 zero), reversal rewards the miss (+50% then -33.3%:
   US$ 93,787.34 vs US$ 62,523.05), flat1 survives by being out of
   the market and loses in the crash (US$ 293,437.75 vs
   US$ 323,097.62), and chronic slip is a fortnightly/monthly
   product in disguise (volatile atraso2 US$ 94,703.54 vs
   US$ 58,200.46, dead in the ambush). Bounty is the only defence
   preserving -1x, if anyone shows up for 0.1% — assumed, not
   proven; failure probability is not estimated (conditional cost,
   not expected risk). Full analysis in
   `teses-radicais/T35_liveness-keeper.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 35).

49. T36 asymmetric re-anchor comparison (tese radical T36, added
   2026-12-12): not computed by `simulate.py` — cross-referenced
   from `sim_t36_assimetrica.py` / `results_t36_assimetrica.csv` and
   printed as Scenario 49. Questions whether the weekly batch must
   re-anchor both ways: after a loss re-anchoring keeps the +100%
   frontier, after a gain it compounds and exposes the whole NAV
   to the rebound (frozen q after -50% leaves L = 0.333x, frontier
   +300%). Variants simetrico / so_alta (re-anchor only after BTC
   up weeks) / so_queda (only after down weeks) / alta_ou_4sem
   (so_alta with a 4-week cap) / limiar (+5%/-8%, no time cap).
   So_alta erases most decay (volatile US$ 92,498.78 vs
   US$ 58,200.46) and halves the crash (US$ 158,806.90 vs
   US$ 323,097.62) — smaller exposure after gains, not efficiency —
   while keeping the upside defence (+50%/+50% US$ 23,799.54;
   rebound -50%/+90% US$ 99,711.77 vs US$ 14,187.39). So_queda
   wins the crash (US$ 326,623.53) and dies by compounding in
   +50%/+50%, the ambush and the slow +2%/wk rally; limiar dies
   in the slow rally too (no clock) and returns to full decay in
   volatile (US$ 58,200.46). Alta_ou_4sem buys back crash
   (US$ 251,768.07). Full analysis in
   `teses-radicais/T36_reancora-assimetrica.md`; decision summary
   in `DECISOES_TESES_1_4_7.md` (Tese 36).

50. T37 transient cohorts comparison (tese radical T37, added
   2026-12-12): not computed by `simulate.py` — cross-referenced
   from `sim_t37_coortes.py` / `results_t37_coortes.csv` and
   printed as Scenario 50. Questions whether a mid-epoch entrant
   buys -1x: in the single fungible token they buy the drifted
   leverage L_eff (entry after +50% -> 1.667x; after -50% -> 0.6x)
   and dilute the incumbent toward 1x unasked. Variants fungivel
   (continuous mint, pro-rata claim) / transitoria (own anchor,
   merges into the fungible token at the next re-anchor; extra
   settle 0.03% + illustrative US$ 5 fixed per cohort) / lote
   (wait for the batch, section-10 package; US$ 93,563.54 on every
   path) / vintage (permanent cohort, costless ceiling).
   Continuation after +50%: fungivel US$ 15,757.18 vs transitoria
   US$ 46,851.83; rebound after -50%: fungivel US$ 43,086.77 vs
   transitoria US$ 9,450.95 — dilution transfers both ways, and
   rescues the incumbent in the +50%/+50% (US$ 7,878.59 vs zero
   untouched) while charging them in the rebound (US$ 64,630.16
   vs US$ 98,262.62). Verdict: batch untouched; if continuous
   mint becomes a requirement, transient cohort merging at the
   re-anchor, never silent fungible mint at drifted L_eff.
   Decide with the section-10 package, T23 and Tese 4. Full
   analysis in `teses-radicais/T37_coortes-transitorias.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 37).

51. T38 composability-loop comparison (tese radical T38, added
   2026-12-12): not computed by `simulate.py` — cross-referenced
   from `sim_t38_loop.py` / `results_t38_loop.csv` and printed as
   Scenario 51. Questions whether DOWN is a terminal holding: a
   transferable ERC-20 can be looped as lending collateral
   (borrow USDC, buy more DOWN), giving holder exposure
   -1/(1-LTV) and a liquidation trigger at +41.18% / +21.57% /
   +11.76% BTC weeks for LTV 50% / 67% / 75% (illustrative 85%
   liquidation LTV, 8%/yr debt, 2% liquidation discount), even
   though the vault frontier stays +100%/week. The volatile year
   liquidates nobody yet loop75 decays to US$ 445.45 (sem_loop
   US$ 58,200.46); a +15% week liquidates loop75 (US$ 41,294.12
   preserved vs sem_loop US$ 79,667.76); crash amplification
   (loop75 US$ 6,634,119.93) is an arithmetic ceiling needing
   borrowing/mint capacity. Verdict: do not restrict transfers;
   document LTV/exposure/trigger table, negotiated listing only
   at conservative LTV with a discount-aware oracle. Decide with
   the section-10 package and Tese 4. Full analysis in
   `teses-radicais/T38_loop-composabilidade.md`; decision summary
   in `DECISOES_TESES_1_4_7.md` (Tese 38).

52. T39 portfolio-hedge comparison (tese radical T39, added
   2026-12-12): not computed by `simulate.py` — cross-referenced
   from `sim_t39_hedge.py` / `results_t39_hedge.csv` and printed as
   Scenario 52. Questions evaluating DOWN alone: for a BTC holder
   who will not sell (portfolio US$ 180,000 = 1 BTC + US$ 90,000
   cash), the static h100 hedge is a convex bet (crash
   US$ 345,974.42, rebound US$ 99,687.39, volatile year
   US$ 148,200.46), while the weekly-rebalanced h100 reproduces
   selling (crash US$ 181,059.08 vs vender US$ 180,000.00) and
   h50_rebal harvests volatility (US$ 181,440.88) — but h100
   starts with no cash and cannot buy back after rallies, so it
   equals the static hedge on every path that starts up. Verdict:
   do not sell static DOWN as protection; if the target buyer is
   the BTC holder, rebalanced hedge with cash buffer, h=50% as
   starting point. Decide with the section-10 package and T23.
   Full analysis in `teses-radicais/T39_hedge-carteira.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 39).

53. T40 secondary-discount / arbitrage-band comparison (tese
   radical T40, added 2026-12-12): not computed by `simulate.py`
   — cross-referenced from `sim_t40_desconto.py` /
   `results_t40_desconto.csv` and printed as Scenario 53.
   Questions exiting at NAV: with mint/redeem only at the weekly
   batch, the secondary price between batches has no mechanical
   anchor; an unhedged arbitrageur carries drifted leverage
   L=(1+r1)/(1-r1), so breakeven r2* ~= d/L is +1.63% after +50%
   (L=3x) but +14.71% after -50% (L=0.333x) at d=5% — the
   discount is cheap insurance when DOWN is losing and dear when
   it is winning. After -50% flat, esperar_lote US$ 134,865.00 vs
   vender_5 US$ 128,250.00; after +10% ambush esperar is zero vs
   vender_5 US$ 76,950.00; vender_mm (illustrative 0.35%) sits
   US$ 337.50 from continuous redemption. Discounts are
   unsourced stress grades (no DOWN secondary market, M4).
   Verdict: do not promise intra-epoch liquidity without a
   mechanism — declare batch-only exit with the r2* table, or
   design the band (committed MM / continuous redemption with
   cohorts, T37) priced in M4. Decide with the section-10
   package, T23 and T37. Full analysis in
   `teses-radicais/T40_desconto-secundario.md`; decision summary
   in `DECISOES_TESES_1_4_7.md` (Tese 40).

54. T41 multi-asset basket comparison (tese radical T41, added
   2026-12-12): not computed by `simulate.py` — cross-referenced
   from `sim_t41_cesta.py` / `results_t41_cesta.csv` and printed
   as Scenario 54. Questions the single underlying: a 50/50
   BTC/ETH basket of section-10 sleeves diversifies the +100%
   terminal frontier only idiosyncratically — synchronized, it
   equals pure BTC to the cent (volatile US$ 58,200.46 in every
   variant); BTC +100% / ETH +20% zeroes btc100 while the
   static basket keeps US$ 37,493.67, at half the BTC-only
   crash payoff (US$ 208,403.30 vs US$ 323,097.62) and paying
   the same US$ 208,403.30 in an ETH-only crash with BTC flat
   — a crypto hedge, not -1x BTC. Rebalancing is a regime bet
   (desynchronized volatile US$ 73,777.70 vs US$ 58,200.46;
   loses to static in every trend). Funding equal on both
   assets is a grade (M8); stress correlation unmeasured (M9).
   Verdict: never replace DOWN with a basket; separate
   DOWN-CRYPTO series at most, compared with the T26 band.
   Decide with the section-10 package and T26. Full analysis
   in `teses-radicais/T41_cesta-multiativo.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 41).

55. T42 run-under-impairment comparison (tese radical T42, added
   2026-12-12): not computed by `simulate.py` — cross-referenced
   from `sim_t42_corrida.py` / `results_t42_corrida.csv` and
   printed as Scenario 55. Questions redemption at the published
   NAV when real assets carry an unrecognized haircut h (venue
   insolvency/pause, trapped margin): FIFO runners exit at 100
   and stayers keep 100*(1-h-q)/(1-q) — h=20%, q=50% leaves
   stayers 60 against pro-rata 80 for everyone, and q = 1-h
   (80%) zeroes stayers on assets worth 80/token. A 25% gate
   caps stayers at 73.33 but without recognition only schedules
   the same run; a 1-week pause equalizes at 72 (BTC +10%) or
   88 (BTC -10%); minting 50% of NAV at h=20% makes the entrant
   pay 100 for an 86.67 token. Verdict: write the impairment
   rule into the section-10 package (symmetric mint/redeem
   pause, mark the haircut, reopen only via pro-rata batch).
   Decide with the section-10 package, Tese 4 and T30/T40. Full
   analysis in `teses-radicais/T42_corrida-impairment.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 42).

56. T43 capacity / mint-cap comparison (tese radical T43, added
   2026-12-12): not computed by `simulate.py` — cross-referenced
   from `sim_t43_capacidade.py` / `results_t43_capacidade.csv` and
   printed as Scenario 56. Questions constant execution cost at
   any vault size: full weekly settlement trades the whole 1x
   notional twice (104 full trades/yr) and impact grows as
   A*sqrt(trade/ADV) (grades A=50 bps, ADV=US$ 2bn/day, M4), so
   impact drag equals the +5.6%/yr funding at NAV ~US$ 24.5m and
   a US$ 90,000 holder's flat year falls from 93,381.09 (NAV
   US$ 90k) to 83,910.55 (NAV US$ 90m) and 66,034.37 (US$ 900m).
   A mint cap protects incumbents and excludes demand (cap 25m
   against 90m demand: holder 88,411.93, US$ 65m outside);
   delta-only adjustment cuts the drag ~31.6x (US$ 90m vault
   with delta = US$ 90k vault with full settlement). Verdict:
   mint cap as a design parameter or delta-only before scaling;
   measure A/ADV first. Decide with the section-10 package, T20
   and T30. Full analysis in
   `teses-radicais/T43_capacidade-teto-mint.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 43).

57. T44 ADL forced-close comparison (tese radical T44, added
   2026-12-12): not computed by `simulate.py` — cross-referenced
   from `sim_t44_adl.py` / `results_t44_adl.csv` and printed as
   Scenario 57. Questions whether the section-10 short survives
   the week: in a long-liquidation cascade the venue can
   force-close profitable positions (ADL), truncating the payoff
   in exactly the crash DOWN promises to pay. Loss = f*(Pa-Pf)
   (grades f/Pa/haircut without source, M4): crash -50% with ADL
   50% at -30% cuts 135,000.00 to 126,000.00, ADL 100% early at
   -10% leaves 99,000.00 (+10%, not +50%); immediate rehedge
   restores 134,995.27 for US$ 4.73 of fees if it executes
   mid-cascade; two venues halve the loss (130,500.00); without
   rehedge a rebound ends at 103,500.00 vs the 90,000.00 ruler —
   a different, undeclared product. Verdict: notional watching
   with an out-of-batch rehedge trigger, ADL/insurance-fund as a
   venue criterion (M4), truncation declared if rehedge fails.
   Decide with the section-10 package, Tese 4, T27 and T35. Full
   analysis in `teses-radicais/T44_adl-fechamento-forcado.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 44).

58. T45 mixed-collateral comparison (tese radical T45, added
   2026-12-12): not computed by `simulate.py` — cross-referenced
   from `sim_t45_colateral_misto.py` /
   `results_t45_colateral_misto.csv` and printed as Scenario 58.
   Questions whether collateral must be a single asset: alpha in
   wBTC, (1-alpha) in USDC, short L=1+alpha (alpha=1 current
   design, alpha=0 section-10 package). Gross payoff is
   identical for every alpha (180,000-P; crash -50% pays
   135,000.00 at every alpha) — alpha only moves the liquidation
   frontier 1/L, which depeg bites, carry on L, and redemption
   swap/re-anchor turnover. Alpha=0.5 (frontier +66.67%)
   survives the +60% rally with 36,000.00 where alpha=1 dies;
   alpha=0.25 survives +70% with 27,000.00; minimax
   alpha=13/23=0.5652 caps the worst single depeg (USDC -13%
   scenario 25 vs wBTC discount -10% grade, M4) at 84,913.04
   (-5.65% of NAV) but its frontier is only +63.89%; if both
   depegs hit together diversification does not help (best is
   alpha=1, 81,000.00). Funding grade -10 bps/day scales with L
   (630.00/945.00/1,260.00 per week at alpha=0/0.5/1). Verdict:
   decide the section-10 package as a choice of alpha, not
   yes/no; measure wBTC stress discount and cross-margin (M4)
   before fixing alpha. Decide with the section-10 package and
   Tese 7. Full analysis in `teses-radicais/T45_colateral-misto.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 45).

59. T46 junior first-loss tranche comparison (tese radical T46,
   added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t46_tranche_junior.py` /
   `results_t46_tranche_junior.csv` and printed as Scenario 59.
   Questions whether the holder NAV must be the only margin:
   external junior capital J=b*S inside the margin absorbs the
   first weekly loss, gains go entirely to the senior, short
   notional stays S, senior pays a premium grade on J (10%/50%
   per year, no source, M4); senior frontier 1+b. Without
   top-up (b=0.25) the +100% jump leaves 23,453.32 instead of
   zero (frontier +125%), ambush 23,502.64 vs 8,516.51,
   volatile 74,561.27 vs 58,200.46, for a flat-year premium of
   2,363.96 (senior 91,298.38 vs 93,708.98); the junior loses
   its full 22,500.00 on almost every adverse path — a binary
   option payoff. With weekly top-up at a fixed premium the
   junior absorbs 859,815.87 in the volatile year (net
   -851,547.18, senior 876,741.22): a weekly put spread sold
   far too cheap, i.e. T15 repriced weekly or nothing; even a
   50%/yr premium does not close it. Verdict: archive
   fixed-premium top-up; no-top-up only with a real quote
   alongside T15. Decide with the section-10 package, T15, T25
   and T33. Full analysis in
   `teses-radicais/T46_tranche-junior.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 46).

60. T47 mark/index basis comparison (tese radical T47,
   added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t47_basis_mark.py` /
   `results_t47_basis_mark.csv` and printed as Scenario 60.
   Quantifies the M5 gap (mark-vs-oracle reconciliation had no
   number): PnL/liquidation are marked at the venue mark
   price, mint/redeem NAV at the oracle index, basis
   b = mark/index - 1, weekly mark return
   (1+r)*(1+b1)/(1+b0) - 1. The basis level does not matter
   (fixed +2% basis reproduces the package to the cent on
   every path); its weekly change does — a one-time 2pp
   widening costs 1,872.17 on the flat year, once. With
   beta+10 (mark overshoots the index, grade, no source,
   M4/M9) the liquidation frontier in index terms falls from
   +100% to +84.43%: the +85% jump leaves 14,142.06 in the
   package and zero under beta+10, and the ambush
   (+10%/+90%) and rebound (-50%/+90%) paths die too; with
   beta-10 the frontier rises to +129.84% and even the +100%
   jump survives with 16,733.33. The week-1 oracle-vs-venue
   NAV gap on a +50% week is 6,750.00 (7.5% of NAV) — the
   free mint/redeem option of M5. Basis gains in a crash are
   borrowed: beta+10 ends the crash at 322,451.82, below the
   package's 323,097.62, after normalization. Verdict: do not
   publish a "+100%" frontier or a mint/redeem NAV without
   the mark qualifier and a reconciliation rule; measure
   weekly delta-b and the mark/index beta in M4/M9 first.
   Decide with the section-10 package, Tese 1, T34 and T42.
   Full analysis in `teses-radicais/T47_basis-mark-index.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 47).

61. T48 proof-of-hedge comparison (tese radical T48,
   added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t48_prova_hedge.py` /
   `results_t48_prova_hedge.csv` and printed as Scenario 61.
   Prices the short simply not being there (never placed,
   half placed, closed and not reopened) and nobody noticing
   for L weeks: published NAV runs as the full package, real
   equity with fraction h of the target short; proof after L
   weeks re-anchors published to real. Even flat BTC grows a
   phantom gap (funding credited, never received): 3,708.98
   in 52 weeks with no hedge; weekly proof caps it at 69.92
   per window, monthly at 280.02. In the crash the real
   backing is 27.86 cents per published dollar (published
   323,097.62 over 90,000.00 real, gap 233,097.62) — the
   first 27.86% of supply redeeming at published NAV drains
   everything; half a hedge still gaps 115,788.79 (35.8% of
   published). Detection lag is a risk parameter: crash
   detection in 1 week ends at 293,525.80, in 4 weeks at
   220,081.66. Skipping the hedge beats the package sideways
   (90,000.00 idle cash vs 58,200.46 published) — asymmetric
   incentive, the holder pays the crash tail; and the +100%
   jump is a published death (0) with 90,000.00 real cash
   whose owner the design does not define. Verdict: declare a
   maximum detection lag L and a residual rule in the
   section-10 package; measure position readability in M4.
   Decide with the section-10 package, Tese 4, T42 and T43.
   Full analysis in `teses-radicais/T48_prova-do-hedge.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 48).

62. T49 stale-oracle comparison (tese radical T49,
   added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t49_oraculo_parado.py` /
   `results_t49_oraculo_parado.csv` and printed as Scenario 62.
   Prices mint/redeem at a stale print when both feeds freeze
   together: divergence is zero, the 1% pause never fires, and
   flow at the stale price is a free option against whoever
   stays (published 90,000.00 at 100.00 stale, true equity
   90,000*(1-r), flow f=10%). With one feed alive the 1%
   trigger caps extraction at 90.00/81.82 per episode; both
   frozen equals no pause — 1,800.00 at +20% real, 4,500.00 at
   +50%. Pausing only mint leaves the bigger leak open: stale
   redeem has no denominator and drains (at +90% real,
   redeeming 10% of supply takes the whole 9,000.00 true
   equity, stayers at 0.00; at +50% with f=50%, extraction
   22,500.00). Symmetric +/-5% episodes still average 429.55
   extracted per episode; the 0.1% flow fee covers 9.00 of it.
   Verdict: declare print freshness (maximum age) next to the
   divergence pause; measure heartbeat/common source in M4.
   Decide with the section-10 package, Tese 4, T34, T40, T42.
   Full analysis in `teses-radicais/T49_oraculo-parado.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 49).

63. T50 bridge / trapped-margin comparison (tese radical T50,
   added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t50_ponte_margem.py` /
   `results_t50_ponte_margem.csv` and printed as Scenario 63.
   Prices the M7 bridge: margin on another chain can be in
   transit (mint deposited, not yet margin — unhedged),
   trapped (bridge halted, redemption queued) or lost, none
   of it in the package numbers. A local buffer b that never
   crosses costs no drag on normal paths (flat 93,708.98,
   volatile 58,200.46, crash 323,097.62 for every b) — it
   costs frontier: margin zeroes at +100%*(1-b). The floor
   b*NAV exists only if margin is non-recourse: at +100%
   buffer20 keeps 18,727.25 and buffer50 46,818.11 where the
   package zeroes, and the ambush ends at 16,856.54 vs the
   package's 8,516.51; with recourse every buffer column
   collapses to the package, and someone (venue insurance,
   ADL) pays the truncation. Small buffer can be worst of
   both: buffer10 ends the ambush below the package
   (8,428.27 vs 8,516.51). Bridge halted with 50% redeeming:
   buffer20 pays 18,000.00 now and queues 27,000.00; b=0 pays
   nothing now. Mint in transit (10% of NAV, BTC -20% while
   crossing) gaps -1,800.00 against the promise. Verdict: do
   not fix b before measuring recourse/maintenance/bridge
   latency in M4/M7. Decide with the section-10 package,
   Tese 4, T27, T40, T42. Full analysis in
   `teses-radicais/T50_ponte-margem-presa.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 50).

64. T51 maintenance-margin comparison (tese radical T51,
   added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t51_margem_manutencao.py` /
   `results_t51_margem_manutencao.csv` and printed as Scenario 64.
   The package frontier +100% assumes maintenance margin
   mm=0; a real venue liquidates at r*=(1-mm)/(1+mm)
   (mm=1% +98.02%, mm=5% +90.48%, mm=10% +81.82%, mm=25%
   +60.00%). mm costs no drag (flat 93,708.98, volatile
   58,200.46, crash 323,097.62 for every mm) — it costs
   frontier and truncates: at +100% mm10 keeps 17,024.77
   and mm25 37,454.49 where the package zeroes, but mm10
   executed in a gap zeroes too, so the floor is
   execution, not a rule. Liquidation looks at the
   intraweek peak, not the weekly close: +60%/-50% inside
   one week closes -20% (package 112,430.60) yet mm25
   liquidates at the peak and ends at 37,454.49; +90%/-50%
   closes -5% (package 98,389.38), mm5 survives by 0.48
   points, mm10 ends at 17,024.77. The frontier also moves
   without the price: at +60% the equity/notional ratio is
   25.00%, so an mm hike to 30% liquidates on the spot
   (liquidation fee grade 1% of notional = 1,440.00), and
   a size tier after the crash can cut next week's
   frontier from +98.02% to +81.82%. Verdict: publish the
   frontier as a function of venue mm; measure the mm
   table, tiers and hike policy in M4. Decide with the
   section-10 package, Tese 7, T32, T43, T44, T50. Full
   analysis in `teses-radicais/T51_margem-de-manutencao.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 51).

65. T52 direct-transfer / donation comparison (tese radical T52,
   added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t52_doacao_direta.py` /
   `results_t52_doacao_direta.csv` and printed as Scenario 65.
   With the short open the vault NAV is stored-NAV accounting,
   not balance-based, so a direct wBTC transfer does not move
   the DOWN price at any size (donating 0.1–100 BTC after a
   0.001 BTC deposit: price stays 100.10, the next 1 BTC
   deposit mints a normal 898.2009 DOWN, and the inflation
   attack loses the full 10 BTC to the insurance sweep). Even
   in the balance-based ERC-4626 counterfactual (price
   1,001,101.10) 18-decimal DOWN kills the rounding leg —
   attacker net −0.0091 BTC, victim captures 1.0081 BTC
   pro-rata. The real risk is the fat-finger: a direct 1 BTC
   transfer mints 0 and only surfaces as 1.0010 BTC of
   insurance at full redemption, with no automatic way back
   (owner discretion via `withdrawInsurance` after the
   sweep). State decides the destination: after
   `emergencyCloseAndPause` the NAV turns balance-based and
   the same 1 BTC doubles the price to 200.20 for incumbent
   holders (next deposit mints 449.1005 instead of 899.1000
   DOWN); in a terminal vault it cannot revive the NAV; in a
   +150% jump it covers the 0.2 BTC shortfall for
   venue/insurance, never holders (0.8000 BTC remains).
   Verdict: document direct transfer = donation to insurance
   and sweep the excess visibly; no new arbitrary-withdrawal
   power without demand. Decide with the section-10 package
   and T42. Full analysis in
   `teses-radicais/T52_doacao-direta.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 52).

66. T53 fixed-cost-per-lot / minimum-NAV comparison (tese radical
   T53, added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t53_custo_fixo_keeper.py` /
   `results_t53_custo_fixo_keeper.csv` and printed as Scenario 66.
   Every cost priced so far is proportional to NAV/notional; the
   fixed gas+keeper cost of one settlement lot was unmodeled
   (drag = lots/year · F / NAV, F grades US$ 0.50/5/50/500 per lot,
   no source in repo — M4 must measure). At the model NAV
   (US$ 90k) the weekly section-10 package at F=50 adds
   2.8889%/year of fixed drag (US$ 2,600/year), almost triple its
   proportional cost (−1.55%/year); at F=5 it adds 0.2889%/year.
   Daily settlement at F=5 costs 2.0278%/year fixed on top of the
   proportional stack, and the T23 staggered tranches (364
   lots/year) pay 1.73pp/year more than the single weekly lot at
   F=5 — a price T23 could not show. Keeper reward of 0.1% of
   NAV/lot (T35 grade) is US$ 90 at US$ 90k NAV: covers F=50, not
   F=500 (minimum NAV for the reward to cover F is 1000·F). Flat
   BTC at F=500 weekly zeroes the US$ 90k vault in 3.46 years on
   fixed cost alone. Minimum NAV for drag ≤ 0.10%/year: US$ 260k
   at weekly F=5, US$ 2.6M at F=50. User side: round-trip gas
   equals the mint/redeem fees at a ticket of 1000·F (US$ 5,000 at
   F=5); a US$ 100 ticket at F=5 pays 10% in gas. Verdict: measure
   F in M4, declare minimum NAV as a function of F, decide keeper
   reward shape with T35 and mint/redeem batching with T23/T30.
   Decide with the section-10 package, T17, T23, T35, T43. Full
   analysis in `teses-radicais/T53_custo-fixo-keeper.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 53).

67. T54 collateral-depeg x BTC-move comparison (tese radical
   T54, added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t54_depeg_colateral.py` /
   `results_t54_depeg_colateral.csv` and printed as Scenario 67.
   RISKS section 6 says wBTC can depeg and T45 priced a 10%
   discount with BTC flat (90,000 -> 81,000); the interaction was
   unpriced. Shortfall = d·P (short on real BTC, collateral
   wrapped, published NAV from the BTC/USD oracle, which cannot
   see the wBTC/BTC basis — divergence zero, the >1% pause never
   trips). The same 10% discount is 3.33% of published NAV after
   a −50% crash (real 130,500) and 30.00% after a +50% rally
   (real 31,500); at +90% published NAV is 9,000 over real equity
   of −8,100. Death boundary 2/(1+d)−1: +81.82% at d=10%,
   +90.48% at d=5%, +60.00% at d=25%, not +100%. Redemption paid
   in wBTC units extracts f·d·(P−NAV_pub): +US$ 900 for a 10%
   flow in the rally, 0 flat, −US$ 900 in the crash — the run
   incentive flips sign with the BTC direction, unlike T42/T49.
   Mint with cheap wBTC and sell DOWN at the published price
   extracts US$ 891 net on a 10%-of-NAV flow (US$ 81 at a 1%
   mint-pause threshold). The section-10 USDC package loses a
   fixed d·90,000 in dollars: worse than wBTC in a crash
   (9,000 vs 4,500), better in a rally (9,000 vs 13,500),
   boundary +90.00% — T45's alpha is a choice of which state the
   depeg impairment bites in. d grades illustrative, no source
   in repo. Verdict: measure the wBTC/BTC basis in M4/M9; if a
   pause, mint-only on the basis. Decide with the section-10
   package, T40, T42, T45, T51. Full analysis in
   `teses-radicais/T54_depeg-colateral.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 54).

68. T55 issuer-freeze-of-collateral comparison (tese radical
   T55, added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t55_congelamento_emissor.py` /
   `results_t55_congelamento_emissor.csv` and printed as
   Scenario 68. README says nobody can freeze DOWN; true of the
   token, but the backing is an issued asset (wBTC now, USDC in
   the section-10 package) — if its issuer freezes the vault
   address, DOWN stays transferable and redemption pays zero:
   phi=100% (single address) is published 90,000 over liquid 0,
   and a −50% crash only raises the trapped published NAV to
   135,000. Splitting the balance caps phi (50/25/10% for
   2/4/10 addresses) only if the freeze is uncorrelated, and
   the redemption race at published price still extracts
   (1−phi)·phi·(1−rho)·NAV (US$ 22,500 at phi=50%, 16,875 at
   25%, 8,100 at 10%, rho=0) and leaves stayers at US$ 0 for
   any phi. Full recovery (rho=100%) makes it a pure liquidity
   race; rho=50% at phi=50% extracts 11,250, stayers at 50.
   Mint open during the freeze subsidises incumbents by
   US$ 4,090.91 on a 10% flow (phi=50%, rho=0) and funds the
   exit; full pause and pro-rata in-kind redemption both zero
   the extraction. Phi/rho grades illustrative, no source;
   which collateral assets expose an issuer freeze is M4
   verification. Verdict: verify per asset in M4, declare the
   redemption rule under freeze with T42's impairment rule.
   Decide with the section-10 package, T27, T42, T45, T54.
   Full analysis in `teses-radicais/T55_congelamento-emissor.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 55).

69. T56 ancillary-rights-on-the-backing comparison (tese radical
   T56, added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t56_direitos_acessorios.py` /
   `results_t56_direitos_acessorios.csv` and printed as
   Scenario 69. Losses on the backing are priced (T42/T54/T55)
   and deliberate yield too (T22); an accidental gain — fork of
   the underlying BTC, airdrop/points to the vault address,
   distribution on the venue margin — has no ownership rule.
   W=10% of NAV uncounted: redeeming at published 100 (fair 110)
   donates to stayers (10% of supply transfers 900, stayers at
   111.11; 50% transfers 4,500, stayers at 120; 90% leaves the
   last at 200). Minting before a FIXED W is counted dilutes
   incumbents (mint 10% extracts 818.18, price 109.09; mint 50%
   extracts 3,000), while minting before the snapshot with W
   proportional to the balance dilutes nobody (W 9,900, price
   110) — fixed vs proportional decides whether timing games
   exist. Counted at face with a 50% illiquidity haircut
   (published 110, true 105), redeem 10% extracts 450 and
   leaves stayers at 104.44 — T42's run in reverse. Venue or
   custodian keeping W costs holders the full 9,000; W to
   insurance keeps price at 100 and extends the frontier from
   +100% to +110%; pro-rata in-kind claim (100 + 10 claim)
   zeroes both errors but needs a detachable IOU. W arriving
   after NAV zero revives DOWN to 10 if holders own it. W
   grades illustrative, no source; fork/airdrop pass-through
   per collateral/venue is M4 verification. Verdict: verify
   pass-through in M4, declare the ownership/counting rule
   with T42/T55. Decide with the section-10 package, T22, T40,
   T42, T55. Full analysis in
   `teses-radicais/T56_direitos-acessorios.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 56).

70. T57 venue-migration-window comparison (tese radical
   T57, added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t57_migracao_venue.py` /
   `results_t57_migracao_venue.csv` and printed as
   Scenario 70. T27 splits the short across venues and T50
   prices trapped margin, but moving the short between
   venues/adapters while the vault is live was never priced:
   close-first leaves delta 0 during the gap, open-first
   delta -2 during the overlap. BTC +10% in the window errs
   9,000 vs target either way (gap NAV 90,000, overlap
   72,000, target 81,000), but only overlap kills: the
   frontier halves to +50% (NAV 0 vs target 45,000; +60%
   raw shortfall 18,000) and it needs a second margin
   (pre-positioned capital or 45/45 split with each leg
   2x, leg equity zero at +50%). Tranches divide the error
   by k (k=4: 2,250; k=10: 900 at +10%) at fixed cost
   (k-1)*F and a longer window; migrating at the weekly
   settlement makes the proportional fee incremental-zero
   vs 54 mid-epoch (2 x 0.03% x 90,000). Funding in the
   window is 13.81/day at baseline. Stuck window dominates:
   7d gap at -10%/day delivers 90,000 vs 136,953.28 target,
   4d overlap at +10%/day leaves 6,462 vs 48,231. Atomic
   close+open would zero the error if a venue pair allows
   it — unverified, M4. Move grades illustrative, no
   source. Verdict: declare default sequence and max
   window in the section-10 package; measure atomicity,
   overlap margin and per-leg wall time in M4. Decide with
   the section-10 package, Tese 4, T23, T27, T35, T50.
   Full analysis in `teses-radicais/T57_migracao-venue.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 57).

71. T58 compromised-owner-key comparison (tese radical
   T58, added 2026-12-12): not computed by `simulate.py` —
   cross-referenced from `sim_t58_chave_owner.py` /
   `results_t58_chave_owner.csv` and printed as
   Scenario 71. WHITEPAPER section 11 lists the single-key
   owner's powers but never prices a compromised key.
   Extraction is capped low: setVault is locked after the
   first set (unbacked mint 0), the 10 bps fee cap makes
   the fee endgame worth 81, and the only direct drain is
   withdrawInsurance (900/4,500/9,000 at insurance grades
   of 1/5/10% of NAV, published NAV unmoved); pause plus
   buying 10% of supply at a -25% secondary discount nets
   2,241. Destruction is uncapped: pause +
   renounceOwnership locks the 90,000 NAV forever (loss
   81,000 at a 10% secondary-recovery grade),
   emergencyClose at BTC -50% delivers 90,000 vs the
   135,000 target, and unguarded owner rebalance at
   10/day for 7 days burns 13,933.52 if each call
   re-settles the full notional at 0.24% of NAV
   (M4-conditional; zero on the mock). A 7-day timelock
   on the insurance withdrawal protects holders (exit
   fee 90), not the fund; multisig 2-of-3 zeroes a single
   key on value powers; against the lock, auto-expiring
   pause is the limiter. Grades illustrative, no source.
   Verdict: declare the power-by-layer matrix in the
   section-10 package; verify repeat-rebalance settlement
   in M4. Decide with the section-10 package, T35, T40,
   T57. Full analysis in
   `teses-radicais/T58_chave-owner-comprometida.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 58).

72. T59 lost-DOWN / ghost-supply comparison (tese radical
   T59, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t59_down_perdido.py` /
   `results_t59_down_perdido.csv` and printed as
   Scenario 72. No thesis priced the holder losing the DOWN
   itself. Unlike lost BTC, lost DOWN benefits nobody: the
   ghost stays in totalSupply so the price does not move
   (10% lost traps 9,000 of the 90,000 NAV at price 100.00;
   25% traps 22,500 and published NAV overstates float by
   1.3333x), and mint-at-NAV caps any scarcity premium at
   100.10. Trapped value follows the NAV (13,500 at BTC
   -50%, 4,500 at +50%) and blocks the full-redemption
   orphan sweep forever (it needs totalSupply == 0): active
   holders all redeeming leaves a ghost vault with a 2x
   short on the trapped 9,000 and keeper fixed cost of
   260/yr at F=5/week or 2,600/yr at F=50/week. Loss of
   1.0%/yr for 10 years accumulates 9.5618% ghost
   (8,605.61 at flat NAV). An inactivity sweep to remaining
   holders jumps the price to 111.1111 and hands them the
   9,000 — or confiscates the dormant cold wallet; to
   insurance it keeps 100.00. Liveness-proof gas of 5 costs
   5% of a 100 balance, 0.05% of 10,000. Grades
   illustrative, no source; the true lost share is
   unobservable on-chain. Verdict: declare the fate of lost
   DOWN in the section-10 package. Decide with the
   section-10 package, T38, T40, T43, T53. Full analysis in
   `teses-radicais/T59_down-perdido.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 59).

73. T60 denomination-drift comparison (tese radical T60, added
   2026-12-13): not computed by `simulate.py` — cross-referenced
   from `sim_t60_denominacao.py` / `results_t60_denominacao.csv`
   and printed as Scenario 73. The US$ 100 unit is arbitrary and
   drifts: BTC +0.5%/day for a year (BTC 6.17x) takes DOWN to
   16.05; +1%/day to 2.55 in a year, US$ 1 in 458 days, US$ 0.10
   in 687 days; BTC -1%/day inflates the unit to 3,778.34 in a
   year and 10,000 in 463 days. Drag alone with BTC flat:
   0.18%/day leaves 51.81 after a year, 0.30%/day reaches US$ 1
   in 1,533 days, while the section-10 package (-1.55%/yr)
   leaves 98.45. An illustrative US$ 0.01 tick is 0.01% of price
   at 100, 1% at US$ 1 and 10% at US$ 0.10. Each 10x of initial
   price buys 229 days of drift at +1%/day. Reverse split/split
   100:1 restores 100 arithmetically but needs a token
   migration (the T59 ghost, made on purpose). Constant-return
   hand paths, no real history (M9); tick illustrative, no venue
   tick quoted in the repo. Verdict: declare the denomination
   policy in the section-10 package, with T59. Decide with the
   section-10 package, T38, T40, T59. Full analysis in
   `teses-radicais/T60_denominacao.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 60).

74. T61 anchor-phase comparison (tese radical T61, added
   2026-12-13): not computed by `simulate.py` — cross-referenced
   from `sim_t61_fase_ancora.py` / `results_t61_fase_ancora.csv`
   and printed as Scenario 74. BTC trades 24/7, so the daily
   boundary is a clock choice and its phase decides: a round
   trip inside one anchor day leaves DOWN at 100; a +50% spike
   split at the peak leaves 66.67 (ten in a row, 1.73); a -50%
   crash split at the trough leaves 0 — wiped out with BTC back
   where it started. Uniform phase: a 2h excursion has an 8.33%
   chance of containing the boundary (crash expectation 91.67),
   a 12h excursion 50.00. Staggered cohorts 2/4/24 dilute the
   crash to 50.00/75.00/95.83 (stylised: one cohort straddles),
   at N keeper lots (T53) and fragmented liquidity (T40). Hand
   paths, no real history (M9). Verdict: declare the anchor-phase
   policy in the section-10 package, measured per phase in M9.
   Decide with the section-10 package, T31, T34, T35, T37. Full
   analysis in `teses-radicais/T61_fase-ancora.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 61).

75. T62 secondary-liquidity (AMM LP) comparison (tese radical T62,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t62_liquidez_amm.py` /
   `results_t62_liquidez_amm.csv` and printed as Scenario 75. A
   constant-product DOWN/USDC pool of US$ 90,000 (450 DOWN at 100 +
   45,000 USDC) makes the LP short the inverse move: impermanent
   loss vs holding is -2.02% (US$ -2,272.96) at DOWN 150 (BTC -50%)
   and -5.72% (US$ -3,860.39) at DOWN 50 (BTC +50%), -0.11% at the
   decayed 91.23 of scenario 3 and -42.50% at DOWN 10 (decay means
   the IL does not unwind). Only sells up to ~US$ 45 beat the 0.10%
   redemption fee; a US$ 9,000 exit discounts 16.67% (US$ 1,500)
   and would need a US$ 8,991,000 DOWN side (99.9x the NAV) to cost
   at most 0.10%. Covering the DOWN-50 IL from pool fees alone
   needs volume of 85.79x / 14.30x / 4.29x the pool at fee tiers
   0.05/0.30/1.00% (illustrative grades). Insurance-fund POL (5% of
   NAV seeding 5% of the pool) burns US$ 193.02, 4.29% of the fund,
   on the BTC +50% day. Verdict: promise redemption at NAV, not a
   secondary market; no insurance POL by default. Decide with the
   section-10 package, T40, T43, T53. Full analysis in
   `teses-radicais/T62_liquidez-amm.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 62).

76. T63 fee-splitting comparison (tese radical T63, added
   2026-12-13): not computed by `simulate.py` — cross-referenced
   from `sim_t63_fatiamento_taxa.py` /
   `results_t63_fatiamento_taxa.csv` and printed as Scenario 76.
   The redeem fee was charged in wBTC with floor division, so at
   10 bps any redemption below 1,000 sats paid zero fee: splitting
   1 BTC into 100,101 chunks of 999 sats erased the US$ 90 fee
   (1,999-sat chunks: US$ 45.02). Saving per extra call is capped
   at 1 sat, break-even gas US$ 0.000899/call. Fix applied the same
   day: fees round up (ceil) on both sides, the split now pays
   100,101 sats — more than the single fee — minimum redeemable
   gross 2 sats, new test (139 passed). Verdict: keep ceil, declare
   it in the section-10 package. Decide ticket minimum with the
   section-10 package, T30, T40, T43. Full analysis in
   `teses-radicais/T63_fatiamento-taxa.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 63).

77. T64 oracle-error-inside-the-band comparison (tese radical T64,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t64_erro_oraculo_fronteira.py` /
   `results_t64_erro_oraculo_fronteira.csv` and printed as
   Scenario 77. The vault accepts the primary up to 1% from the
   secondary and prices everything off the primary; NAV =
   NAV0*(2-P/P0), so a 1% price error is a NAV error of x/(2-x)
   percent (x=P/P0): 1% at the anchor, 3% at x=1.5, 19% at x=1.9,
   199% at x=1.99. Redeeming 10% of supply at the band edge
   extracts a constant US$ 180 (20.00% of the true NAV at x=1.99;
   full redemption there pays US$ 2,700 against a true NAV of
   US$ 900); a rebalance at x=1.9 crystallizes -19.00%/+18.81%
   permanently; false terminal NAV=0 from x=1.9802 (true NAV
   US$ 1,782.18), masked death at x=2 reads NAV US$ 1,782.18 and
   pays US$ 1,800 that does not exist. A punctual keeper on the 5%
   deviation caps amplification at ~1.11x. Verdict: declare the
   cap in NAV error, scale the band by x, guard the terminal
   settle. Decide with the section-10 package, Tese 4, T34, T35,
   T49. Full analysis in
   `teses-radicais/T64_erro-oraculo-fronteira.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 64).

78. T65 zombie-vault / mass-exit externality comparison (tese
   radical T65, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t65_vault_zumbi.py` /
   `results_t65_vault_zumbi.csv` and printed as Scenario 78. The
   fixed batch cost F (gas + keeper minimum, T53) does not shrink
   when holders redeem: exit fraction f multiplies the fixed drag
   by ~1/(1-f) on whoever stays. At F=US$ 5/week a 99% exit leaves
   NAV US$ 989.10 paying 26.2865%/yr of fixed cost, zeroing in
   3.80 years with BTC flat (99.9% exit: US$ 179.91, 144.5167%/yr,
   0.69 years); the retained 10 bps redeem fee pre-funds at most
   ~18 weeks of F; the 0.1%-of-NAV keeper reward (T35 grade) stops
   covering F after a 94.54% exit at F=5 and a 44.49% exit at
   F=50, so the zombie is also unrebalanced; internalizing one
   year of F=5 for the remainers needs a 29-58 bps exit fee, above
   the 10 bps cap; the wind-down floor where fixed drag equals the
   package's 1.55%/yr is NAV US$ 16,774.19 at F=5 (81.44% exit).
   Verdict: declare a wind-down NAV floor with pro-rata closure,
   or whoever stays pays for whoever left. Decide with the
   section-10 package, T30, T35, T42, T53. Full analysis in
   `teses-radicais/T65_vault-zumbi.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 65).

79. T66 rebalance-flow feedback comparison (tese radical T66,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t66_realimentacao_fluxo.py` /
   `results_t66_realimentacao_fluxo.csv` and printed as Scenario 79.
   The rebalance delta is pro-cyclical and exact: |trade| =
   k*NAV*|r| with k=4 in the base design (BTC collateral + 2x
   short) and k=2 in the section-10 package (USDC + 1x) — at
   NAV US$ 90,000 a +-50% day trades US$ 180,000 of delta in the
   base, US$ 90,000 in the package. With linear impact eta per ADV
   fraction traded, exogenous moves amplify by A = 1/(1-g),
   g = eta*k*NAV/ADV: at eta=0.10 and ADV=US$ 2bn/day (illustrative
   grades), A = 1.0183 at NAV US$ 90M and 1.2195 at US$ 900M
   (package 1.0091 / 1.0989; eta=0.20 at US$ 900M: 1.5625); an
   exogenous +82% rally already kills at US$ 900M (package +91%);
   volatility drag scales with A^2 = 1.4872 there. Caps: A<=1.01
   needs NAV <= US$ 49.5M base (US$ 99.0M package), A<=1.05 needs
   <= US$ 238.1M; in the stress book (ADV/4, eta=0.20) A = 1.1682
   already at US$ 90M and the A<=1.05 cap falls to ~US$ 29.8M.
   Slicing into 10 with full impact decay brings A to 1.0183 at
   US$ 900M; permanent impact nullifies slicing. At central grades
   the T43 cap (~US$ 24.5M) binds first — feedback is the tail
   limit, and g sums other products' same-direction flow. Verdict:
   declare the mint cap also as an amplification budget in the
   stress book, delta-only execution in the adapter. Decide with
   the section-10 package, T31, T35, T43. Full analysis in
   `teses-radicais/T66_realimentacao-fluxo.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 66).

80. T67 governance on an elastic supply comparison (tese radical
   T67, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t67_governanca_supply_elastico.py` /
   `results_t67_governanca_supply_elastico.csv` and printed as
   Scenario 80. Phase 3 plans governance with timelock but never
   says which token votes; if DOWN votes, its elastic, redeemable
   supply makes control rentable: minting 50% of the post-mint
   supply needs a deposit equal to the whole NAV (US$ 90,000)
   but costs only US$ 179.91 in round-trip fees at 10 bps/side
   with BTC flat (US$ 260.91 via flash loan at an illustrative
   9 bps grade), against US$ 45,000 to buy a majority at NAV —
   which halves to US$ 22,500 after a +50% BTC day. Timelock
   alone does not defend if redeem is free during the wait;
   lock through execution exposes the attacker to -1x on the
   deposit (US$ 9,000 on a +10% day; US$ 1,053.03 of sideways
   drag over the scenario-18 path); time-weighted power caps a
   day-1 mint-majority at 3.23%; with 10% turnout and no quorum,
   minting 91 DOWN (US$ 18.19 of fees) wins any vote. Verdict:
   decide the voting asset before Phase 3 — separate fixed-supply
   token, time-weighted DOWN with quorum, or permanent multisig.
   Decide with T58, the section-10 package and Phase 3. Full
   analysis in `teses-radicais/T67_governanca-supply-elastico.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 67).

81. T68 DOWN as collateral / recursive loop comparison (tese
   radical T68, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t68_down_colateral_loop.py` /
   `results_t68_down_colateral_loop.csv` and printed as
   Scenario 81. Minting DOWN, depositing it, borrowing BTC
   against it and minting more turns -1x into -1/(1-lambda)x on
   own capital (-2x to -4x at LTV 50-75%, US$ 360-720 of fees to
   build and unwind), but because the debt is in BTC while the
   collateral is inverse to BTC, a rally moves both legs against
   the borrower: liquidation at +25.93% (LTV 50%), +13.33% (65%)
   and +6.25% (75%), vs +41.18%/+23.53%/+11.76% with USD debt.
   Surviving the +50% reference day caps LTV at 28.33% (-1.40x);
   BTC -50% pays 2.50-4.50x, which is why the loop will exist;
   two +10% days liquidate the 65% loop. Verdict: publish the
   r*(lambda) frontier and the honest max LTV before any listing;
   loop exposure is not the -1x promise. Decide with T40, T62,
   T66 and the section-10 package. Full analysis in
   `teses-radicais/T68_down-colateral-loop.md`; decision summary
   in `DECISOES_TESES_1_4_7.md` (Tese 68).

82. T69 DOWN as future-revenue hedge comparison (tese radical T69,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t69_hedge_receita.py` /
   `results_t69_hedge_receita.csv` and printed as Scenario 82.
   Buying DOWN at the notional of 1 BTC of future revenue locks
   one day exactly (US$ 90,000 at BTC -50% and +50%, US$ 180 of
   fees), but the static hedge is long gamma: +10%/day x7 ends at
   US$ 128,431.26 and -10%/day x10 at US$ 174,817.88, while
   volatile sideways bleeds US$ 7,889.66 in 10 days and
   US$ 21,654.71 in 30. Capital is 100% of notional vs 20% perp
   margin in the grade — US$ 3,600/year of opportunity cost at
   5%/year. Receiving only 0.5 BTC with a full hedge leaves
   US$ 22,500 in a +50% rally. Verdict: size by guaranteed minimum
   revenue; publish the capital-vs-margin trade honestly. Decide
   with T39, T40 and the section-10 package. Full analysis in
   `teses-radicais/T69_hedge-receita-futura.md`; decision summary
   in `DECISOES_TESES_1_4_7.md` (Tese 69).

83. T70 BTC+DOWN 50/50 synthetic-dollar comparison (tese radical
   T70, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t70_dolar_sintetico.py` /
   `results_t70_dolar_sintetico.csv` and printed as Scenario 83.
   Trading both legs back to 50/50 daily is gross-exact
   (US$ 90,000 at BTC -50%, +50% and even +100% in a day;
   +150% leaves US$ 112,500 but kills the vault), with a fee
   drag of 0.72%/year at |r|=2%/day and 3.42%/year at 10%.
   Static 50/50 is not cash: -4.38% in the volatile sideways
   10 days. Net carry is the short's funding: +11.57%/year at
   +3 bps/day, -10.37%/year at -3, breakeven +0.20 bps/day
   against the fee drag at |r|=2%. Both legs are wBTC, so a
   13% depeg costs the full 13% (US$ 78,300). Verdict:
   document as synthetic cash with the funding table, never
   as a stablecoin. Decide with T39, T54/T55 and the
   section-10 package. Full analysis in
   `teses-radicais/T70_dolar-sintetico.md`; decision summary
   in `DECISOES_TESES_1_4_7.md` (Tese 70).

84. T71 cross-hedge comparison (tese radical T71, added
   2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t71_hedge_cruzado.py` /
   `results_t71_hedge_cruzado.csv` and printed as Scenario 84.
   One-factor grade r_alt = beta*r_btc + eps, beta=1.2:
   hedging US$ 90,000 of altcoin takes h=beta, US$ 108,000 of
   DOWN, US$ 198,000 total capital; a clean -50% BTC day
   closes at exactly US$ 198,000. Only 59.02% of variance is
   removable at sigma_btc=sigma_eps=2%/day (vol 3.12% ->
   2.00%); eps passes through whole (eps -30% closes
   US$ 171,000, -13.64%, with BTC flat or +50%). A +-10%
   10-day sideways bleeds to US$ 187,554.87 (-5.28% of total
   capital); breakeven funding +48.36 bps/day. Beta error is
   direct net exposure; beta jumping to 1.8 in the crash
   closes US$ 171,000. Verdict: document as BTC-factor hedge
   with the basis-risk table, never as altcoin insurance.
   Decide with T39, T41 and the section-10 package. Full
   analysis in `teses-radicais/T71_hedge-cruzado-altcoin.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 71).

85. T72 short-variance comparison (tese radical T72, added
   2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t72_variancia.py` /
   `results_t72_variancia.csv` and printed as Scenario 85.
   E[log DOWN factor] ~= -mu - sigma^2 per day: at mu=0 the
   holder pays the full realized variance (exact 2-day
   return-to-start cycles drag 3.92/23.87/91.75 bps/day at
   +-2%/5%/10%, scenarios 18/23/3). Annual drag on
   US$ 90,000: sigma=2%/day -> US$ 77,774.19 (-13.58%),
   3% -> US$ 64,800.26 (-28.00%), 4% -> US$ 50,189.69
   (-44.23%) — also the BTC fall needed just to break even.
   Breakeven funding f*=sigma^2/2 (2.00/4.50/8.00 bps/day at
   sigma=2%/3%/4%); +3 bps/day implies 2.45%/day vol,
   +1.5 bps/day only 1.73%/day. At f=+3 bps/day, sigma=3%
   closes US$ 80,665.39 (-10.37%); at f=+1.5, even sigma=2%
   loses (-3.58%). Verdict: publish breakeven sigma sqrt(2f)
   next to NAV; funding alone is not disclosure. Decide with
   T15, T29 and the section-10 package. Full analysis in
   `teses-radicais/T72_venda-de-variancia.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 72).

86. T73 Kelly-size comparison (tese radical T73, added
   2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t73_kelly.py` /
   `results_t73_kelly.csv` and printed as Scenario 86.
   Constant fraction w in DOWN (rest cash): g(w) =
   w*a - w^2*sigma^2/2, a = -mu - sigma^2/2 + 2f,
   w* = a/sigma^2, and g(1) reproduces T72. At mu=0 only
   sigma=2%/day with f=+3 bps/day justifies w*=1.00
   (+7.57%/yr gross); sigma=3%/f=+3 wants w*=0.167
   (+0.46%/yr vs -10.37%/yr fully invested) and
   sigma=2%/f=+1.5 wants w*=0.25 (+0.46% vs -3.58%).
   With no funding premium and no bearish view raw w* is
   -0.5 at every sigma — Kelly says hold none. A 1 bp/day
   error in mu moves w* by 0.25 at sigma=2%, so w* is an
   optimistic ceiling; half-Kelly keeps 75% of the growth
   at half the volatility, and daily rebalancing to w
   costs ~27% of the central g(w*) at 10 bps turnover.
   Verdict: publish implied w* next to NAV; DOWN is a
   tactical size, not a full allocation. Decide with T39,
   T70, T72 and the section-10 package. Full analysis in
   `teses-radicais/T73_tamanho-kelly.md`; decision summary
   in `DECISOES_TESES_1_4_7.md` (Tese 73).

87. T74 anti-liquidation-reserve comparison (tese radical
   T74, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t74_reserva_antiliquidacao.py` /
   `results_t74_reserva_antiliquidacao.csv` and printed as
   Scenario 87. Borrower with 1 BTC collateral at US$ 90,000,
   US$ 45,000 debt, 75% liquidation threshold (liquidates at
   US$ 60,000 with no reserve). An emergency reserve of
   C = US$ 22,500 (half the debt) held in DOWN is worth the
   whole debt if BTC goes to zero in a day, so the liquidation
   price goes to US$ 0 — against US$ 30,000 for the same C in
   cash and US$ 48,000 in extra BTC collateral. In a
   -10%/day x10 crash equity closes at US$ 44,740.27 (DOWN
   reserve) vs US$ 8,881.06 (cash). The premium is rally drag
   (US$ 11,250 vs cash on a +50% day) and sideways decay
   (reserve US$ 17,086.32 after 30 volatile days, top-ups
   required), and a reserve outside the protocol does not
   enter the LTV: losing the race to the liquidation bot costs
   the bonus (US$ 2,250 in the grade). Verdict: nameable
   product sized at L/2 with the resulting liquidation price
   disclosed, but only with automatic deploy (LTV-triggered
   escrow/keeper or DOWN as haircut collateral). Decide with
   T15, T39, T68 and the section-10 package. Full analysis in
   `teses-radicais/T74_reserva-antiliquidacao.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 74).

88. T75 DOWN-as-CDP-collateral comparison (tese radical
   T75, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t75_down_cdp.py` /
   `results_t75_down_cdp.csv` and printed as Scenario 88.
   US$ 90,000 of DOWN collateral, US$ 45,000 dollar debt, 75%
   liquidation threshold. One-day liquidation mirrors a BTC
   CDP exactly (BTC +33.33% to US$ 120,000 vs -33.33% to
   US$ 60,000), but the path breaks the mirror: a +10%/day
   rally liquidates in 3.85 days (BTC +44.31% cumulative), a
   -10%/day x10 crash lifts collateral to US$ 233,436.82
   (LTV 19.28%), and volatile sideways liquidates with BTC
   going nowhere (44.19 days at +-10%, 169.89 at +-5%,
   1,033.53 at +-2%; 8%/yr interest plus +-2% sideways
   liquidates in 673 days). Liquidations redeem DOWN and buy
   BTC to close shorts — a positive feedback in the rally,
   exactly when the vault nears its own boundary. Surviving
   90 sideways days without top-up caps initial LTV at
   60.50% (+-5%) or 32.84% (+-10%). Verdict: haircut by
   horizon/decay budget, not by the one-day LT; decide
   whether to support listing at all. Decide with T40, T62,
   T66, T68, T70 and the section-10 package. Full analysis
   in `teses-radicais/T75_down-cdp.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 75).

89. T76 short-DOWN leveraged-long comparison (tese radical
   T76, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t76_short_down.py` /
   `results_t76_short_down.csv` and printed as Scenario 89.
   US$ 90,000 capital, borrow US$ 45,000 of DOWN, hold
   US$ 135,000 of BTC: a static +2x long (b = 1 gives +3x).
   One day is exact (+50% BTC -> US$ 180,000; -50% zeroes the
   +2x, -33.33% the +3x), but the path self-deleverages in a
   rally (+10%/day x10: US$ 334,464.70 vs US$ 557,256.28 for a
   daily-reset +2x token; effective leverage falls to 1.09x)
   and liquidates in a crash (-10%/day: 75% LT in 4.04 days,
   equity zero in 5.47 days; the reset token ends at
   US$ 9,663.68 without dying). Sideways, the short collects
   the decay the long pays: +12.03% in 30 days at +-10%/day
   with BTC flat (US$ 100,827.36), while the reset token loses
   exactly what DOWN loses (US$ 68,345.29). Breakeven borrow
   is sigma^2 - 2f (T72): 14.60%/yr at sigma = 2%/day with no
   funding, negative (-2.00 bps/day) at funding +3 bps/day —
   a borrow market only clears when volatility beats funding.
   The squeeze is capped by elastic mint (repay via mint at
   10 bps costs US$ 45 vs US$ 4,500 for a 10% secondary
   premium), a cap that vanishes while mint is paused.
   Verdict: publish breakeven borrow next to T72's breakeven
   sigma; static 2x is not reset 2x; supporting a lending
   listing (T75) means accepting this short. Decide with
   T40, T62, T68, T72, T75 and the section-10 package. Full
   analysis in `teses-radicais/T76_short-down.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 76).

90. T77 DCA-into-DOWN comparison (tese radical T77, added
   2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t77_dca_down.py` /
   `results_t77_dca_down.csv` and printed as Scenario 90.
   US$ 90,000 budget over 30 days: lump sum, 3 deposits or 30
   daily deposits. In a trend DCA is only partial exposure
   (average lot age 15.5 days, 51.67% of the budget exposed on
   average): -2%/day closes lump US$ 163,022.54 vs DCA
   US$ 124,138.32; +2%/day US$ 49,093.59 vs US$ 66,813.81.
   Shock timing decides: a -50% crash on day 1 pays DCA
   US$ 91,500 vs US$ 135,000 lump; on day 30 both get
   US$ 135,000 — a hedge is sized by notional, not accumulated
   by calendar (T69). Sideways, the deposit-calendar phase
   rules: +-10% closes DCA -8.57% in one phase and -16.99%
   flipped (lump -24.06% either way); at +-2%, +0.39% vs
   -1.58% (worse than lump -1.17%). Average cost US$ 83.06
   with a final price of US$ 75.94 in the +-10% sideways:
   buying cheaper follows the -mu - sigma^2 + 2f drift (T72),
   it does not beat it. A US$ 5 fixed cost per deposit (grade)
   is 1.67% of a US$ 9,000 total DCA. Verdict: publish the
   honest DCA table if scheduled deposits are ever marketed;
   DCA only delays arrival at the Kelly size (T73). Decide
   with T53, T61, T63, T69, T72, T73 and the section-10
   package. Full analysis in `teses-radicais/T77_dca-down.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 77).

91. T78 holder-exit-rules comparison (tese radical T78, added
   2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t78_regras_saida.py` /
   `results_t78_regras_saida.csv` and printed as Scenario 91.
   US$ 90,000 DOWN position over 30 days, rules checked at the
   daily close, no re-entry. In a trend the stop works with
   overshoot: BTC +2%/day closes holding at US$ 49,093.59; a
   20% stop exits day 12 at US$ 70,624.51 (-21.53%, not -20%).
   In a one-day +50% gap every stop exits at US$ 45,000, the
   same as holding — gap protection is position size (T73) or
   puts (T15). Sideways the stop is a decay timer: -20% from
   decay alone in 24.32 days at +-10%/day (93.50 at +-5%,
   568.79 at +-2%), firing day 15 on the built path by phase
   (T61). In a V (+2%/day x15, -2%/day x15) the stop locks
   US$ 70,624.51 where holding closes US$ 89,461.51. A +50%
   take-profit caps the -2%/day fall at US$ 136,409.97 vs
   US$ 163,022.54, but saves the crash-and-recovery
   (US$ 144,945.90 vs US$ 85,589.10; 20% trailing
   US$ 105,665.56). As a hedge, a stop with no re-entry turns
   the protection off: after a 12-day rise and a -50% crash,
   wealth is US$ 127,695.39 stopped vs US$ 163,007.64 holding.
   Verdict: publish the honest exit-rule table if exit rules
   are ever marketed; size caps the maximum loss, not the
   stop. Decide with T15, T61, T69, T72, T73 and the
   section-10 package. Full analysis in
   `teses-radicais/T78_regras-de-saida.md`; decision summary
   in `DECISOES_TESES_1_4_7.md` (Tese 78).

92. T79 LP-in-an-AMM comparison (tese radical T79, added
   2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t79_lp_amm.py` /
   `results_t79_lp_amm.csv` and printed as Scenario 92.
   US$ 90,000 constant-product pool, 50/50, vs holding both
   legs. LP DOWN/USDC is half-DOWN plus short volatility
   (value 90,000*sqrt(k)): BTC -50% in a day closes
   US$ 110,227.04 vs US$ 112,500.00 hold (IL -2.02%), BTC
   +50% closes US$ 63,639.61 vs US$ 67,500.00 (IL -5.72%),
   and the +100% day zeroes the whole LP (US$ 0 vs
   US$ 45,000.00 hold) as arbitrage drains the USDC. LP
   DOWN/BTC destroys the T70 hedge in both directions
   (value scales sqrt(1-r^2)): BTC -50% or +50% both close
   US$ 77,942.29 vs US$ 90,000.00 hold. Sideways 30 days at
   +-10%/day: LP US$ 78,428.79 vs hold US$ 79,172.64 (decay
   on half the capital plus IL). LVR ~ sigma^2/8 per day:
   at sigma 5%/day, 11.41%/year of the pool, needing
   10.42%/day turnover at a 30 bps pool fee (grade) to
   break even; DOWN/BTC quadruples LVR. Paying one +50%
   day's IL from 30 bps fees needs 14.30x the pool in
   volume (44.66x for DOWN/BTC). Verdict: incentivise
   DOWN/USDC if anything, never DOWN/BTC, and show the
   +100% zero. Decide with T40, T62, T70, T72 and the
   section-10 package. Full analysis in
   `teses-radicais/T79_lp-amm.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 79).

93. T80 staking-the-fees comparison (tese radical T80, added
   2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t80_staking_taxas.py` /
   `results_t80_staking_taxas.csv` and printed as Scenario 93.
   Distributing the 5-10 bps mint/redeem fee to locked DOWN:
   yield/day = fee x turnover / staked fraction. All staked
   at 10 bps, turnover 1%/5%/10% a day yields
   0.37%/1.84%/3.72% a year; paying the T72 variance drag
   needs breakeven turnover of 40%/day at sigma 2%/day
   (US$ 36,000/day on the US$ 90,000 reference NAV, 146x NAV
   a year), 80%/day at 5 bps, 90%/day at sigma 3%, 250%/day
   at sigma 5%. A high APY is a small denominator: 10%
   staked shows 20.02%/year on the same revenue, paid by
   the unstaked 90%. The round-trip fee takes 40 days of
   yield to recover at 5%/day turnover; one locked +50% BTC
   day costs 1,732.87 days of breakeven yield. Fee revenue
   at 5%/day turnover is US$ 4.50/day — the same money that
   would fund insurance/keeper. Verdict: no staking APY
   without turnover and staked fraction beside it; the flow
   fee buys survival in the insurance fund, not marketing.
   Decide with T22, T30, T53, T65, T72 and the section-10
   package. Full analysis in
   `teses-radicais/T80_staking-taxas.md`; decision summary
   in `DECISOES_TESES_1_4_7.md` (Tese 80).

94. T81 DOWN-vs-bought-put comparison (tese radical T81, added
   2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t81_down_vs_put.py` /
   `results_t81_down_vs_put.csv` and printed as Scenario 94.
   The holder's choice the T15 vault mechanism never priced:
   DOWN vs a 30-day ATM BTC put on the same US$ 90,000
   notional (Black-Scholes, r=0, no skew, sigma grades). The
   premium is the price of the loss cap: US$ 5,893.13 at
   sigma 3%/day (6.55% of notional). One-day crash -50%: the
   put nets US$ 39,106.87, DOWN gains the full US$ 45,000.00
   — the difference is exactly the premium. One-day rally
   +50%: the put loses only the premium, DOWN loses
   US$ 45,000.00 (7.64x the premium). Downtrend -2%/day for
   30 days: DOWN US$ 163,022.54 vs put intrinsic
   US$ 40,906.41 — the daily reset compounds. Sideways with
   BTC flat: the put loses the premium, DOWN loses
   US$ 21,654.71 at +-10%/day and US$ 1,053.03 at +-2%/day.
   Rolling the ATM put for a year costs 79.67% of notional
   on the grade vs 28.00%/year DOWN drag at sigma 3%/day;
   one premium equals 75.25 days of decay. Verdict: show the
   put beside DOWN in hedge material — capped loss is a
   different customer. Decide with T15, T39, T69, T72, T73
   and the section-10 package. Full analysis in
   `teses-radicais/T81_down-vs-put.md`; decision summary in
   `DECISOES_TESES_1_4_7.md` (Tese 81).

95. T82 DOWN-vs-direct-perp-short comparison (tese radical T82,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t82_down_vs_perp.py` /
   `results_t82_down_vs_perp.csv` and printed as Scenario 95.
   The holder alternative T81's put comparison left out: short
   BTC directly on a perp, same US$ 90,000 capital and
   notional. One day is an exact tie (crash -50%: both
   US$ 135,000.00; rally +50%: both US$ 45,000.00 at full
   margin), and the perp round-trip is cheaper on the grade
   (taker 4.5 bps/side US$ 81.00 vs mint/redeem 10 bps
   US$ 180.00). The reset compounds both ways: -2%/day for 30
   days DOWN US$ 163,022.54 vs perp US$ 130,906.41; +2%/day
   DOWN US$ 49,093.59 vs perp US$ 16,977.46. Sideways with BTC
   flat the perp does not bleed: US$ 90,000.00 gross vs DOWN
   US$ 68,345.29 at +-10%/day. Funding breakeven against the
   decay is f* = sigma^2/day (4.00/9.00/25.00 bps/day at
   sigma 2%/3%/5%/day) — twice the vault's T72 f*, because
   the vault earns funding on the 2x short. Isolated margin
   of 20% frees US$ 72,000.00 (80% of capital) but liquidates
   on day 1.91 of a +10%/day rally; full margin on day 7.27;
   DOWN closes day 10 at US$ 31,381.06 and never zeroes on a
   gradual rally — the margin risk migrates to the vault's
   2x short (+50% intraday frontier, scenarios 20-22).
   Verdict: show the direct perp beside DOWN; sell convexity
   and no margin management, not -1x itself. Decide with T39,
   T69, T72, T73, T81 and the section-10 package. Full
   analysis in `teses-radicais/T82_down-vs-perp.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 82).

96. T83 DOWN-plus-bought-call comparison (tese radical T83,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t83_down_call.py` /
   `results_t83_down_call.csv` and printed as Scenario 96.
   Combining DOWN with an ATM call bought on the same
   notional (strike US$ 90,000, 30 days, premium
   US$ 5,893.13 at sigma 3%/day, the T81 grade) buys back
   the put's loss cap: for one day the payoff is identical
   to the put by parity (crash -50%: P&L US$ 39,106.87 both;
   rally +50%/+100%: -US$ 5,893.13 both; above +100% the
   NAV's zero floor breaks parity for the combo,
   +US$ 84,106.87 at BTC +200%). Over 30 days the reset
   separates them: -2%/day trend P&L US$ 67,129.41 vs the
   put's US$ 35,013.28, and +2%/day US$ 26,223.00 vs
   -US$ 5,893.13 — long trend both ways. Sideways it pays
   premium and decay: -US$ 27,547.85 at +-10%/day and
   -US$ 6,946.16 at +-2%/day, vs the put's -US$ 5,893.13.
   The price is capital: US$ 95,893.13 committed (106.55%
   of notional, 16.27x the put premium) and rolling the
   call costs US$ 70,717.57/year (78.58% of notional) on
   the grade. Verdict: show the combo as a long-trend
   position with a one-day cap, never as insured DOWN;
   print the committed capital beside it. Decide with T15,
   T39, T69, T72, T73, T81, T82 and the section-10 package.
   Full analysis in `teses-radicais/T83_down-mais-call.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 83).

97. T84 collar-on-DOWN comparison (tese radical T84,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t84_collar.py` /
   `results_t84_collar.csv` and printed as Scenario 97.
   Selling a put to fund the T83 call: on the grade
   (sigma 3%/day, 30 days) the -10% put (strike
   US$ 81,000) pays US$ 2,207.71, only 37.46% of the
   US$ 5,893.13 call premium, and the -20% put pays
   US$ 530.40 (9.00%). Zero cost requires selling the ATM
   put, which makes the one-day payoff identically zero
   (crash -50% and rally +50% both P&L US$ 0.00) — the
   free cap sells the crash. What remains over 30 days is
   reset convexity alone: +-2%/day trends both pay
   US$ 32,116.13, sideways +-10%/day loses US$ 21,654.71
   (pure decay). The partial collar at 81,000 caps the
   one-day crash at US$ 5,314.58 vs the T83 combo's
   US$ 39,106.87 to save US$ 2,207.71 of premium, and
   cash-secured margin on the sold put takes capital to
   US$ 174,685.42 (194.09% of notional). Verdict: the cap
   does not self-fund; a capped series (T81) must charge
   explicit premium. Decide with T15, T39, T69, T72, T73,
   T81, T82, T83 and the section-10 package. Full analysis
   in `teses-radicais/T84_collar-down.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 84).


98. T85 DOWN-plus-bought-straddle comparison (tese radical
   T85, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t85_down_straddle.py` /
   `results_t85_down_straddle.csv` and printed as
   Scenario 98. Buying an ATM call and put alongside DOWN
   (straddle premium US$ 11,786.26, sigma 3%/day, 30 days,
   T81 grade) does not buy symmetric volatility: one day,
   by parity, the combo is exactly two puts (crash -50%
   P&L US$ 78,213.74 both; rally +50% -US$ 11,786.26 both,
   where the straddle alone would make US$ 33,213.74) —
   DOWN kills the straddle's upside and doubles the
   downside, breakeven -6.55% down vs +113.10% up (NAV
   zero floor; +200% in a day pays +US$ 78,213.74). Over
   30 days the reset separates it from the two puts by
   T84's convexity: +-2%/day trends add US$ 32,116.13
   (fall US$ 102,142.69 vs US$ 70,026.56; rise
   US$ 20,329.87 vs -US$ 11,786.26) and sideways +-10%/day
   subtracts the decay (-US$ 33,440.98 vs -US$ 11,786.26).
   Committed capital US$ 101,786.26 (113.10% of notional,
   8.64x the straddle premium alone), roll
   US$ 141,435.14/year (157.15% of notional) on the grade.
   Verdict: symmetric volatility is bought without DOWN;
   a volatility series on DOWN is born directional.
   Decide with T15, T39, T69, T72, T73, T81, T82, T83, T84
   and the section-10 package. Full analysis in
   `teses-radicais/T85_down-mais-straddle.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 85).

99. T86 DOWN-plus-bought-strangle comparison (tese radical
   T86, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t86_down_strangle.py` /
   `results_t86_down_strangle.csv` and printed as
   Scenario 99. The cheap version of T85: strangle strikes
   +-10% (call 99,000 at US$ 2,697.25, put 81,000 at
   US$ 2,207.71), premium US$ 4,904.97, 58.38% cheaper than
   the straddle. The discount creates a dead zone: between
   +10% and +100% in a day the combo loses a constant
   US$ 13,904.97, more than T85's US$ 11,786.26, and
   breakevens worsen both ways (-7.72% down vs -6.55%,
   +115.45% up vs +113.10%; crash -50% pays US$ 76,095.03
   vs US$ 78,213.74). Where options expire worthless the
   US$ 6,881.30 premium saving shows up whole (sideways
   +-10%/day -US$ 26,559.68 vs -US$ 33,440.98); in 30-day
   trend the combo trails T85 by US$ 2,118.70 both ways.
   Committed capital US$ 94,904.97 (105.45% of notional),
   roll US$ 58,859.59/year (65.40%) on the grade. Verdict:
   a cheaper sideways bet, not cheaper volatility; the
   directional name from T85 still applies. Decide with
   T15, T39, T69, T72, T73, T81, T82, T83, T84, T85 and
   the section-10 package. Full analysis in
   `teses-radicais/T86_down-mais-strangle.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 86).

100. T87 DOWN-plus-sold-strangle comparison (tese radical
   T87, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t87_down_strangle_vendido.py`
   / `results_t87_down_strangle_vendido.csv` and printed as
   Scenario 100. The mirror of T86: selling the +-10%
   strangle receives US$ 4,904.97 of premium to finance
   DOWN's decay. Calm sideways it pays (premium 4.66x the
   +-2%/day decay, combo +US$ 3,851.94); violent sideways
   it covers only 22.65% (+-10%/day -US$ 16,749.75 vs
   -US$ 21,654.71). The crash becomes a cap: any one-day
   fall beyond -10% pays the same US$ 13,904.97 (crash
   -50% vs +US$ 45,000 for DOWN alone) and the rally loses
   its floor (+50% in a day -US$ 76,095.03, equity zero at
   +55%, +100% -US$ 166,095.03; +2%/day trend
   -US$ 100,023.99). Breakeven +5.45% up in a day, max gain
   US$ 13,904.97, loss unlimited; gross premium 65.40% of
   notional/year before payoffs; net capital 94.55%.
   Verdict: selling volatility on DOWN sells the crash
   itself. Decide with T15, T39, T69, T72, T73, T81, T82,
   T83, T84, T85, T86 and the section-10 package. Full
   analysis in `teses-radicais/T87_down-mais-strangle-vendido.md`;
   decision summary in `DECISOES_TESES_1_4_7.md` (Tese 87).


101. T88 DOWN-plus-iron-condor comparison (tese radical
   T88, added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t88_iron_condor.py`
   / `results_t88_iron_condor.csv` and printed as
   Scenario 101. The defined-risk correction of T87: buy
   the +-20% wings (put US$ 72,000, call US$ 108,000) over
   the sold +-10% strangle. Wings cost US$ 1,618.74
   (33.00% of the premium sold); net premium US$ 3,286.23,
   net capital 96.35% of notional. Beyond the wings the
   combo is DOWN alone minus US$ 5,713.77 (spread width
   US$ 9,000 minus net premium): crash -50% in a day
   +US$ 39,286.23 vs +US$ 45,000 alone and +US$ 13,904.97
   for T87, plateau US$ 12,286.23 between -10% and -20%;
   fall trend +US$ 67,308.77 vs +US$ 73,022.54. The rally
   gains a cap but not a floor: +50% -US$ 50,713.77,
   +100%/+200% -US$ 95,713.77 — more than the net capital,
   equity -US$ 9,000 (the spread width), because DOWN
   zeroes and the spread still owes US$ 9,000; rise trend
   -US$ 46,620.18 vs -US$ 40,906.41. Decay financing
   shrinks: flat +US$ 3,286.23, breakeven +3.65%,
   +-2%/day sideways 3.12x the decay (combo +US$ 2,233.20),
   +-10%/day only 15.18% (combo -US$ 18,368.49, worse than
   T87's -US$ 16,749.75 — in violent sideways the wings are
   pure cost). Gross net premium 43.82% of notional/year
   before payoffs. Verdict: the first options structure
   that does not destroy the product, at a fixed discount
   and a broken zero floor. Decide with T15, T39, T69, T72,
   T73, T81, T82, T83, T84, T85, T86, T87 and the section-10
   package. Full analysis in
   `teses-radicais/T88_iron-condor-down.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 88).

102. T89 DOWN-plus-asymmetric-wings comparison (tese
   radical T89, added 2026-12-13): not computed by
   `simulate.py` — cross-referenced from
   `sim_t89_asas_assimetricas.py`
   / `results_t89_asas_assimetricas.csv` and printed as
   Scenario 102. Buy only one wing of T88's condor: the
   put wing costs US$ 530.40, the call wing US$ 1,088.34
   (2.05x — +-20% arithmetic is not log-symmetric).
   Put wing only: net premium US$ 4,374.57, crash -50%
   in a day +US$ 40,374.57 (better than T88's
   +US$ 39,286.23), fall trend +US$ 68,397.11, breakeven
   +4.86%, decay cover back to 20.20% sideways
   +-10%/day (combo -US$ 17,280.15) and 4.15x at
   +-2%/day (+US$ 3,321.54) — at the price of a naked
   sold call: +50% -US$ 76,625.43, equity zero at +55%,
   +100% -US$ 166,625.43, rise trend -US$ 100,554.39.
   Call wing only is the worst of both: net premium
   US$ 3,816.62, crash still capped at +US$ 12,816.62
   (less than T87 with no wing) and extreme rally still
   leaves equity -US$ 9,000 — the dear wing buys a cap,
   not a floor. Log-symmetric put wing (US$ 75,000)
   costs US$ 906.95 and improves the crash to
   +US$ 42,998.01; part of the asymmetry is strike
   convention, and real downside skew erodes the rest.
   Verdict: declare which tail is insured and which is
   naked. Decide with T15, T39, T69, T72, T73, T81, T82,
   T83, T84, T85, T86, T87, T88 and the section-10
   package. Full analysis in
   `teses-radicais/T89_asas-assimetricas.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 89).

103. T90 reset-frequency comparison (tese radical T90, added
   2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t90_frequencia_reset.py`
   / `results_t90_frequencia_reset.csv` and printed as
   Scenario 103. Same price path, three clocks. Intraday
   variance: +10% round trip every day for 30 days leaves
   the daily reset at US$ 90,000.00 (it sees nothing) and
   the 12h reset at US$ 51,900.87 (-42.33%); +2% round trip:
   US$ 87,906.26 vs flat. Smooth trend compounds the other
   way: -2%/day 12h US$ 163,994.00 vs daily US$ 163,022.54
   vs weekly US$ 153,568.39; +2%/day US$ 49,392.07 vs
   US$ 49,093.59 vs US$ 45,362.04 — weekly worst both ways,
   continuous limit US$ 164,990.99 / US$ 49,686.38 is the
   pure price inverse. Frontier is per interval: smooth
   +60% day hourly US$ 55,724.37 where daily liquidates
   (C1 +50%), smooth +100% day hourly US$ 44,081.79 vs
   daily zero — but a single +50% gap liquidates every
   frequency. Execution cost grows with sqrt(frequency):
   hourly maker 0.0070% NAV/day (2.54%/yr), daily 0.0014%
   (0.52%/yr), ratio 4.90x. Verdict: no dominant frequency;
   declare intraday variance, compounding and per-interval
   frontier together. Decide with T17, T26, T35, T61 and
   the section-10 package. Full analysis in
   `teses-radicais/T90_frequencia-reset.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 90).

104. T91 partial-reset comparison (tese radical T91, added
   2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t91_reset_parcial.py`
   / `results_t91_reset_parcial.csv` and printed as
   Scenario 104. Every reset moves only a fraction lambda
   of the delta gap back to the -1x target (lambda=1 is
   the base design, lambda=0 never rebalances). Sideways
   round trip (+10% / -9.09%) for 30 days: lambda=1 ends
   at US$ 68,345.29 (-24.06%), lambda=0.5 at
   US$ 81,807.09 (-9.10%), lambda=0 flat at US$ 90,000.00
   — the decay is the reset. Trend gives the compounding
   back both ways: -2%/day lambda=0.5 US$ 159,722.92 vs
   lambda=1 US$ 163,022.54; +2%/day US$ 47,891.89 vs
   US$ 49,093.59; and the beta stops being -1x (after a
   +10% day lambda=0.5 sits at beta 1.1111, after -10%
   at 0.9091, after +50% at 2.0000) — a mean-reversion
   bet inside the hedge. Frontier flips by path: crash
   -50% then recovery +100% zeroes lambda=1 but leaves
   lambda=0.5 at US$ 45,000.00, while a smooth +10%/day
   rally kills lambda=0 on day 8 and lambda=0.25 on
   day 12 (lambda=0.5 ends 30 days at US$ 1,216.11 vs
   US$ 3,815.20); a single +100% gap zeroes every lambda.
   Turnover does not fall with lambda in a trend (the
   unclosed gap accumulates): lambda=0.5 turns over
   91.43% of lambda=1 in the -2%/day fall and 100.39% in
   the +2%/day rise, vs 36.79% sideways. Verdict: lambda
   is a product parameter disguised as execution; declare
   the lagged beta. Decide with T26, T36, T90 and the
   section-10 package. Full analysis in
   `teses-radicais/T91_reset-parcial.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 91).

105. T92 asymmetric-lambda comparison (tese radical T92,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t92_lambda_assimetrico.py`
   / `results_t92_lambda_assimetrico.csv` and printed as
   Scenario 105. Lambda depends on the day's sign or the
   beta state (the open caveat of T91). The safety ratchet
   (lambda=1 after up days, 0.5 after down days) keeps
   both good frontiers: smooth +10%/day for 30 days ends
   at US$ 3,815.20, exactly lambda=1, and crash -50% +
   recovery +100% ends at US$ 45,000.00 like lambda=0.5,
   with sideways in between at US$ 77,758.34 (-13.60%,
   turnover 55.03% of full). The price is crash
   compounding: -10%/day for 30 days pays
   US$ 1,074,988.28 vs US$ 1,570,446.20 at lambda=1. The
   inverse ratchet is dominated (crash+recovery zeroes).
   A beta>=1.25 trigger is a return trigger in disguise
   ((1+r)/(1-r), threshold r>=+11.11%): it never fires
   sideways (US$ 81,807.09, the pure lambda=0.5) and
   nearly matches lambda=1 in the smooth rally
   (US$ 3,166.59). Verdict: state-dependent lambda
   chooses which payoff to sell. Decide with T26, T36,
   T90, T91 and the section-10 package. Full analysis in
   `teses-radicais/T92_lambda-assimetrico.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 92).

106. T93 lambda under mixed returns (tese radical T93,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t93_lambda_misto.py`
   / `results_t93_lambda_misto.csv` and printed as
   Scenario 106. The T92 rules over 2,000 seeded
   synthetic 90-day paths per regime (neutral, up, down,
   high-vol). Median NAVs differ by under ~1.3% across
   rules in every regime (neutral: lambda=1
   US$ 85,302.57, lambda=0.5 US$ 85,304.41, ratchet
   US$ 85,310.79) — the perfect-sideways decay discount
   was a property of the path, not the rule. The ratchet
   beats lambda=1 in 63.40% of neutral paths, 79.10% up
   and 68.75% high-vol, but only 41.85% down: it sells
   the regime where DOWN should pay most. A beta>=1.25
   trigger fires on 0.42% of neutral days and sits on
   lambda=0.5; 1.10 fires on 8.45% and lands in between;
   1.50 is lambda=0.5 renamed. What remains is turnover
   (57.16% / 74.63% of full), worth US$ 28.24 / US$ 16.73
   per 90 days at maker grade. Verdict: partial lambda
   is a regime bet plus a modest execution discount,
   not a NAV gain. Decide with T26, T36, T90, T91, T92
   and the section-10 package. Full analysis in
   `teses-radicais/T93_lambda-misto.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 93).

107. T94 lambda under autocorrelation (tese radical T94,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from
   `sim_t94_lambda_autocorrelacao.py` /
   `results_t94_lambda_autocorrelacao.csv` and printed as
   Scenario 107. Lambda in {0, 0.25, 0.5, 0.75, 1} and
   the T92 ratchet over 2,000 seeded synthetic 90-day
   AR(1) paths per regime (sigma 3.5%/day, 7% at the
   extremes; phi in {-0.4, -0.2, 0, +0.2, +0.4}). At
   phi=0 the medians nearly coincide (lambda=1
   US$ 86,099.88, ratchet US$ 86,377.25), replicating
   T93. At phi=-0.4 the median falls monotonically with
   lambda (0.25: US$ 90,446.44, +5.43% over lambda=1
   US$ 85,785.77, beating it in 99.60% of paths; ratchet
   99.85%; at sigma 7% lambda=0.25 is +24.90%). At
   phi=+0.4 the sign flips: lambda=1 is best
   (US$ 86,553.79), lambda=0.5 beats it in 0.05% of
   paths and the ratchet in 2.95% (at sigma 7%
   lambda=0.5 is -20.64%). No interior optimum: the
   corner swaps with the sign of phi, and lambda=0's
   high median hides 10.85%-33.15% zeroed paths.
   Verdict: partial lambda is an autocorrelation bet
   that only pays with measured negative phi (M9);
   without that measurement the full reset stands.
   Decide with T26, T36, T90, T91, T92, T93 and the
   section-10 package. Full analysis in
   `teses-radicais/T94_lambda-autocorrelacao.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 94).


108. T95 adaptive lambda (tese radical T95,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t95_lambda_adaptativo.py`
   / `results_t95_lambda_adaptativo.csv` and printed as
   Scenario 108. A trailing-autocorrelation sign rule
   (window 30/60/90 days; phi-hat < 0 -> lambda=0.25,
   else lambda=1; threshold variant phi-hat < -0.15)
   against lambda=1, fixed 0.25, the T92 ratchet and an
   oracle that knows the day's true phi, over 2,000
   seeded synthetic 90-day AR(1) paths per regime
   (sigma 3.5%/day, 90-day warm-up). With phi fixed at
   +/-0.4 the 60-day window matches the oracle median
   (phi=-0.4: US$ 89,225.80, +5.55% over lambda=1;
   phi=+0.4: US$ 83,891.02, equal to lambda=1). At
   phi=0 the pure sign rule sits at lambda=0.25 on
   58.89% of days from estimator bias (~-1/(W-1)); the
   -0.15 threshold cuts that to 3.33%. On a day-45 sign
   flip the lag decides: -0.4 to +0.4, the 30-day
   window captures 65.4% of the oracle gain (+2.53%
   over lambda=1), 60 days captures ~0% and 90 days
   ends below lambda=1; the reverse flip captures
   70.6% / 56.0% / 24.3%. Verdict: adaptive lambda
   needs a short window, a declared negative
   threshold, and M9 measuring phi level, sign-flip
   rate and behaviour near phi=0. Decide with T26,
   T36, T90-T94 and the section-10 package. Full
   analysis in `teses-radicais/T95_lambda-adaptativo.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 95).

109. T96 continuous lambda (tese radical T96,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t96_lambda_continuo.py`
   / `results_t96_lambda_continuo.csv` and printed as
   Scenario 109. Lambda proportional to estimated phi,
   lambda = clip(1 + k*phi-hat, 0.25, 1) with
   k = 1.875/0.9375, window 30/60, plus EWMA-smoothed
   lambda, against lambda=1, the T95 binary rule and
   an oracle, over 2,000 seeded synthetic 90-day AR(1)
   paths per regime (sigma 3.5%/day, 90-day warm-up;
   phi fixed at -0.4/-0.1/0/+0.1/+0.4 and day-45 sign
   flips). When phi is negative the continuous rule
   never reaches the corner: at phi=-0.4 it captures
   86.3% of the oracle gain (US$ 89,310.91, mean
   lambda 0.37) against the binary rule's 99.5%, and
   at phi=-0.1 only 33.9% (US$ 86,132.78) against
   76.5% — the binary rule survives small phi. When
   phi >= 0 it fixes the dose: mean lambda 0.85 at
   phi=0 and 0.93 at phi=+0.1, against 0.57/0.72 for
   the binary rule sitting in the corner from
   estimator bias. On flips each wins one direction
   (continuous 62.4% vs 53.5% flipping to momentum;
   binary 76.0% vs 62.7% flipping to mean reversion);
   EWMA-smoothing lambda is pure lag (18.3%/40.0%).
   Verdict: binary vs continuous is which error the
   product declares — full dose with corner false
   positives, or proportional dose that never pays
   the whole premium; M9 either way. Decide with
   T26, T36, T90-T95 and the section-10 package.
   Full analysis in `teses-radicais/T96_lambda-continuo.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 96).

110. T97 short-ramp lambda (tese radical T97,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t97_lambda_rampa.py`
   / `results_t97_lambda_rampa.csv` and printed as
   Scenario 110. Short ramps of width 0.10/0.15/0.20
   (lambda=0.25 already at phi-hat <= -width, 1 at
   phi-hat >= 0, window 30) and a pure -0.15 step,
   against lambda=1, the T95 binary rule, the T96
   linear rule and an oracle, over 2,000 seeded
   synthetic 90-day AR(1) paths per regime (sigma
   3.5%/day, 90-day warm-up; phi fixed at
   -0.4/-0.1/0/+0.1/+0.4 and day-45 sign flips).
   Width 0.10 recovers the capture: 97.5% of the
   oracle gain at phi=-0.4 (US$ 90,548.04) and 63.7%
   at phi=-0.1, against 99.1%/69.8% for the binary
   rule and 78.7%/33.4% for the linear rule; wider
   ramps dilute monotonically. When phi >= 0 the dose
   sits in the middle (mean lambda 0.65 at phi=0,
   0.79 at phi=+0.1, between binary 0.55/0.72 and
   linear 0.84/0.93), and flips are the most balanced
   (66.8%/66.0%). The pure -0.15 step has the cleanest
   dose (0.82/0.94) and best momentum-flip exit
   (81.5%) but captures only 32.1% at phi=-0.1.
   Verdict: ramp 0.10 is the family's most defensible
   compromise if adaptive lambda ships — walking the
   T96 frontier, not breaking it; M9 either way.
   Decide with T26, T36, T90-T96 and the section-10
   package. Full analysis in
   `teses-radicais/T97_lambda-rampa.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 97).

111. T98 fine ramp and window 60 (tese radical T98,
   added 2026-12-13): not computed by `simulate.py` —
   cross-referenced from `sim_t98_rampa_janela.py`
   / `results_t98_rampa_janela.csv` and printed as
   Scenario 111. Closes T97's two caveats: fine widths
   0.05/0.075 (window 30) and ramp 0.10/0.15 at
   window 60, against lambda=1, binary window 30/60
   and an oracle, over 2,000 seeded synthetic 90-day
   AR(1) paths per regime (sigma 3.5%/day, 90-day
   warm-up; phi fixed at -0.4/-0.1/0/+0.1/+0.4 and
   day-45 sign flips). Fine widths buy ~1 point of
   capture at phi=-0.4 (96.1% at 0.05 vs 94.9% at
   0.10; binary 97.2%) and nothing clear at phi=-0.1,
   at a dose cost when phi >= 0. Window 60 dominates
   with stable phi (ramp 0.10 captures 100.0% at
   phi=-0.4, median lambda 0.94 at phi=+0.1; binary
   W60 captures 87.2% at phi=-0.1) but collapses on
   regime flips (-2.3%/32.6% capture vs 46.5%/68.7%
   for window 30). Verdict: width 0.10 stands;
   window length is a bet on the regime flip rate
   M9 must measure, window 30 the prudent default.
   Decide with T26, T36, T90-T97 and the section-10
   package. Full analysis in
   `teses-radicais/T98_rampa-fina-janela60.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 98).

112. T99 dual window and frequent flips (tese radical
   T99, added 2026-12-13): not computed by
   `simulate.py` — cross-referenced from
   `sim_t99_janela_dupla.py` /
   `results_t99_janela_dupla.csv` and printed as
   Scenario 112. Closes T98's caveat (single day-45
   flip, intermediate flip rates unmeasured): dual
   window = ramp 0.10 on phi-hat60, switching to
   phi-hat30 when signs disagree, plus flips every
   30/15 days, over 2,000 seeded synthetic 90-day
   AR(1) paths per regime. Dual recovers most of
   window 60's flip loss (54.3%/54.3% capture vs
   61.5%/56.4% window 30, 11.9%/34.7% window 60),
   is best at 30-day flips (44.8%), and everything
   collapses at 15-day flips (dual 8.1%, W30 9.8%,
   W60 -0.6%). Stable phi=-0.4 capture 98.7%; dose
   at phi=+0.1 back near window 30. Verdict: dual
   is the family reference if flips are 30d+; at
   15d the answer is lambda=1. Decide with T26,
   T36, T90-T98 and the section-10 package. Full
   analysis in `teses-radicais/T99_janela-dupla.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 99).

113. T100 random (Markov) regime switching (tese
   radical T100, added 2026-12-13): not computed by
   `simulate.py` — cross-referenced from
   `sim_t100_troca_markov.py` /
   `results_t100_troca_markov.csv` and printed as
   Scenario 113. Closes T99's caveat (deterministic
   periodic flips are not a random process): phi in
   {-0.4, +0.4} flips with daily probability 1/D,
   mean duration D in {15, 30, 60, 120} days, over
   2,000 seeded synthetic 90-day AR(1) paths per D.
   The 15-day collapse was the clock, not the rate:
   at D=15 random, ramp-30 captures 32.9% and dual
   26.8% of the oracle gain (vs 9.8%/8.1%
   deterministic). Dual never beats plain ramp-30
   (ties at D=30/120, loses at D=15/60); window 60
   loses everywhere. Verdict: ramp 0.10 window 30
   is the family reference again; the M9 must
   measure the duration distribution, not just the
   mean flip rate. Decide with T26, T36, T90-T99
   and the section-10 package. Full analysis in
   `teses-radicais/T100_troca-markov.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 100).

114. T101 asymmetric regime durations (tese
   radical T101, added 2026-12-13): not computed by
   `simulate.py` — cross-referenced from
   `sim_t101_duracoes_assimetricas.py` /
   `results_t101_duracoes_assimetricas.csv` and
   printed as Scenario 114. Closes T100's caveat
   (symmetric Markov): mean durations (D-, D+) for
   phi=-0.4/+0.4 in {(15,15), (15,60), (60,15),
   (30,90), (90,30)} days, over 2,000 seeded
   synthetic 90-day AR(1) paths per pair. Which
   regime is long decides, not the mean: ramp-30
   captures 3.8% of the oracle gain at (15,60) vs
   85.4% at (60,15), and 37.0% at (30,90) vs 87.6%
   at (90,30); the oracle prize itself is US$ 868.37
   at (15,60) vs US$ 4,028.74 at (60,15), and the
   ramp beats lambda=1 on only 25.6% of paths at
   (15,60). The dual window revives under asymmetry
   (19.0% and 91.3% on the sum-75 pairs). Verdict:
   the M9 must measure the (D-, D+) pair; short rare
   reversal leaves lambda=1 as the answer for lack
   of prize. Decide with T26, T36, T90-T100 and the
   section-10 package. Full analysis in
   `teses-radicais/T101_duracoes-assimetricas.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 101).

115. T102 duration-distribution shape (tese
   radical T102, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t102_forma_duracao.py` /
   `results_t102_forma_duracao.csv` and printed as
   Scenario 115. Closes T101's caveat (geometric
   durations, no minimum): five shapes at the same
   30-day mean in both regimes (geometric, minimum
   15, minimum 25, fixed 30, 5/55-day mixture),
   over 2,000 seeded synthetic 90-day AR(1) paths
   per shape. Regularity blinds the estimator:
   ramp-30 captures 45.6% of the oracle gain under
   geometric durations and 50.6% under the mixture,
   but 5.1% (minimum 15), -3.2% (minimum 25) and
   -17.5% (fixed, beats lambda=1 on only 41.2% of
   paths); the oracle prize stays US$ 2,251.20-
   2,521.36 in every shape. Capture follows the
   share of days in regimes longer than the window
   (91.7% mixture, 72.3% geometric, 54.6%, 40.2%,
   0% fixed). Verdict: the M9 must measure the
   duration distribution, not just the mean pair.
   Decide with T26, T36, T90-T101 and the
   section-10 package. Full analysis in
   `teses-radicais/T102_forma-duracao.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 102).

116. T103 short window under regular durations
   (tese radical T103, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t103_janela_curta.py` /
   `results_t103_janela_curta.csv` and printed as
   Scenario 116. Closes T102's caveat (shorter
   window under regular durations unmeasured):
   ramp 0.10 at windows 10/15/20/30 under GEOM,
   MIN25 and FIXO shapes (same 30-day mean), over
   2,000 seeded synthetic 90-day AR(1) paths per
   shape. Shortening rescues capture
   monotonically: FIXO -4.9% (window 30) to 55.2%
   (window 10, beats lambda=1 on 73.8% of paths
   vs 42.2%), MIN25 -11.9% to 36.4%, GEOM 48.4%
   to 63.1%. The cost is dose (mean lambda
   0.57-0.58 at window 10 vs 0.62-0.63 at 30), not
   turnover. Verdict: match the window to the
   duration distribution the M9 measures; the
   blindness was the window's. Decide with T26,
   T36, T90-T102 and the section-10 package. Full
   analysis in `teses-radicais/T103_janela-curta.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 103).

117. T104 minimum window and wide ramp
   (tese radical T104, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t104_janela_minima.py` /
   `results_t104_janela_minima.csv` and printed as
   Scenario 117. Closes T103's caveat (window
   below 10 and wider ramp at short windows
   unmeasured): windows 5/7/10 crossed with ramp
   widths 0.10/0.20/0.30 under GEOM, MIN25 and
   FIXO shapes (same 30-day mean), over 2,000
   seeded synthetic 90-day AR(1) paths per shape.
   Window 5 loses in all shapes (capture at width
   0.10: 42.2% GEOM, 29.9% MIN25, 31.5% FIXO, mean
   lambda 0.50); widening the ramp helps window 5
   (up to 48.9%/34.4%/38.0%) but never reaches
   windows 7-10. The optimum is interior: W7L20
   on GEOM (58.7%), W10L10 on MIN25 (49.3%),
   W10L30 on FIXO (52.0%), neighbouring cells
   within sampling noise; wider ramps raise
   turnover monotonically and are dose, not a
   window fix. Decide with T26, T36, T90-T103 and
   the section-10 package. Full analysis in
   `teses-radicais/T104_janela-minima-rampa-larga.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 104).

118. T105 turnover cost priced
   (tese radical T105, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t105_custo_giro.py` /
   `results_t105_custo_giro.csv` and printed as
   Scenario 118. Closes T104's gross-NAV caveat:
   cost 0/2.5/5/10 bps on |trade| of each daily
   rebalance for L1, oracle and
   W5L10/W7L10/W7L20/W10L10/W10L30 under GEOM,
   MIN25 and FIXO shapes (same 30-day mean), over
   2,000 seeded synthetic 90-day AR(1) paths per
   shape. Cost is a relative ally of adaptive
   lambda: L1 turns over US$ 436,653-440,379
   median vs US$ 258,101-304,073 adaptive, so at
   10 bps L1 drag is US$ 420.93-423.30 vs
   US$ 243.92-294.42 adaptive and net capture
   rises with cost in every cell (W10L10
   64.9%/47.8%/41.0% at zero to 68.8%/52.8%/44.7%
   at 10 bps). Ranking unchanged at every cost;
   window 5 still worst. In absolute terms every
   NAV falls — capture rises because the L1
   reference falls more. Decide with T26, T36,
   T90-T104 and the section-10 package. Full
   analysis in `teses-radicais/T105_custo-do-giro.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 105).

119. T106 fixed cost per call (keeper/gas)
   (tese radical T106, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t106_custo_fixo.py` /
   `results_t106_custo_fixo.csv` and printed as
   Scenario 119. Closes T105's fixed-cost caveat:
   fixed US$ 0/0.5/2/10/50 per rebalance call for
   daily L1, oracle and W10L10 plus band variants
   (only call when |target trade| >= 1% or 3% of
   NAV) under GEOM, MIN25 and FIXO shapes (same
   30-day mean), over 2,000 seeded synthetic 90-day
   AR(1) paths per shape. The daily fixed cost is a
   neutral tax: every daily policy pays 90 calls,
   drag at F=10 is US$ 882.95-902.19 for all, and
   W10L10 capture barely moves from F=0 to F=10
   (69.8% to 70.5% GEOM, 49.4% to 50.7% MIN25,
   54.8% to 53.8% FIXO) — it does not invert the
   sign against adaptive lambda. A 3% band cuts
   W10L10 to 38 calls per quarter at no median NAV
   cost already at F=0, and at F=50 even L1B3 beats
   daily W10L10 on all three shapes; capture above
   100% at F=50 measures the daily-oracle ruler,
   not the rule. Fixed cost is a vault-scale
   question. Decide with T26, T36, T90-T105 and the
   section-10 package. Full analysis in
   `teses-radicais/T106_custo-fixo-chamada.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 106).

120. T107 combined fixed+linear cost, banded oracle
   (tese radical T107, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t107_custo_combinado.py` /
   `results_t107_custo_combinado.csv` and printed as
   Scenario 120. Closes T106's two remaining
   caveats: fixed US$ 0/10/50 per call crossed with
   linear 0/5/10 bps on |trade| for daily L1, L1B3,
   daily W10L10, W10L10B3 and a banded oracle
   (ORAB3) under GEOM, MIN25 and FIXO shapes (same
   30-day mean), over 2,000 seeded synthetic 90-day
   AR(1) paths per shape. The costs simply add —
   interaction median is -US$ 2.17 to -US$ 10.52 at
   F=50, c=10 bps against combined drag of
   US$ 2,076.28-4,859.88 — so pricing one at a time
   (T105/T106) distorted nothing. With ORAB3 as the
   ruler, W10L10B3 capture stays below 100% across
   the grid and rises with cost (78.9%/46.9%/56.6%
   at zero cost to 94.5%/79.9%/76.8% at F=50,
   c=10 bps); at that extreme the band cuts median
   drag to US$ 2,076.28-2,106.17 against
   US$ 4,823.32-4,859.88 for daily L1. Decide with
   T26, T36, T90-T106 and the section-10 package.
   Full analysis in
   `teses-radicais/T107_custo-combinado-oraculo-banda.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 107).

121. T108 band on delta deviation vs on trade
   (tese radical T108, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t108_banda_delta.py` /
   `results_t108_banda_delta.csv` and printed as
   Scenario 121. Tests the T106/T107 band definition:
   |target trade| = lambda x |delta deviation|, so
   at lambda = 0.25 the 3% trade band only calls at
   12% deviation. W10L10 and the oracle under BT3
   (3% on trade) versus BD3/BD6/BD12 (3%/6%/12% on
   pre-call deviation |delta_pre + NAV| / NAV), at
   F US$ 0/10/50 per call crossed with c 0/10 bps,
   over 2,000 seeded synthetic 90-day AR(1) paths
   per shape (GEOM/MIN25/FIXO, same 30-day mean).
   BD3 calls 63 times against BT3's 38, carries
   2.92-2.99% mean deviation against 3.95-4.00%,
   and loses NAV once calls cost anything (drag at
   F=50, c=10 bps US$ 3,315.39-3,363.27 against
   US$ 2,038.16-2,097.66); BD6 matches the call
   count (42) without gaining; BD12 (20 calls) has
   the highest W10L10 NAV at high F
   (US$ 84,669.47/85,717.36/86,476.72) at 5.65-5.67%
   mean carried deviation. No daily band caps the
   peak: median max pre-call deviation is 19.2-26.4%
   under every policy, daily L1 included. Keep the
   band on |target trade|; width trades delta
   fidelity against call cost at the real F (M4).
   Decide with T26, T36, T90-T107 and the section-10
   package. Full analysis in
   `teses-radicais/T108_banda-delta.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 108).

122. T109 volatility-correlated gas
   (tese radical T109, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t109_gas_correlacionado.py` /
   `results_t109_gas_correlacionado.csv` and printed
   as Scenario 122. Closes the T106-T108 caveat:
   same mean call cost Fbar allocated as CONST,
   LIN (F proportional to |r|) or QUAD (F
   proportional to r^2), for L1/W10L10 daily,
   W10L10 under BT3/BD3/BD12 and the BT3 oracle,
   at Fbar US$ 10/50 crossed with c 0/10 bps, over
   2,000 seeded synthetic 90-day AR(1) paths per
   shape (GEOM/MIN25/FIXO, same 30-day mean). The
   correlation is a selective tax on the band: mean
   F paid per call is 0.98-1.00x Fbar for daily
   policies, 1.34-1.35x (LIN) and 1.50-1.51x
   (QUAD) under BT3, up to 1.94-1.98x under
   BD12/QUAD; BT3 drag at Fbar=50, c=10 bps rises
   from US$ 2,079.53-2,100.04 (CONST) to
   US$ 2,713.92-2,748.93 (LIN) and
   US$ 2,994.97-3,028.32 (QUAD), from ~42% to
   ~56%/~63% of the daily L1 drag. The T108 ranking
   (BD12 > BT3 > BD3 > daily) never inverts; quote
   F conditional on call days at M4, not the
   calendar mean. Decide with T26, T36, T90-T108
   and the section-10 package. Full analysis in
   `teses-radicais/T109_gas-correlacionado.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 109).

123. T110 waiting for gas to fall
   (tese radical T110, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t110_espera_gas.py` /
   `results_t110_espera_gas.csv` and printed
   as Scenario 123. Closes the T109 caveat:
   BT3/BD12 bands with a patient keeper that
   defers a triggered call up to 1-2 days when
   the day's F exceeds 1.5x Fbar (hard cap at
   20% NAV deviation), under LIN/QUAD correlated
   gas at Fbar US$ 10/50 crossed with c 0/10 bps,
   over 2,000 seeded synthetic 90-day AR(1) paths
   per shape (GEOM/MIN25/FIXO, same 30-day mean).
   Waiting erases the T109 selection premium:
   BT3 mean F per call falls from 1.34-1.35x
   (LIN) and 1.49-1.51x (QUAD) Fbar to
   1.00-1.01x and 0.89-0.91x, calls drop from
   38-39 to 31-32, carried deviation rises from
   ~4.0% to ~5.2%. It pays only at high Fbar:
   at Fbar=50, c=10 bps BT3E1 median NAV beats
   BT3 by US$ 323.07-513.70 (LIN) and
   US$ 688.07-940.72 (QUAD), but at Fbar=10 it
   loses in every cell (-US$ 57.55 to
   -US$ 478.94); breakeven Fbar ~US$ 14-32 at
   this NAV scale by linear interpolation. The
   second waiting day never pays. Decide with
   T26, T36, T90-T109 and the section-10
   package. Full analysis in
   `teses-radicais/T110_espera-gas.md`; decision
   summary in `DECISOES_TESES_1_4_7.md`
   (Tese 110).

124. T111 waiting threshold and cap grid
   (tese radical T111, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t111_limiar_teto_espera.py` /
   `results_t111_limiar_teto_espera.csv` and
   printed as Scenario 124. Sweeps the pair the
   T110 left arbitrary: BT3E1 (1-day patient
   keeper) with deferral threshold
   {1.0, 1.25, 1.5, 2.0, 3.0}x Fbar crossed with
   deviation cap {10%, 20%, 30%} of NAV, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps, over 2,000 seeded synthetic
   90-day AR(1) paths per shape (GEOM/MIN25/FIXO,
   same 30-day mean). The optimum sits at the low
   edge of the threshold: at Fbar=50 the best of
   the 15 cells is threshold 1.0x in all six
   mode x shape combinations (cap 30% in four,
   20% in two); 1.0x/20% beats BT3 by
   US$ 494.86-811.58 of median NAV, while the
   T110 pair (1.5x/20%) gains only
   US$ 115.26-241.64 under LIN. A 10% cap is an
   off switch (2-3 deferrals, gain -US$ 59.14 to
   +US$ 175.92); threshold 3.0x disables waiting
   under LIN (~zero) but not QUAD
   (+US$ 292.33-450.89). No pair rescues low
   Fbar: at Fbar=10 only 3 of 90 cells beat BT3,
   none by over US$ 100. Decide with T26, T36,
   T90-T110 and the section-10 package. Full
   analysis in `teses-radicais/T111_limiar-teto-espera.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 111).

125. T112 waiting threshold below 1.0x
   (tese radical T112, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t112_limiar_baixo_espera.py` /
   `results_t112_limiar_baixo_espera.csv` and
   printed as Scenario 125. Sweeps below the edge
   where the T111 optimum sat: BT3E1 (1-day patient
   keeper) with deferral threshold
   {0, 0.5, 0.75, 1.0, 1.25}x Fbar crossed with
   deviation cap {20%, 30%, 40%} of NAV, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps, over 2,000 seeded synthetic
   90-day AR(1) paths per shape (GEOM/MIN25/FIXO,
   same 30-day mean). The optimum keeps sliding:
   at Fbar=50 the best of the 15 cells is threshold
   0 (always defer one day) in four of six
   mode x shape combinations, 0.5x in one, 0.75x in
   one; 0/30% beats BT3 by US$ 705.46-1,307.89
   (LIN) and US$ 1,028.95-1,388.96 (QUAD) of median
   NAV. But it is no longer gas timing: threshold 0
   pays 0.94-1.22x Fbar per call (more than
   threshold 1.0x) and wins by calling 19-20 times
   vs 38-39 for BT3 — a slower reset cadence, at
   carried deviation 6.1-6.6% of NAV and a lower
   fraction of paths beating L1. Cap 30% suffices;
   40% is noise. At Fbar=10 zero of 90 cells beat
   BT3 (best -US$ 128.97). Compare threshold 0/30%
   against a wide band without waiting at matched
   call count before adopting the patient keeper.
   Decide with T26, T36, T90-T111 and the section-10
   package. Full analysis in
   `teses-radicais/T112_limiar-baixo-espera.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 112).

126. T113 wide band without waiting, matched calls
   (tese radical T113, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t113_banda_larga_casada.py` /
   `results_t113_banda_larga_casada.csv` and
   printed as Scenario 126. The comparison T112
   asked for: threshold 0/cap 30% patient keeper
   (20 calls in 90 days) against no-wait rules at
   matched call count — wide trade bands
   BT4.5/BT6/BT9, wide delta bands BD9/BD12/BD18
   and fixed calendar cadences CAD2/CAD3/
   CAD2LIVRE — under LIN/QUAD correlated gas at
   Fbar US$ 10/50, c = 10 bps, over 2,000 seeded
   synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). At
   Fbar=50 BT6 (21 calls) ties threshold 0 (3 of
   6 mode x shape wins, -US$ 463.37 to
   +US$ 455.78 of median NAV) with lower carried
   deviation (5.8-6.0% vs 6.4-6.6% of NAV), a
   higher fraction beating L1 (83.5-90.9% vs
   80.2-88.7%) and no real-time gas quote, paying
   1.52-1.84x Fbar per call vs 0.97-1.01x; part
   of the gain is lambda dose (higher gross NAV),
   not cost saving. BT9 (14 calls, deviation
   7.1-7.3%) beats threshold 0 in 5 of 6. BD12 at
   exactly 20 calls loses in 5 of 6, CAD2 in 4 of
   6. At Fbar=10 the wide trade bands beat BT3 in
   all 6 combinations (+US$ 149.02 to
   +US$ 475.38) while waiting loses in all 6 —
   the 3% width itself is in question. Band width
   becomes the main axis (BT6-BT9, matched to the
   M4 F and the deviation cap in the promise);
   waiting is an optional refinement. Decide with
   T26, T36, T90-T112 and the section-10 package.
   Full analysis in
   `teses-radicais/T113_banda-larga-casada.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 113).

127. T114 extreme width and wide band with waiting
   (tese radical T114, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t114_largura_extrema_espera.py` /
   `results_t114_largura_extrema_espera.csv` and
   printed as Scenario 127. Closes T113's two open
   edges: BT12/BT15/BT18 beyond BT9, wide band
   plus 1-day waiting (1.0x/20% and 0/30%), and
   the maximum carried deviation of each width,
   under LIN/QUAD correlated gas at Fbar
   US$ 10/50, c = 10 bps, over 2,000 seeded
   synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). Gross NAV
   peaks inside the grid at BT9-BT12 and net NAV
   at Fbar=10 peaks there too (+US$ 522.04 to
   +US$ 749.79 over BT3), but at Fbar=50 net NAV
   still rises to the BT18 edge (+US$ 1,853.50 to
   +US$ 2,586.36 over BT3, 6 calls) — at high F
   only the promise limits width: median maximum
   carried deviation is 16.0-16.4% of NAV for BT3
   (p90 23.0-23.4%), 23.2-23.3% for BT6,
   30.5-31.3% for BT9, 32.3-33.3% for BT12 and
   34.4-35.4% for BT18 (p90 61.7-64.3%), and the
   fraction beating L1 falls as width grows.
   Waiting on a wide band does not pay: at
   Fbar=10 it loses to the same band without
   waiting in all 30 cells, at Fbar=50 the 1.0x
   threshold wins only 5 of 18, and threshold 0
   on BT6 (12 calls) is just another cadence that
   loses to no-wait BT9. Candidate stays BT6-BT9
   matched to the M4 F; waiting leaves the
   candidate design. Decide with T26, T36,
   T90-T113 and the section-10 package. Full
   analysis in
   `teses-radicais/T114_largura-extrema-espera.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 114).

128. T115 wide band with a deviation cap (OR trigger)
   (tese radical T115, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t115_banda_teto_desvio.py` /
   `results_t115_banda_teto_desvio.csv` and
   printed as Scenario 128. Prices the promise
   T114 left open: BT6/BT9/BT12 plus a pre-call
   deviation cap of 15/20/25/30% of NAV as an OR
   trigger (the trade band alone needs deviation
   >= band/lambda — BT9 at lambda=0.25 only calls
   at 36% deviation), under LIN/QUAD correlated
   gas at Fbar US$ 10/50, c = 10 bps, over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The cap
   delivers: BT9 median maximum carried deviation
   falls from 30.6-31.0% of NAV (p90 35.9-36.7%)
   to 19.9% (p90 27.4-28.1%) with a 20% cap,
   calling 16-17x vs 14x and costing US$ 84.33 to
   US$ 252.20 of median NAV at Fbar=10 and
   US$ 214.34 to US$ 521.16 at Fbar=50, while the
   fraction beating L1 rises with the cap. At
   Fbar=50 BT12D20 (13 calls, 19.9% max deviation)
   dominates BT6 (21 calls, 23.2%) on NAV, calls
   and deviation in all 6 mode x shape cells
   (+US$ 80.05 to +US$ 412.02); at Fbar=10 the
   sign flips in 5 of 6. Caps at or above
   band/0.25 never bind (BT6D25/BT6D30 identical
   to BT6). Candidate becomes a (band, cap) pair
   matched to the M4 F and the promised deviation.
   Decide with T26, T36, T90-T114 and the
   section-10 package. Full analysis in
   `teses-radicais/T115_banda-teto-desvio.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 115).

129. T116 full reset on the cap trigger (tese
   radical T116, added 2026-12-14): not computed
   by `simulate.py` — cross-referenced from
   `sim_t116_reset_teto.py` /
   `results_t116_reset_teto.csv` and printed as
   Scenario 129. Closes T115's caveat: the T115
   (band, cap) pairs with a full reset (lambda=1)
   only when the deviation cap triggers, band-only
   calls staying partial, under LIN/QUAD
   correlated gas at Fbar US$ 10/50, c = 10 bps,
   over 2,000 seeded synthetic 90-day AR(1) paths
   per shape (GEOM/MIN25/FIXO, same 30-day mean).
   The reset delivers the cap at p90, not at the
   median: maximum carried deviation p90 falls to
   just under the nominal cap in every pair (D15
   24.8-25.8% -> 14.9% of NAV, D20 27.3-28.1% ->
   19.8%, D25 30.0-30.9% -> 24.7%) while the
   median barely moves at D20/D25 (19.9% ->
   18.8-18.9%); calls fall 1-3, turnover rises
   US$ 12.6k-38.0k, median NAV vs the partial
   pair is ambiguous (-US$ 859.43 to +US$ 370.67)
   and the fraction beating L1 rises in all 72
   cells. BT12D20R loses to plain BT6 at Fbar=10
   in all 6 cells. Candidate gains a third axis
   (band, cap, reset?). Decide with T26, T36,
   T90-T115 and the section-10 package. Full
   analysis in `teses-radicais/T116_reset-total-teto.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 116).

130. T117 reinforced partial reset on the cap
   (tese radical T117, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t117_reset_parcial_teto.py` /
   `results_t117_reset_parcial_teto.csv` and
   printed as Scenario 130. Closes T116's caveat:
   lambda floors {0.50; 0.75; 0.90} on the cap
   trigger (trade = max(ramp lambda, floor) x
   deviation) in the BT9D15/BT9D20/BT12D20 pairs,
   against the partial pair and the full reset,
   under LIN/QUAD correlated gas at Fbar
   US$ 10/50, c = 10 bps, over 2,000 seeded
   synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The 0.50
   floor already delivers the cap at p90 (D15
   24.2-25.6% -> 15.0-15.2% of NAV vs 14.9% for
   the full reset; D20 26.2-28.1% -> 19.9% vs
   19.8%) with US$ 16.5k-29.5k less turnover than
   the reset; the 0.75 floor ties the reset on
   fraction beating L1 (36/36 cells per floor vs
   the partial pair) with US$ 9.5k-21.1k less
   turnover; median NAV is ambiguous for every
   variant. The third axis is dose, not binary:
   (band, cap, lambda floor). Also fixes the
   T116/T117 CSV key collision (hit-count rows
   renamed R -> H, unique-key assert, both CSVs
   regenerated, no T116 number changes). Decide
   with T26, T36, T90-T116 and the section-10
   package. Full analysis in
   `teses-radicais/T117_reset-parcial-teto.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 117).

131. T118 low and adaptive lambda floor on the cap
   (tese radical T118, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t118_piso_baixo_adaptativo.py` /
   `results_t118_piso_baixo_adaptativo.csv` and
   printed as Scenario 131. Closes T117's caveat:
   fixed floors Q25/Q35 against the Q50 anchor
   and adaptive floors A50/A75 (lambda sized to
   leave the post-decision deviation at 50%/75%
   of the nominal cap) in the BT9D15/BT9D20/
   BT12D20 pairs, under LIN/QUAD correlated gas
   at Fbar US$ 10/50, c = 10 bps, over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). Q25 is
   exactly the partial pair (the W10L10 ramp
   minimum is already 0.25, so the floor never
   binds; zero difference in all 36 cells); Q35
   does not deliver the p90 cap (D20 21.9-22.9%
   of NAV vs 19.9% for Q50), so the fixed-floor
   threshold sits between 0.35 and 0.50; the
   adaptive A75 delivers the same p90 as Q50
   (D15 14.9%, D20 19.9%) with US$ 2.3k-4.4k
   less turnover, at ~1 point of fraction
   beating L1, and A50 beats Q50 on that
   fraction in 34 of 36 cells with US$ 0.2k-3.4k
   more turnover and a bounded residual even on
   a +20% jump (where Q50 leaves 25.6% and
   re-triggers next day); median NAV is
   ambiguous for every variant. Decide with T26,
   T36, T90-T117 and the section-10 package. Full
   analysis in
   `teses-radicais/T118_piso-baixo-adaptativo.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 118).

132. T119 fine adaptive residual on the cap
   (tese radical T119, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t119_residuo_adaptativo_fino.py` /
   `results_t119_residuo_adaptativo_fino.csv` and
   printed as Scenario 132. Closes T118's caveat:
   adaptive residuals A60/A85/A90/A100 against the
   A50/A75 anchors, the Q50 fixed floor and the
   partial pair, in the BT9D15/BT9D20/BT12D20
   pairs, under LIN/QUAD correlated gas at Fbar
   US$ 10/50, c = 10 bps, over 2,000 seeded
   synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). A85/A90
   still deliver the p90 cap (D15 14.9%, D20
   19.9% of NAV, same as Q50) with US$ 0.7k-3.3k
   less turnover than A75, at 0-1 extra call and
   ~1 point of fraction beating L1; A100, which
   targets a residual equal to the cap, leaks it
   (p90 D15 15.1-15.6%, D20 20.1-20.5%) because
   the day's fixed cost pushes the post-decision
   deviation above the cap and re-triggers; A60
   beats A75 on fraction beating L1 in 35 of 36
   cells for US$ 2.3k-5.4k more turnover; median
   NAV is ambiguous. Decide with T26, T36,
   T90-T118 and the section-10 package. Full
   analysis in
   `teses-radicais/T119_residuo-adaptativo-fino.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 119).

133. T120 reinforcement also on the band
   (tese radical T120, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t120_reforco_banda.py` /
   `results_t120_reforco_banda.csv` and
   printed as Scenario 133. Closes T119's caveat:
   fixed lambda floors Q50B/Q75B/Q90B applied on
   every call (band or cap) against the Q50
   cap-only floor, the A75/A90 cap-only adaptive
   anchors and the partial pair, in the
   BT9D15/BT9D20/BT12D20 pairs, under LIN/QUAD
   correlated gas at Fbar US$ 10/50, c = 10 bps,
   over 2,000 seeded synthetic 90-day AR(1)
   paths per shape (GEOM/MIN25/FIXO, same 30-day
   mean). Q50B is near-redundant (fraction
   beating L1 and median turnover identical to
   Q50 in all 36 cells, median NAV -US$ 47 to
   US$ 0: a band floor q only bites outside the
   cap when band/q < cap, needing q > 0.60 in
   BT9D15/BT12D20); Q75B/Q90B buy fraction
   beating L1 in 36 of 36 cells against A75
   (+0.15 to +3.30 points) and lower mean
   deviation, paying US$ 8.2k-25.6k more
   turnover with 1-2 fewer calls and ambiguous
   median NAV; the p90 cap does not move.
   Decide with T26, T36, T90-T119 and the
   section-10 package. Full analysis in
   `teses-radicais/T120_reforco-na-banda.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 120).

134. T121 band width with reinforcement
   (tese radical T121, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t121_largura_reforco.py` /
   `results_t121_largura_reforco.csv` and
   printed as Scenario 134. Closes T120's caveat:
   pairs BT6D20, BT9D20, BT15D20 and BT18D20,
   each partial, Q50/A75 cap-only and Q75B/Q90B
   every-call floors, under LIN/QUAD correlated
   gas at Fbar US$ 10/50, c = 10 bps, over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The p90
   maximum deviation holds at 19.8-19.9% of NAV
   at every width with cap reinforcement
   (partial: 26.6-28.1%); width trades calls and
   turnover against mean deviation (A75: BT6
   21-22 calls and 5.29%, BT9 16 and 5.96%,
   BT15 10-11 and 7.34%, BT18 9 and 7.98%) and
   the median-NAV ranking inverts with Fbar
   (BT15D20A75 loses to BT9D20A75 at Fbar=10 in
   6 of 6 cells, wins at Fbar=50 in 6 of 6; BT6
   the reverse). Q75B beats A75 on fraction
   beating L1 in 48 of 48 cells for US$ 8.2k-
   12.2k more turnover but does not rescue
   wide-band reliability; at BT15/BT18 the floor
   never bites outside the cap (q <= band/cap).
   Decide with T26, T36, T90-T120 and the
   section-10 package. Full analysis in
   `teses-radicais/T121_largura-com-reforco.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 121).

135. T122 cap != 20% at extreme widths
   (tese radical T122, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t122_teto_extremos.py` /
   `results_t122_teto_extremos.csv` and
   printed as Scenario 135. Closes T121's caveat:
   pairs BT6D15, BT6D25, BT9D20, BT15D15,
   BT15D25 and BT18D25, each partial, A75
   cap-only and Q75B every-call floor, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps, over 2,000 seeded synthetic
   90-day AR(1) paths per shape (GEOM/MIN25/
   FIXO, same 30-day mean). The p90 maximum
   deviation follows the cap (14.9-15.0% of NAV
   at D15, 19.8-19.9% at BT9D20, 23.7-24.8% at
   D25 with A75); a tight cap does not rescue
   the wide band (BT15D15A75 loses to
   BT9D20A75 on median NAV in 11 of 12 cells
   and on fraction beating L1 in all, with
   higher mean deviation) and a loose cap on a
   wide band (BT15D25/BT18D25) only wins median
   NAV at Fbar=50 in 6 of 6 cells, paying p90
   24.8%, mean deviation 7.9-8.9% and lower
   fraction beating L1. Decide with T26, T36,
   T90-T121 and the section-10 package. Full
   analysis in `teses-radicais/T122_teto-extremos.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 122).

136. T123 adaptive residual also on the band
   (tese radical T123, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t123_residuo_banda.py` /
   `results_t123_residuo_banda.csv` and
   printed as Scenario 136. Closes T122's caveat:
   pairs BT6D20, BT9D20 and BT15D20, each
   partial, A75 cap-only, Q75B every-call floor
   and A50B/A75B/A100B (post-decision residual
   target of 50%/75%/100% of the band on every
   call, A75 kept on the cap), under LIN/QUAD
   correlated gas at Fbar US$ 10/50, c = 10 bps,
   over 2,000 seeded synthetic 90-day AR(1)
   paths per shape (GEOM/MIN25/FIXO, same
   30-day mean). At BT9 the A75B ties the Q75B
   on median NAV (-US$ 132 to +US$ 121, wins 7
   of 12 cells) with US$ 0.4-1.6k less turnover,
   same 15 calls and slightly worse fraction
   beating L1; A50B wins fraction beating in
   10 of 12 but loses median NAV in all 12;
   A100B buys most of the reliability gain
   cheaply; BT15D20A100B is exactly the A75
   (target 15% of NAV = cap target). Decide
   with T26, T36, T90-T122 and the section-10
   package. Full analysis in
   `teses-radicais/T123_residuo-na-banda.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 123).

137. T124 absolute residual target, decoupled
   from the band (tese radical T124, added
   2026-12-14): not computed by `simulate.py` —
   cross-referenced from
   `sim_t124_residuo_absoluto.py` /
   `results_t124_residuo_absoluto.csv` and
   printed as Scenario 137. Closes T123's caveat:
   pairs BT6D20, BT9D20 and BT15D20, each
   partial, A75 cap-only, Q75B every-call floor,
   A75B band-fraction residual and U45/U675/U90
   (absolute post-decision residual target of
   4.5%/6.75%/9.0% of NAV on every call, A75 kept
   on the cap), under LIN/QUAD correlated gas at
   Fbar US$ 10/50, c = 10 bps, over 2,000 seeded
   synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean).
   Identities exact: BT6D20U45 = BT6D20A75B and
   BT9D20U675 = BT9D20A75B. At BT15 the U675
   rescues the dose (fraction beating L1 wins
   11 of 12 vs A75B, mean deviation 0.27-0.31
   point lower, US$ 4.5-6.8k more turnover) but
   not the band (still loses to BT9D20U675 on
   fraction beating in all 12 cells — trigger
   frequency rules); at BT6 the U675 cheapens
   the overdose (median NAV wins 11 of 12 vs
   A75B, US$ 2.1-3.0k less turnover, reliability
   slightly worse). Decide with T26, T36,
   T90-T123 and the section-10 package. Full
   analysis in `teses-radicais/T124_residuo-absoluto.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 124).

138. T125 absolute residual target on the cap
   only, and tiered (tese radical T125, added
   2026-12-14): not computed by `simulate.py` —
   cross-referenced from
   `sim_t125_residuo_absoluto_teto.py` /
   `results_t125_residuo_absoluto_teto.csv` and
   printed as Scenario 138. Closes T124's caveat:
   pairs BT6D20, BT9D20 and BT15D20, each
   partial, A75 cap-only, U675 every-call absolute
   target, UT675/UT45 (absolute target of
   6.75%/4.5% of NAV on cap calls only) and
   U90T45 (tiered 9.0% band / 4.5% cap), under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps, over 2,000 seeded synthetic 90-day
   AR(1) paths per shape (GEOM/MIN25/FIXO, same
   30-day mean). The dose only matters on the
   cap: UT675 is exactly U675 at BT15 (all 15
   cells) and within US$ 16.20 of median NAV at
   BT9; the tiered U90T45 collapses onto UT45
   (exact at BT9/BT15). UT45 beats U675 on
   fraction beating L1 in 10-11 of 12 cells per
   width for US$ 1.1-3.8k more turnover. Decide
   with T26, T36, T90-T124 and the section-10
   package. Full analysis in
   `teses-radicais/T125_residuo-absoluto-no-teto.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 125).

139. T126 cap different from 20% with an absolute
   residual target on the cap only (tese radical
   T126, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t126_teto_alvo_absoluto.py` /
   `results_t126_teto_alvo_absoluto.csv` and
   printed as Scenario 139. Closes T125's caveat:
   pairs BT9D15, BT9D20 (anchor), BT9D25, BT6D15
   and BT15D25, each partial, A75 cap-only (target
   75% of the cap) and UT675/UT45 (absolute target
   of 6.75%/4.5% of NAV on cap calls only), under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps, over 2,000 seeded synthetic 90-day
   AR(1) paths per shape (GEOM/MIN25/FIXO, same
   30-day mean). The cap sets the promise ceiling
   (max-deviation p90 14.9%/19.8%/24.6-24.7% of NAV
   at D15/D20/D25, UT675 and A75 alike) and the
   dose sets reliability (UT675 beats A75 on
   fraction beating L1 in 10-12 of 12 cells per
   pair): BT9D15UT675 wins fraction beating L1 in
   all 12 cells vs the anchor but loses median NAV
   in all 12; BT9D25 loses fraction in all 12 and
   even UT45 does not rescue it. Decide with T26,
   T36, T90-T125 and the section-10 package. Full
   analysis in
   `teses-radicais/T126_teto-alvo-absoluto.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 126).

140. T127 proportional cost c off 10 bps (tese
   radical T127, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t127_custo_proporcional.py` /
   `results_t127_custo_proporcional.csv` and
   printed as Scenario 140. Closes T126's caveat:
   pairs BT9D15, BT9D20 (anchor), BT9D25, BT6D15
   and BT15D25 partial and UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, under LIN/QUAD
   correlated gas at Fbar US$ 10/50,
   c in {5, 10, 20, 40} bps, over 2,000 seeded
   synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). No cap/dose
   ranking flips between 5 and 40 bps: D15 wins
   fraction beating L1 (11-12/12 per c) and loses
   median NAV (0-1/12), D25 loses fraction in all
   12 cells at every c even with UT45, and the
   max-deviation p90 is flat in c
   (14.9%/19.8%/24.7% of NAV); c only moves band
   vs daily L1 (anchor's median edge over L1 rises
   US$ 2,630 to US$ 3,474). Decide with T26, T36,
   T90-T126 and the section-10 package. Full
   analysis in
   `teses-radicais/T127_custo-proporcional.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 127).

141. T128 superlinear impact in trade size (tese
   radical T128, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t128_impacto_superlinear.py` /
   `results_t128_impacto_superlinear.csv` and
   printed as Scenario 141. Closes T127's caveat:
   pairs BT9D15, BT9D20 (anchor), BT9D25, BT6D15
   and BT15D25 partial and UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, under LIN/QUAD
   correlated gas at Fbar US$ 10/50, c = 10 bps
   linear plus quadratic impact gamma*trade^2/NAV,
   gamma in {0, 0.01, 0.04, 0.08} (0/10/40/80 extra
   bps on a 10%-of-NAV trade), over 2,000 seeded
   synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The cap
   ranking does not flip and the tight cap improves
   (D15 wins fraction beating L1 11/12 cells at
   gamma=0, 12/12 at gamma>=0.04, loses median
   NAV; D25 loses fraction in all 12 at every
   gamma; max-deviation p90 flat in gamma
   14.9%/19.8%/24.7% of NAV), but strong dose
   erodes: UT45 vs UT675 wins fraction 8/12 cells
   at gamma=0 and only 2/12 at gamma=0.08, median
   NAV 5/12 to 0/12. Decide with T26, T36,
   T90-T127 and the section-10 package. Full
   analysis in
   `teses-radicais/T128_impacto-superlinear.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 128).

142. T129 slicing/TWAP inside the call (tese
   radical T129, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t129_fracionamento_twap.py` /
   `results_t129_fracionamento_twap.csv` and
   printed as Scenario 142. Closes T128's caveat:
   pairs BT9D15, BT9D20 (anchor) and BT9D25 UT675,
   UT45 on BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps linear plus quadratic impact
   gamma*trade^2/NAV, gamma in {0.01, 0.04, 0.08},
   each call's trade sliced into n in {1, 2, 4, 8}
   equal slices (quadratic term cut by n), over
   2,000 seeded synthetic 90-day AR(1) paths per
   shape (GEOM/MIN25/FIXO, same 30-day mean).
   Slicing rescues strong dose at the gamma/n
   ratio: at gamma=0.08 UT45 wins fraction beating
   L1 in 1/12 cells at n=1, 9/12 at n=4, 10/12 at
   n=8; breakeven per extra slice is high on the
   band (anchor n=4: US$ 36.06, median saving
   US$ 1,623/90 days) and low daily (L1 n=4:
   US$ 8.40); cap unmoved (D15 fraction 12/12,
   D25 0/12, max-deviation p90 flat). Decide with
   T26, T36, T90-T128 and the section-10 package.
   Full analysis in
   `teses-radicais/T129_fracionamento-twap.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 129).

143. T130 permanent vs temporary impact (tese
   radical T130, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t130_impacto_permanente.py` /
   `results_t130_impacto_permanente.csv` and
   printed as Scenario 143. Closes T129's caveat:
   pairs BT9D15, BT9D20 (anchor) and BT9D25 UT675,
   UT45 on BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps linear plus quadratic impact
   gamma=0.08 with permanent share p in
   {0, 0.25, 0.50, 0.75, 1} and n in {1, 4, 8}
   slices (effective gamma*(p + (1-p)/n)), over
   2,000 seeded synthetic 90-day AR(1) paths per
   shape (GEOM/MIN25/FIXO, same 30-day mean).
   Slicing savings scale with (1-p): anchor n=4
   saves US$ 1,709 (p=0, s* US$ 38.26/extra slice)
   to US$ 873 (p=0.5, s* US$ 19.41) to zero (p=1);
   and with a fresh seed at p=0 the UT45 dose
   rescue does not replicate (fraction beating L1
   4/12 cells at n=4, 6/12 at n=8, vs 9-10/12 in
   T129) — slicing pays as cost saving for any
   dose, not as a licence for strong dose; cap
   unmoved. Decide with T26, T36, T90-T129 and the
   section-10 package. Full analysis in
   `teses-radicais/T130_impacto-permanente.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 130).

144. T131 square-root (Almgren) impact (tese
   radical T131, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t131_impacto_raiz.py` /
   `results_t131_impacto_raiz.csv` and
   printed as Scenario 144. Closes T130's caveat:
   pairs BT9D15, BT9D20 (anchor) and BT9D25 UT675,
   UT45 on BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps linear plus impact in QUAD
   (gamma*trade^2/NAV) or RAIZ/Almgren
   (kappa*NAV*(|trade|/NAV)^1.5) form matched at a
   10%-of-NAV trade, gamma-equivalent in
   {0.04, 0.08}, n in {1, 4, 8} slices (slicing
   cuts QUAD by n, RAIZ by sqrt(n)), over
   2,000 seeded synthetic 90-day AR(1) paths per
   shape (GEOM/MIN25/FIXO, same 30-day mean).
   The anchor's typical trade (~13.3% of NAV) sits
   above the match point and L1's (~5.2%) below,
   so RAIZ cheapens the band (median drag
   US$ 2,629 vs US$ 3,113 at gamma-eq 0.08, n=1)
   and widens its median edge over daily
   (US$ 4,467 vs US$ 3,979), while slicing pays
   about half the quadratic budget (anchor n=4:
   saves US$ 906, s* US$ 20.13/extra slice, vs
   US$ 1,716/US$ 38.12) — before T130's (1-p)
   discount; UT45 stays below the anchor in
   median NAV under both forms; cap unmoved.
   Decide with T26, T36, T90-T130 and the
   section-10 package. Full analysis in
   `teses-radicais/T131_impacto-raiz-quadrada.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 131).

145. T132 square-root impact match point (tese
   radical T132, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t132_casamento_raiz.py` /
   `results_t132_casamento_raiz.csv` and
   printed as Scenario 145. Closes T131's caveat:
   pairs BT9D15, BT9D20 (anchor) and BT9D25 UT675,
   UT45 on BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps linear plus impact in QUAD form or
   RAIZ/Almgren matched to the quadratic at a trade
   of m in {5%, 10%, 20%} of NAV (kappa =
   gamma*sqrt(m)), gamma-equivalent 0.08,
   n in {1, 4, 8} slices, over 2,000 seeded
   synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The
   anchor's median edge over daily grows with m
   (US$ 3,765 QUAD, 3,860 R05, 4,237 R10, 4,785 R20
   at n=1) — T131's reading was no match-point
   artifact — while the TWAP budget scales with
   sqrt(m) below the quadratic (anchor n=4: s*
   US$ 12.86/18.61/26.02 vs 35.03), before T130's
   (1-p) discount; R20 at n=4 is exactly R05 at
   n=1 in the CSV; UT45 unseparated; cap unmoved.
   Decide with T26, T36, T90-T131 and the
   section-10 package. Full analysis in
   `teses-radicais/T132_casamento-raiz.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 132).

146. T133 impact exponent between 3/2 and 2 (tese
   radical T133, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t133_expoente_impacto.py` /
   `results_t133_expoente_impacto.csv` and
   printed as Scenario 146. Closes T132's caveat:
   pairs BT9D15, BT9D20 (anchor) and BT9D25 UT675,
   UT45 on BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha with alpha in
   {1.5, 1.75, 2.0} (A150/A175/A200) matched to
   the quadratic at m = 10% of NAV,
   gamma-equivalent 0.08, n in {1, 4, 8} slices,
   over 2,000 seeded synthetic 90-day AR(1) paths
   per shape (GEOM/MIN25/FIXO, same 30-day mean).
   The anchor's median edge over daily narrows as
   alpha rises (US$ 4,574 A150, 4,262 A175, 4,135
   A200 at n=1) but stays wide, while the TWAP
   budget rises with alpha (anchor n=4: s*
   US$ 19.62/30.04/39.82), before T130's (1-p)
   discount; UT45 below the anchor in median NAV
   at every alpha; cap unmoved. Decide with T26,
   T36, T90-T132 and the section-10 package. Full
   analysis in `teses-radicais/T133_expoente-impacto.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 133).

147. T134 permanent impact under alpha < 2 (tese
   radical T134, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t134_permanente_expoente.py` /
   `results_t134_permanente_expoente.csv` and
   printed as Scenario 147. Closes T133's caveat
   (T130 measured the permanent share p only at
   alpha = 2; T133 measured alpha without p):
   pairs BT9D15, BT9D20 (anchor) and BT9D25 UT675,
   UT45 on BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175), p in
   {0, 0.5, 1} (P00/P50/P100) matched to the
   quadratic at m = 10% of NAV, gamma-equivalent
   0.08, n in {1, 4, 8} slices (redundant cells
   not simulated: n=1 any p and p=1 any n are
   identities), over 2,000 seeded synthetic
   90-day AR(1) paths per shape (GEOM/MIN25/FIXO,
   same 30-day mean). The (1-p) discount composes
   with alpha: anchor s* at n=4 falls from
   US$ 19.86 to 10.71 (A150) and US$ 30.67 to
   16.51 (A175) at p=0.5, zero at p=1; the
   per-cell s* ratio median is 0.53-0.54, near
   the 0.5 the formula predicts. UT45 below the
   anchor at every p; cap unmoved. Decide with
   T26, T36, T90-T133 and the section-10 package.
   Full analysis in
   `teses-radicais/T134_permanente-expoente.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 134).

148. T135 fine p under alpha < 2 (tese radical T135,
   added 2026-12-14): not computed by `simulate.py`
   — cross-referenced from `sim_t135_p_fino.py` /
   `results_t135_p_fino.csv` and printed as
   Scenario 148. Closes T134's caveat (fine p
   0.25/0.75 off-grid): pairs BT9D15, BT9D20
   (anchor) and BT9D25 UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, under LIN/QUAD
   correlated gas at Fbar US$ 10/50, c = 10 bps
   linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175), p in
   {0, 0.25, 0.5, 0.75} (P00/P25/P50/P75) matched
   to the quadratic at m = 10% of NAV,
   gamma-equivalent 0.08, n in {1, 4, 8} slices
   (redundant cells not simulated), over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). No
   curvature: the s*(p)/s*(0) ratio follows (1-p)
   at the quarters (anchor n=4 medians
   0.72/0.49/0.25 A150 and 0.72/0.47/0.24 A175
   against 0.75/0.50/0.25 predicted). UT45
   unseparated (median difference -US$ 77 to
   +US$ 5; T134 found -247 to -171 — seed noise);
   cap unmoved. Decide with T26, T36, T90-T134 and
   the section-10 package. Full analysis in
   `teses-radicais/T135_p-fino.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 135).

149. T136 match point m under alpha < 2 (tese radical
   T136, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t136_casamento_alfa.py` /
   `results_t136_casamento_alfa.csv` and printed as
   Scenario 149. Closes T135's caveat (m != 10% with
   alpha != 3/2 off-grid): pairs BT9D15, BT9D20
   (anchor) and BT9D25 UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, under LIN/QUAD
   correlated gas at Fbar US$ 10/50, c = 10 bps
   linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175), m in
   {5%, 10%, 20%} of NAV (M05/M10/M20), p in
   {0, 0.5} (P00/P50), gamma-equivalent 0.08, n in
   {1, 4} slices (redundant cells not simulated),
   over 2,000 seeded synthetic 90-day AR(1) paths
   per shape (GEOM/MIN25/FIXO, same 30-day mean).
   The s*(m)/s*(10%) ratio follows (m/0.10)^(2-alpha)
   in both alpha (anchor n=4, p=0 medians
   0.68/1.44 A150 and 0.81/1.22 A175 against
   0.71/1.41 and 0.84/1.19 predicted); anchor
   advantage over L1 grows with m (US$ 4,072 to
   4,929 A150, US$ 4,045 to 4,274 A175); UT45
   unseparated (median difference -US$ 87 to
   +US$ 102 — sign flipped across seeds 134-136);
   cap unmoved. Decide with T26, T36, T90-T135 and
   the section-10 package. Full analysis in
   `teses-radicais/T136_casamento-alfa.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 136).

150. T137 gamma level under alpha < 2 (tese radical
   T137, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t137_gamma_alfa.py` /
   `results_t137_gamma_alfa.csv` and printed as
   Scenario 150. Closes T136's caveat (gamma-eq
   != 0.08 under alpha < 2 off-grid): pairs
   BT9D15, BT9D20 (anchor) and BT9D25 UT675, UT45
   on BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent in {0.04, 0.08, 0.16}
   (G04/G08/G16), m = 10% of NAV, p in {0, 0.5}
   (P00/P50), n in {1, 4} slices (redundant cells
   not simulated), over 2,000 seeded synthetic
   90-day AR(1) paths per shape (GEOM/MIN25/FIXO,
   same 30-day mean). The s*(gamma)/s*(0.08) ratio
   follows gamma/0.08 in both alpha, slightly
   superlinear (anchor n=4, p=0 medians 0.53/2.18
   A150 and 0.51/2.13 A175 against 0.50/2.00
   predicted); anchor advantage over L1 grows with
   gamma (US$ 3,663 to 5,463 A150, US$ 3,551 to
   4,965 A175); UT45 negative in all 18
   combinations this seed (median -US$ 245 to
   -49 — sign flipped across seeds 134-137); cap
   unmoved. Decide with T26, T36, T90-T136 and
   the section-10 package. Full analysis in
   `teses-radicais/T137_gamma-alfa.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 137).

151. T138 n=8 slices under alpha < 2 (tese radical
   T138, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t138_n8_alfa.py` /
   `results_t138_n8_alfa.csv` and printed as
   Scenario 151. Closes T137's caveat (n=8
   off-grid under alpha < 2): pairs BT9D15,
   BT9D20 (anchor) and BT9D25 UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent 0.08 (G08), m = 10% of NAV,
   p in {0, 0.5} (P00/P50), n in {1, 4, 8} slices
   (redundant cells not simulated), over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The
   second doubling is worth ~1/5 of the first:
   marginal s* 4->8 medians US$ 4.32/4.71 at p=0
   (A150/A175, 23%/17% of the 1->4 average
   US$ 18.79/27.34) and ~US$ 2.3 at p=0.5;
   anchor advantage over L1 stays above
   ~US$ 3.1k at every n; UT45 without separation
   (median -US$ 11 to +41 — sign flipped across
   seeds 134-138); cap unmoved. Decide with T26,
   T36, T90-T137 and the section-10 package. Full
   analysis in `teses-radicais/T138_n8-alfa.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 138).

152. T139 n=16 slices under alpha < 2 (tese radical
   T139, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t139_n16_alfa.py` /
   `results_t139_n16_alfa.csv` and printed as
   Scenario 152. Closes T138's caveat (n=16
   off-grid under alpha < 2): pairs BT9D15,
   BT9D20 (anchor) and BT9D25 UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent 0.08 (G08), m = 10% of NAV,
   p in {0, 0.5} (P00/P50), n in {1, 4, 8, 16}
   slices (redundant cells not simulated), over
   2,000 seeded synthetic 90-day AR(1) paths per
   shape (GEOM/MIN25/FIXO, same 30-day mean). The
   third doubling is worth ~1/3 of the second:
   marginal s* 8->16 medians US$ 1.52/1.31 at p=0
   (A150/A175, 34%/26% of the 4->8 marginal
   US$ 4.41/5.00) and ~US$ 0.7 at p=0.5; anchor
   advantage over L1 stays above ~US$ 3.0k at
   every n; UT45 without robust separation
   (median -US$ 38 to +83 — sign oscillated
   across seeds 134-139); cap unmoved. Decide
   with T26, T36, T90-T138 and the section-10
   package. Full analysis in
   `teses-radicais/T139_n16-alfa.md`; decision
   summary in `DECISOES_TESES_1_4_7.md`
   (Tese 139).

153. T140 fine gamma under alpha < 2 (tese radical
   T140, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t140_gamma_fino.py` /
   `results_t140_gamma_fino.csv` and printed as
   Scenario 153. Closes T139's caveat (fine gamma
   0.02/0.12 off-grid): pairs BT9D15, BT9D20
   (anchor) and BT9D25 UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent in {0.02, 0.04, 0.08, 0.12}
   (G02/G04/G08/G12), m = 10% of NAV, p in
   {0, 0.5} (P00/P50), n in {1, 4} slices
   (redundant cells not simulated), over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The gamma
   scale interpolates at the fine points:
   s*(gamma)/s*(0.08) ratio medians 0.28/0.52/1.54
   (A150) and 0.27/0.54/1.54 (A175) against
   0.25/0.50/1.50 predicted, same slight
   superlinear excess as T137; anchor advantage
   over L1 stays above ~US$ 3.1k even at
   gamma = 0.02 (US$ 3,263/3,185 at n = 1);
   UT45 without separation (median -US$ 121 to
   +20, gradient in gamma — sign oscillated
   across seeds 134-140); cap unmoved. Decide
   with T26, T36, T90-T139 and the section-10
   package. Full analysis in
   `teses-radicais/T140_gamma-fino.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 140).

154. T141 n=32 slices under alpha < 2 (tese radical
   T141, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t141_n32_alfa.py` /
   `results_t141_n32_alfa.csv` and printed as
   Scenario 154. Closes T140's caveat (n=32
   off-grid): pairs BT9D15, BT9D20 (anchor) and
   BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
   BT9D20, under LIN/QUAD correlated gas at Fbar
   US$ 10/50, c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent 0.08 (G08), m = 10% of NAV,
   p in {0, 0.5} (P00/P50), n in {1, 4, 8, 16, 32}
   slices (redundant cells not simulated), over
   2,000 seeded synthetic 90-day AR(1) paths per
   shape (GEOM/MIN25/FIXO, same 30-day mean). The
   fourth doubling is worth ~1/3 of the third per
   extra order and almost nothing in dollars:
   marginal s* 16->32 medians US$ 0.52/0.41 at p=0
   (A150/A175, per-cell ratio 0.33/0.31 against the
   8->16 marginal) and US$ 0.27/0.21 at p=0.5;
   anchor advantage over L1 stays above ~US$ 3.1k
   at every n; UT45 positive in this seed but
   small (median +US$ 13 to +78 — sign oscillated
   across seeds 134-141); cap unmoved. Decide
   with T26, T36, T90-T140 and the section-10
   package. Full analysis in
   `teses-radicais/T141_n32-alfa.md`; decision
   summary in `DECISOES_TESES_1_4_7.md`
   (Tese 141).

155. T142 m x gamma interaction under alpha < 2
   (tese radical T142, added 2026-12-14): not
   computed by `simulate.py` — cross-referenced
   from `sim_t142_interacao_m_gamma.py` /
   `results_t142_interacao_m_gamma.csv` and
   printed as Scenario 155. Closes T141's caveat
   (m != 10% under gamma != 0.08 off-grid): pairs
   BT9D15, BT9D20 (anchor) and BT9D25 UT675, UT45
   on BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175), (m, gamma)
   at the four corners (5%, 0.04), (5%, 0.16),
   (20%, 0.04), (20%, 0.16) plus the (10%, 0.08)
   base in the same seed, p in {0, 0.5} (P00/P50),
   n in {1, 4} slices (redundant cells not
   simulated), over 2,000 seeded synthetic 90-day
   AR(1) paths per shape (GEOM/MIN25/FIXO, same
   30-day mean). Multiplicativity holds at the
   corners: s* ratio against the base 0.35/1.39/
   0.69/2.76 (A150) and 0.44/1.65/0.56/2.37 (A175)
   against 0.35/1.41/0.71/2.83 and 0.42/1.68/0.59/
   2.38 predicted by the product of the separate
   scales; anchor advantage over L1 stays above
   ~US$ 3.0k at every corner; UT45 negative in
   this seed (median -US$ 341 to -7 — sign
   oscillated across seeds 134-142); cap unmoved.
   Decide with T26, T36, T90-T141 and the
   section-10 package. Full analysis in
   `teses-radicais/T142_interacao-m-gamma.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 142).

156. T143 fine p under gamma != 0.08, p x gamma
   interaction (tese radical T143, added
   2026-12-14): not computed by `simulate.py` —
   cross-referenced from
   `sim_t143_p_fino_gamma.py` /
   `results_t143_p_fino_gamma.csv` and printed as
   Scenario 156. Closes T142's caveat (fine p
   under gamma != 0.08 off-grid): pairs BT9D15,
   BT9D20 (anchor) and BT9D25 UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, under LIN/QUAD
   correlated gas at Fbar US$ 10/50, c = 10 bps
   linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent in {0.04, 0.08, 0.16}
   (G04/G08/G16), m = 10% of NAV, p in
   {0, 0.25, 0.5, 0.75} (P00/P25/P50/P75), n in
   {1, 4} slices (redundant cells not simulated),
   over 2,000 seeded synthetic 90-day AR(1) paths
   per shape (GEOM/MIN25/FIXO, same 30-day mean).
   The (1-p) discount does not depend on gamma:
   s*(p)/s*(0) medians 0.74-0.76 / 0.48-0.52 /
   0.24-0.28 against 0.75/0.50/0.25 predicted at
   every gamma, with no gradient in gamma; gamma
   only scales the level (anchor s* at p = 0 from
   US$ 9.11 at G04 to US$ 39.32 at G16, A150);
   anchor advantage over L1 stays above ~US$ 3.5k
   in every combination; UT45 negative in this
   seed (median -US$ 167 to -8 — sign oscillated
   across seeds 134-143); cap unmoved. Decide
   with T26, T36, T90-T142 and the section-10
   package. Full analysis in
   `teses-radicais/T143_p-fino-gamma.md`; decision
   summary in `DECISOES_TESES_1_4_7.md`
   (Tese 143).

157. T144 n=64 slices under alpha < 2 (tese radical
   T144, added 2026-12-14): not computed by
   `simulate.py` — cross-referenced from
   `sim_t144_n64_alfa.py` /
   `results_t144_n64_alfa.csv` and printed as
   Scenario 157. Closes T143's caveat (n=64
   off-grid): pairs BT9D15, BT9D20 (anchor) and
   BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
   BT9D20, under LIN/QUAD correlated gas at Fbar
   US$ 10/50, c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent 0.08 (G08), m = 10% of NAV,
   p in {0, 0.5} (P00/P50), n in {1, 4, 8, 16, 32, 64}
   slices (redundant cells not simulated), over
   2,000 seeded synthetic 90-day AR(1) paths per
   shape (GEOM/MIN25/FIXO, same 30-day mean). The
   fifth doubling is worth ~1/3 of the fourth per
   extra order and only cents: marginal s* 32->64
   medians US$ 0.17/0.14 at p=0 (A150/A175, per-cell
   ratio 0.35/0.30 against 16->32) and
   US$ 0.11/0.06 at p=0.5; mean s* at n=64 only
   US$ 1.55/1.95 at p=0; anchor advantage over L1
   stays above ~US$ 3.0k in every combination;
   UT45 no separation in this seed (median
   -US$ 57 to +35 — sign oscillated across seeds
   134-144); cap unmoved. Decide with T26, T36,
   T90-T143 and the section-10 package. Full
   analysis in `teses-radicais/T144_n64-alfa.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 144).

158. T145 gamma below 0.02 under alpha < 2 (tese
   radical T145, added 2026-12-14): not computed
   by `simulate.py` — cross-referenced from
   `sim_t145_gamma_baixo.py` /
   `results_t145_gamma_baixo.csv` and printed as
   Scenario 158. Closes T144's caveat (gamma below
   0.02 off-grid): pairs BT9D15, BT9D20 (anchor)
   and BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75
   on BT9D20, under LIN/QUAD correlated gas at
   Fbar US$ 10/50, c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent in {0.005, 0.01, 0.02, 0.08}
   (G005/G010/G020/G080), m = 10% of NAV,
   p in {0, 0.5} (P00/P50), n in {1, 4} slices
   (redundant cells not simulated), over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The gamma
   scale extrapolates below 0.02:
   s*(gamma)/s*(0.08) medians 0.071/0.065 at
   gamma=0.005 (A150/A175, predicted 0.0625) and
   0.132/0.128 at gamma=0.01 (predicted 0.125);
   anchor s* at p=0 from US$ 1.22/1.75 at
   gamma=0.005 to US$ 18.26/27.57 at gamma=0.08;
   anchor advantage over L1 stays above ~US$ 2.7k
   in every combination; UT45 no separation in
   this seed (median -US$ 147 to +51 — sign
   oscillated across seeds 134-145); cap unmoved.
   Decide with T26, T36, T90-T144 and the
   section-10 package. Full analysis in
   `teses-radicais/T145_gamma-baixo.md`; decision
   summary in `DECISOES_TESES_1_4_7.md`
   (Tese 145).

159. T146 fine p under m != 10% (p x m interaction)
   under alpha < 2 (tese radical T146, added
   2026-12-15): not computed by `simulate.py` —
   cross-referenced from `sim_t146_p_fino_m.py` /
   `results_t146_p_fino_m.csv` and printed as
   Scenario 159. Closes T145's caveat (fine p under
   m != 10% off-grid): pairs BT9D15, BT9D20 (anchor)
   and BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75
   on BT9D20, under LIN/QUAD correlated gas at
   Fbar US$ 10/50, c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent 0.08 (G080), m in {5%, 10%, 20%}
   of NAV (M05/M10/M20), p in {0, 0.25, 0.5, 0.75}
   (P00/P25/P50/P75), n in {1, 4} slices (redundant
   cells not simulated), over 2,000 seeded synthetic
   90-day AR(1) paths per shape (GEOM/MIN25/FIXO,
   same 30-day mean). The (1-p) discount does not
   depend on m: s*(p)/s*(0) medians 0.742-0.771 /
   0.489-0.514 / 0.229-0.270 for p = 0.25/0.5/0.75
   against 0.75/0.50/0.25 predicted at every m and
   alpha; anchor s* at p=0 medians US$ 13.29/17.64/
   27.04 (A150) and US$ 23.13/27.52/31.11 (A175) at
   m = 5%/10%/20%; anchor advantage over L1 stays
   above ~US$ 3.6k in every combination; UT45
   negative in this seed (median -US$ 176 to -39 —
   sign oscillated across seeds 134-146); cap
   unmoved. Decide with T26, T36, T90-T145 and the
   section-10 package. Full analysis in
   `teses-radicais/T146_p-fino-m.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 146).

160. T147 very low gamma (below 0.005) under
   alpha < 2 (tese radical T147, added
   2026-12-15): not computed by `simulate.py` —
   cross-referenced from
   `sim_t147_gamma_muito_baixo.py` /
   `results_t147_gamma_muito_baixo.csv` and printed
   as Scenario 160. Closes T146's caveat (gamma
   below 0.005 off-grid): pairs BT9D15, BT9D20
   (anchor) and BT9D25 UT675, UT45 on BT9D20/BT9D25
   and A75 on BT9D20, under LIN/QUAD correlated gas
   at Fbar US$ 10/50, c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent in {0.001, 0.002, 0.005, 0.08}
   (G001/G002/G005/G080), m = 10% of NAV (M10),
   p in {0, 0.5} (P00/P50), n in {1, 4} slices
   (redundant cells not simulated), over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The gamma
   scale extrapolates two orders below the base and
   s* falls to cents: anchor s* at p=0 medians
   US$ 0.20/0.38/1.08/20.70 (A150) and US$ 0.29/
   0.56/1.53/29.40 (A175) at gamma =
   0.001/0.002/0.005/0.08, total slicing saving at
   gamma = 0.001 only US$ 8.80/12.86 in 90 days;
   s*(gamma)/s*(0.08) medians 0.009-0.010 /
   0.018-0.020 / 0.053-0.058 against
   0.0125/0.025/0.0625 predicted (ratio-of-medians
   noise at tens-of-dollars savings); anchor
   advantage over L1 stays above ~US$ 3.0k in every
   combination; UT45 negative in this seed (median
   -US$ 329 to -20 — sign oscillated across seeds
   134-147); cap unmoved. Decide with T26, T36,
   T90-T146 and the section-10 package. Full
   analysis in `teses-radicais/T147_gamma-muito-baixo.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 147).

161. T148 fine m (7.5%/15%) under gamma != 0.08,
   alpha < 2 (tese radical T148, added
   2026-12-15): not computed by `simulate.py` —
   cross-referenced from
   `sim_t148_m_fino_gamma.py` /
   `results_t148_m_fino_gamma.csv` and printed
   as Scenario 161. Closes T147's caveat (fine m
   under gamma != 0.08 off-grid): pairs BT9D15,
   BT9D20 (anchor) and BT9D25 UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, under LIN/QUAD
   correlated gas at Fbar US$ 10/50, c = 10 bps
   linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent in {0.01, 0.08} (G010/G080),
   m in {7.5%, 10%, 15%} of NAV (M075/M100/M150),
   p in {0, 0.5} (P00/P50), n in {1, 4} slices
   (redundant cells not simulated), over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The
   interior m scale holds at both gamma:
   s*(m)/s*(10%) medians 0.853/0.828 at m = 7.5%
   and 1.237/1.246 at m = 15% (A150, gamma =
   0.01/0.08) against 0.866/1.225 predicted, and
   0.931/0.921 and 1.104/1.145 (A175) against
   0.931/1.107; anchor advantage over L1 stays
   above ~US$ 3.2k in every combination; UT45
   without separation (median -US$ 179 to +69 —
   sign oscillated across seeds 134-148); cap
   unmoved. Decide with T26, T36, T90-T147 and the
   section-10 package. Full analysis in
   `teses-radicais/T148_m-fino-gamma.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 148).

162. T149 gamma=0 exact (no impact), alpha < 2
   (tese radical T149, added 2026-12-15): not
   computed by `simulate.py` — cross-referenced
   from `sim_t149_gamma_zero.py` /
   `results_t149_gamma_zero.csv` and printed as
   Scenario 162. Closes T148's caveat (gamma=0
   exact off-grid): pairs BT9D15, BT9D20 (anchor)
   and BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75
   on BT9D20, under LIN/QUAD correlated gas at
   Fbar US$ 10/50, c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent in {0, 0.08} (G000/G080),
   m = 10% of NAV (M100), p in {0, 0.5} (P00/P50),
   n in {1, 4} slices (redundant cells not
   simulated), over 2,000 seeded synthetic 90-day
   AR(1) paths per shape (GEOM/MIN25/FIXO, same
   30-day mean). At gamma=0 the NAV of every rule
   is exactly invariant to alpha/p/n (spread
   US$ 0.00), slicing saves exactly zero and
   s* = 0 in all 336 BE cells — any per-order
   cost s > 0 makes slicing strictly losing,
   while at gamma=0.08 the anchor s* median is
   US$ 16.81. The band still beats L1 without any
   impact (anchor advantage US$ 1,283–4,956 over
   the 12 unique shape/gas/Fbar combinations,
   median US$ 2,875); UT45 without separation
   (median -US$ 318 to +235 — sign oscillated
   across seeds 134–149); cap unmoved. Decide
   with T26, T36, T90–T148 and the section-10
   package. Full analysis in
   `teses-radicais/T149_gamma-zero.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 149).

163. T150 n=128 slices under alpha < 2 (tese
   radical T150, added 2026-12-15): not computed
   by `simulate.py` — cross-referenced from
   `sim_t150_n128_alfa.py` /
   `results_t150_n128_alfa.csv` and printed as
   Scenario 163. Closes T149's caveat (n=128
   off-grid): pairs BT9D15, BT9D20 (anchor) and
   BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
   BT9D20, under LIN/QUAD correlated gas at Fbar
   US$ 10/50, c = 10 bps linear plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent 0.08 (G08), m = 10% of NAV,
   p in {0, 0.5} (P00/P50), n in {1, 4, 8, 16,
   32, 64, 128} slices (redundant cells not
   simulated), over 2,000 seeded synthetic 90-day
   AR(1) paths per shape (GEOM/MIN25/FIXO, same
   30-day mean). The sixth doubling is worth
   ~1/3 of the fifth per extra order and only
   cents: marginal s* 64->128 median US$ 0.06
   (A150) / US$ 0.04 (A175) at p=0, US$ 0.04/0.02
   at p=0.5, adding only ~US$ 35-59 to the 90-day
   saving; average s* at n=128 is US$ 0.81/0.98.
   Anchor advantage over L1 above ~US$ 3.2k in
   all 26 alpha x p/n combinations; UT45 without
   separation on the anchor (median -US$ 152 to
   -12 — sign oscillated across seeds 134-150);
   cap unmoved. Decide with T26, T36, T90-T149
   and the section-10 package. Full analysis in
   `teses-radicais/T150_n128-alfa.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 150).

164. T151 maker rebate (c < 0) under alpha < 2
   (tese radical T151, added 2026-12-15): not
   computed by `simulate.py` — cross-referenced
   from `sim_t151_rebate_maker.py` /
   `results_t151_rebate_maker.csv` and printed as
   Scenario 164. Closes the maker-rebate caveat
   open since T127 (c fixed at 10 bps taker in
   T127-T150): pairs BT9D15, BT9D20 (anchor) and
   BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
   BT9D20, under LIN/QUAD correlated gas at Fbar
   US$ 10/50, c in {-5, 0, 10} bps linear on
   turnover plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent 0.08 (G08), m = 10% of NAV,
   p in {0, 0.5} (P00/P50), n in {1, 4} slices
   (redundant cells not simulated), over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The rebate
   pays whoever turns over more (L1 median
   turnover ~US$ 430k vs anchor ~US$ 182k; NAV
   gain from c=+10 to c=-5 bps is US$ 611 median
   for L1 vs US$ 247 for the anchor), yet the
   anchor advantage over L1 only falls from
   US$ 3,918 to US$ 3,526 median (minimum
   US$ 1,664 over the 72 cells at c=-5); slope
   ~US$ 19-28/bp, implied breakeven rebate -115
   to -224 bps. UT45 without separation at any c
   (median -US$ 40 to -26 — sign oscillated
   across seeds 134-151); s* invariant to c; cap
   unmoved. Decide with T26, T36, T90-T150 and the
   section-10 package. Full analysis in
   `teses-radicais/T151_rebate-maker.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 151).

165. T152 high taker c (25/50 bps) under alpha < 2
   (tese radical T152, added 2026-12-15): not
   computed by `simulate.py` — cross-referenced
   from `sim_t152_c_taker_alto.py` /
   `results_t152_c_taker_alto.csv` and printed as
   Scenario 165. Closes the opposite side of T151
   (expensive venue, undiscounted taker): pairs
   BT9D15, BT9D20 (anchor) and BT9D25 UT675, UT45
   on BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50, c in
   {10, 25, 50} bps linear on turnover plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent 0.08 (G08), m = 10% of NAV,
   p in {0, 0.5} (P00/P50), n in {1, 4} slices
   (redundant cells not simulated), over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). High c
   punishes whoever turns over more (L1 median
   turnover ~US$ 426k vs anchor ~US$ 181k): the
   anchor advantage over L1 rises from US$ 3,830
   (c=10) to US$ 4,221 (c=25) and US$ 4,907 (c=50)
   median (minimum US$ 3,118 over the 72 cells at
   c=50), slope ~US$ 25/bp in all six alpha/p/n
   groups with no curvature between the 10-25 and
   25-50 stretches. Anchor NAV loss from c=10 to
   50 is US$ 639 median (~US$ 16/bp) vs US$ 1,601
   for L1 (~US$ 40/bp). UT45 without separation at
   any c (median -US$ 106/-93/-104 — sign
   oscillated across seeds 134-152); s* invariant
   to c on the high side too; cap unmoved. Decide
   with T26, T36, T90-T151 and the section-10
   package. Full analysis in
   `teses-radicais/T152_c-taker-alto.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 152).

166. T153 stress-correlated c (spread opens in
   stress) under alpha < 2 (tese radical T153,
   added 2026-12-15): not computed by
   `simulate.py` — cross-referenced from
   `sim_t153_c_estresse.py` /
   `results_t153_c_estresse.csv` and printed as
   Scenario 166. Closes the T152 caveat at the
   same unconditional mean: cbar = 10 bps with
   c_t = cbar*((1-w) + w*|r_t|/E|r|) (LIN) or
   cbar*((1-w) + w*r_t^2/E[r^2]) (QUAD), w in
   {0, 1 LIN, 1 QUAD}; pairs BT9D15, BT9D20
   (anchor) and BT9D25 UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, under
   LIN/QUAD correlated gas at Fbar US$ 10/50,
   plus impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75} (A150/A175),
   gamma-equivalent 0.08 (G08), m = 10% of NAV,
   p in {0, 0.5} (P00/P50), n in {1, 4} slices
   (redundant cells not simulated), over 2,000
   seeded synthetic 90-day AR(1) paths per shape
   (GEOM/MIN25/FIXO, same 30-day mean). The
   prediction inverts: at the same mean, stress
   correlation widens the anchor advantage over
   L1 from US$ 3,957 (fixed) to US$ 4,113 (LIN)
   and US$ 4,239 (QUAD) median, paired QUAD gain
   +US$ 197 median and positive in 72/72 cells,
   because L1 turnover also scales with |r|.
   Anchor NAV loss vs fixed is US$ 128/235
   median (LIN/QUAD) vs US$ 247/445 for L1 —
   effective c ~17/23 bps for the anchor at a
   10 bps mean, so quote effective c, not the
   mean (M4). UT45 without separation in all
   three c forms (median -US$ 88/-95/-119 — sign
   oscillated across seeds 134-153); s* nearly
   invariant to c form; cap unmoved. Decide with
   T26, T36, T90-T152 and the section-10 package.
   Full analysis in `teses-radicais/T153_c-estresse.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 153).

167. T154 intermediate stress weight w=0.5 for
   stress-correlated c under alpha < 2 (tese
   radical T154, added 2026-12-15): not computed
   by `simulate.py` — cross-referenced from
   `sim_t154_c_estresse_w50.py` /
   `results_t154_c_estresse_w50.csv` and printed
   as Scenario 167. T153 measured only the
   extremes w in {0, 1 LIN, 1 QUAD} at cbar =
   10 bps; this measures the middle, w = 0.5
   LIN/QUAD, on the same grid (pairs BT9D15,
   BT9D20 (anchor) and BT9D25 UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, LIN/QUAD gas
   at Fbar US$ 10/50, impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75}, gamma-equivalent
   0.08, m = 10% of NAV, p in {0, 0.5}, n in
   {1, 4} slices, 2,000 seeded synthetic 90-day
   AR(1) paths per shape GEOM/MIN25/FIXO). The
   advantage already widens halfway: US$ 3,864
   (fixed) to US$ 3,936 (LIN w=0.5) and
   US$ 3,904 (QUAD w=0.5) median, paired gain
   +US$ 44 (64/72 cells) and +US$ 64 (55/72).
   Anchor NAV loss vs fixed is US$ 64/123
   median, about half the w=1 loss, vs
   US$ 107/177 for L1 — effective c ~14/17 bps
   for the anchor, absolute cost interpolating
   roughly linearly in w, so quote effective c
   with an estimated w (M4). UT45 without
   separation (-US$ 35/-35/-25 — sign oscillated
   across seeds 134-154); s* nearly invariant
   to w; cap unmoved. Decide with T26, T36,
   T90-T153 and the section-10 package. Full
   analysis in `teses-radicais/T154_c-estresse-w50.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 154).

168. T155 w-curve for stress-correlated c on one
   seed under alpha < 2 (tese radical T155, added
   2026-12-15): not computed by `simulate.py` —
   cross-referenced from
   `sim_t155_c_estresse_curva_w.py` /
   `results_t155_c_estresse_curva_w.csv` and
   printed as Scenario 168. T153 measured w = 1
   (seed 153) and T154 w = 0.5 (seed 154), with
   the paired gain at w = 0.5 about 1/3 of w = 1
   across seeds; this measures w in {0 fixed,
   0.5 LIN, 1 LIN, 0.5 QUAD, 1 QUAD} at cbar =
   10 bps on the same seed/grid (pairs BT9D15,
   BT9D20 (anchor) and BT9D25 UT675, UT45 on
   BT9D20/BT9D25 and A75 on BT9D20, LIN/QUAD gas
   at Fbar US$ 10/50, impact
   gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75}, gamma-equivalent
   0.08, m = 10% of NAV, p in {0, 0.5}, n in
   {1, 4} slices, 2,000 seeded synthetic 90-day
   AR(1) paths per shape GEOM/MIN25/FIXO). On one
   seed the curve is nearly linear: paired gain
   +US$ 51/+84 (LIN w=0.5/1) and +US$ 63/+112
   (QUAD), ratio gain(0.5)/gain(1) of 0.61/0.56 —
   the ~1/3 across seeds was seed noise. Anchor
   NAV loss vs fixed US$ 58/144 (LIN) and
   US$ 136/288 (QUAD), effective c ~13/18 and
   ~18/26 bps at a 10 bps mean, so quote
   effective c with an estimated w (M4). UT45
   negative at all five c (-US$ 157 to -94 — sign
   oscillated across seeds 134-155); s* nearly
   invariant to w; cap unmoved. Decide with T26,
   T36, T90-T154 and the section-10 package. Full
   analysis in `teses-radicais/T155_c-estresse-curva-w.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 155).

169. T156 w in quarters for stress-correlated c on
   one seed under alpha < 2 (tese radical T156,
   added 2026-12-15): not computed by
   `simulate.py` — cross-referenced from
   `sim_t156_c_estresse_w_quartos.py` /
   `results_t156_c_estresse_w_quartos.csv` and
   printed as Scenario 169. T155 measured w in
   {0 fixed, 0.5, 1} LIN/QUAD on one seed and found
   a nearly linear curve, leaving w = 0.25/0.75
   off-grid; this measures w in {0 fixed, 0.25,
   0.5, 0.75, 1} LIN/QUAD at cbar = 10 bps on the
   same seed/grid (pairs BT9D15, BT9D20 (anchor)
   and BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75
   on BT9D20, LIN/QUAD gas at Fbar US$ 10/50,
   impact gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
   with alpha in {1.5, 1.75}, gamma-equivalent
   0.08, m = 10% of NAV, p in {0, 0.5}, n in
   {1, 4} slices, 2,000 seeded synthetic 90-day
   AR(1) paths per shape GEOM/MIN25/FIXO). In the
   quarters the curve follows the straight line
   point by point: paired gain +US$ 21/+45/+66/+93
   (LIN w=0.25/0.5/0.75/1) and +US$ 38/+78/+126/+158
   (QUAD), ratios gain(w)/gain(1) of 0.23/0.48/0.71
   and 0.24/0.49/0.80 vs the linear 0.25/0.50/0.75.
   Anchor NAV loss vs fixed US$ 36/73/111/138 (LIN)
   and US$ 72/127/187/258 (QUAD), effective c
   ~12/14/16/18 and ~14/17/20/24 bps at a 10 bps
   mean, so quote effective c with an estimated w
   (M4) in any quarter. UT45 negative at all nine
   c (-US$ 49 to -119 — sign oscillated across
   seeds 134-156); s* nearly invariant to w; cap
   unmoved. Decide with T26, T36, T90-T155 and the
   section-10 package. Full analysis in
   `teses-radicais/T156_c-estresse-w-quartos.md`;
   decision summary in `DECISOES_TESES_1_4_7.md`
   (Tese 156).

## Limitations

The simulation doesn't model the 0.10% flow fee per operation, slippage or
execution failure. Scenarios 1–7 are gross of execution costs; scenarios
8–11 price the position fee only, and scenario 19 prices the full stack
(position fee + borrow fee + price impact) — the USDC→wBTC swap on realized short profit and the keeper fee are
still unmodeled (extra cost, not zero). Scenarios 14–15 price the explicit
rebalance fee of Tese 9 (annual NAV fee and performance fee on funding),
which is a design fee, not an execution cost. Scenarios 16–17 price the
spot-loan hedge limit of Tese 6 (short 0.8x instead of 2x): the token
moves with BTC instead of against it, so they are a different exposure,
not a cheaper version of DOWN. Scenarios 18–19 price the same sideways
path at realistic volatility (±2% a day instead of ±10%): the decay is
much smaller in ordinary conditions (−1.17% in 30 days), but the full
daily settlement stack still costs 0.30% of the NAV per day. Scenarios
20–22 price the liquidation boundary (C1): the gross NAV of scenarios
2 and 5 is the model's number while the short is alive — on a real perp
a +50% rise in one period liquidates the short, so the +50% day ends at
a LIQ NAV of zero and scenario 5's path ends at zero on day 1. The
boundary is modeled at +50% (optimistic — maintenance margin and
liquidation fees pull it slightly below) and per period; the model does
not check intraday moves between the daily closes. Scenarios 23–24
complete the volatility ladder at ±5% a day: the monthly decay is
−6.91% gross (−14.96% NET of the full daily settlement stack), between
−1.17% at ±2% (scenario 18) and −24.06% at ±10% (scenario 3) — the
decay scales with the square of the daily move, so the regime, not the
horizon, decides what a sideways month costs. Scenarios 25–26 price the
USDC depeg and the redemption swap for the Tese 11 USDC-collateral design
(a 13% depeg cuts the NAV 13%; a 100 bps exit swap takes 0.0744 BTC off
scenario 4's 7.4388 BTC redemption) — the USDC→wBTC swap on realized short
profit in the current wBTC-collateral design is still unmodeled (extra
cost, not zero). Funding is modeled optionally (see above) at a constant
daily rate in scenarios 7 and 12–15; scenario 31 adds a
path-correlated variant (M8) with an illustrative, uncalibrated
slope — real funding varies with the perp market and its
calibration belongs to the M9 real-history backtest. That backtest's
harness is `backtest_m9.py` (added 2026-12-11): feed it a real daily
CSV (`date,close[,funding_bps_per_day]`) and it reports the full-period
result and the rolling 30/90/365-day outcome distribution for the gross
daily 2x track, the C1-liquidation daily 2x track (+50%/day, terminal)
and the section-10 weekly 1x package. The repo holds no real BTC series
yet, so no empirical M9 run exists -- its self-checks are synthetic
arithmetic, not market evidence, and daily closes make the liquidation
frequency a floor (intraday spikes are invisible). It shows the math of
the -1x daily, not the outcome of a real product.


46. T33 contingent recapitalisation / standby capital comparison
   (tese radical T33, added 2026-12-11): not computed by
   `simulate.py` — cross-referenced from `sim_t33_recap.py` /
   `results_t33_recap.csv` and printed as Scenario 46. Questions
   whether the package frontier (+100% in a week = zero, terminal)
   needs to be terminal: standby capital pre-committed in escrow
   injects cash margin when equity falls to 25% of the weekly
   anchor (+75% week), restoring equity to the anchor for newly
   minted DOWN, without resizing the short until the next weekly
   batch — frontier extends to +175%, original delta preserved,
   1.75x temporary leverage. Metric is the original holder's 900
   DOWN, not total NAV (fair injection dilutes the fraction, not
   the price); honest ruler is banda75 (re-anchor at +75%, T26
   family, no new capital). Grades illustrative: cap US$ 90,000,
   commitment fee 2%/yr on the cap, issuance discount 0%/20%; no
   standby provider quoted. Without a trigger recap is pure drag
   (flat US$ 91,872.85 vs package/band US$ 93,708.98); the band
   beats recap in every continuation (+90%: US$ 21,490.57 vs
   US$ 19,457.91; +120%: US$ 17,479.99 vs US$ 12,437.30, package
   zero); recap only wins the spike that reverts (+120%
   intra-week, flat close: fair US$ 40,519.74, desc20
   US$ 34,121.88, band US$ 33,522.29); +200% exhausts the cap and
   recap dies like the package while the band survives. The
   standby buys distressed DOWN — a reversal bet, not neutral
   insurance. Verdict: not a holder defence (band dominates);
   only franchise/execution with a real quoted provider. Decide
   with the section-10 package, T26 and Tese 7. Full analysis in
   `teses-radicais/T33_recapitalizacao-contingente.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 33).

47. T34 anchor reference price comparison (tese radical T34, added
   2026-12-11): not computed by `simulate.py` — cross-referenced
   from `sim_t34_ancora.py` / `results_t34_ancora.csv` and printed
   as Scenario 47. Questions whether the weekly anchor must be an
   instantaneous price: short notional q = E/A, so an anchor error
   e = A/P0 - 1 (wick at the batch instant) makes the week's
   leverage L = 1/(1+e), frontier +100%*(1+e) instead of +100%.
   Variants spot / TWAP24 / mediana24 / clamp2 (spot within +-2%
   of TWAP24). Without a wick clamp2 equals spot to the cent on
   every path; TWAP/mediana charge a trend lag (crash
   US$ 320,433.30/320,436.62 vs spot US$ 323,097.62) and gain in
   volatile (US$ 60,187.73 vs US$ 58,200.46) — a mean-reversion
   bet, not precision. Wick -10% before a rally: spot
   US$ 44,311.05, clamp2 US$ 44,736.71. Wick -30% before a +80%
   ambush kills spot (frontier +70%), clamp2 keeps US$ 16,330.64;
   wick +30% before +90% makes spot best (US$ 28,880.07) by
   accidental deleveraging. Systematic -10% wick in volatile:
   spot US$ 53,893.73 vs clamp2 US$ 59,250.55. Wicks are stress
   grades, not measurements. Verdict: no pure TWAP/mediana anchor;
   clamp2 only after measuring the real anchor error with M9 and
   reconciling with the 1% divergence pause (Tese 4). Full
   analysis in `teses-radicais/T34_ancora-twap-clamp.md`; decision
   summary in `DECISOES_TESES_1_4_7.md` (Tese 34).
