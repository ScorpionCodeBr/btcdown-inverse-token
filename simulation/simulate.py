#!/usr/bin/env python3
"""
Simulation of BTCDOWN Inverse (-1x daily, with daily rebalancing).
Pure Python, stdlib only. Not investment advice.

Model (between rebalancings, valid for 1 period):
    NAV(P) = NAV0 * (2 - P / P0)
    NAV_return = - BTC_return  (in the period)
    DOWN_price = NAV / supply
    redemption_in_BTC = NAV / P     (for the position that deposited 1 BTC at the start)

Why NAV = 2*P0 - P (at the example's scale)?
The vault holds 1 BTC of collateral (long 1x) and opens a short of 2x the value.
Net = +1 - 2 = -1. In dollars, with NAV0 = P0 in the 1 BTC example:
    NAV = P (collateral) + 2*(P0 - P) (short profit)
        = 2*P0 - P.
Generalization: for a -Lx target, short = (1 + L) * NAV.

Daily rebalancing: at the end of each day the PnL is realized, P0 becomes the
current price and the short is readjusted to 2x the current NAV. This prevents
an accumulated BTC rise from zeroing the NAV, but creates volatility decay: in a
sideways, volatile market the NAV falls even with BTC ending at the same price.

Execution costs (scenarios 8-9, net return): the gross model above settles PnL
for free, like the mock adapter. On a real perp, realizing PnL means closing
and reopening (part of) the position, paying a position fee per side on the 2x
notional, plus borrow fees and price impact. The ``costs`` parameter models a
full daily settlement at Hyperliquid taker fees by default (0.045% per side,
i.e. 0.18% of the NAV per day) and can also price borrow and impact. Net NAV
is tracked alongside gross NAV so the same price path can be read both ways.
See simulation/README.md ("Execution costs").

Settlement frequency (scenarios 10-11, Tese 3): the same cost model, but the
settlement happens only every ``settle_every_n_days`` days, at Hyperliquid
maker fees (0.015% per side, i.e. 0.06% of the NAV per settlement). The gross
NAV is still marked to market daily — only the realization (and its cost)
is less frequent. Weekly maker settlement compounds to about -3.1% per year
and daily maker settlement to about -19.7% per year; the scenarios check
both numbers against the viability report's claims.

Positive funding (scenarios 12-13, Tese 5): the same sideways path, but the
short RECEIVES funding at the Hyperliquid baseline — +3 bps/day on the 2x
notional, i.e. +0.06% of the NAV per day, +21.9% per year simple
((1.0006)**365 - 1 = +24.5% compounded). That baseline is the report's
rounded-up version of the observed 2025 figure (+21.2%/year = 0.058%/day of
the NAV = 2.90 bps/day on the notional). Scenario 13 combines it with the
weekly maker settlement of scenario 10 — the report's combined account
(Teses 3+5): funding +0.06%/day minus a weekly 0.06% charge amortized over
7 days (+0.051%/day before decay). On a settlement day the two cancel
exactly, because both are 0.06% of the NAV at the start of the day.

Explicit rebalance fee (scenarios 14-15, Tese 9): the fee that pays for
the settlement costs left over after Teses 1 and 3, instead of pretending
the 0.10% flow fee covers the rebalance (it does not). Two forms, both
charged on the NET track only — the gross NAV is still the free-settlement
model, so the fee's drag is visible as the gap between gross and net:
an annual fee on the NAV (``annual_fee_bps`` per year, charged daily as
NAV_at_start_of_day * bps / 10_000 / 365) and a performance fee on
positive funding received (``funding_perf_fee_pct`` percent of the
funding credited that day, diverted to the reserve instead of the NAV).
Both are collected in ``reserve_usd``, the running total of what the fee
took — the money that would pay the settlement costs. Scenario 14 takes
20% of the funding received: 20% of the +21.9%/year simple baseline is
+4.38%/year into the reserve, against a weekly maker cost of -3.1%/year,
so the fee more than funds the rebalance. Scenario 15 charges a 1%/year
NAV fee on top of the same funding + weekly settlement: 1%/year funds
only about a third of the -3.1%/year weekly maker cost, so without funding
revenue the fee would have to be about 3.1%/year to fully pay for the
rebalance — the honest sizing of Tese 9.

Spot-loan hedge limit (scenarios 16-17, Tese 6): the same model with a
smaller short — ``short_multiple`` (default 2.0) is the short notional as
a multiple of the NAV, with BTC collateral: NAV(P) = NAV0 * (s + (1 - s)
* P / P0), so the net exposure is 1 - s. The -1x target needs s = 2
(collateral +1, short -2). A spot loan can only borrow up to the venue's
LTV — about 80% on Aave — so the biggest short it can fund is s = 0.8
and the net exposure stays +0.2x: the token still moves WITH BTC, it
does not invert. Scenario 16 is the -50% day with s = 0.8 (the token
LOSES 10% on a BTC crash); scenario 17 is the same sideways path as
scenario 3 with s = 0.8 (the token GAINS 0.73% on volatility, like a
+0.2x long). Both are gross — no costs, funding or fees — because the
point is the exposure sign, not the cost. The funding and settlement
costs also scale with ``short_multiple`` (the notional is s * NAV), so
the parameter is threaded through ``nav_after`` and
``daily_settlement_cost_usd``; with the default s = 2.0 every earlier
scenario is bit-identical.

Reference example (must match):
    BTC 90,000 -> 45,000 (-50%): NAV 90,000 -> 135,000, DOWN 100 -> 150,
    redemption of 1 deposited BTC = 135,000 / 45,000 = 3 BTC.
    BTC 90,000 -> 135,000 (+50%): NAV 90,000 -> 45,000, DOWN 100 -> 50,
    redemption = 45,000 / 135,000 = 0.33 BTC.

Realistic volatility and the full cost stack (scenarios 18-19): scenario 3's
sideways path swings +-10% every day — a high-volatility regime, not a
typical month — so its -8.77% in 10 days, and the -24.1% a month
extrapolated from it, overstate the decay a holder should expect in
ordinary conditions. At +-2% a day (stylized realistic daily moves: BTC
realized volatility of roughly 40-60% a year is about 2-3% a day) the same
30-day sideways window costs only about -1.17%. The decay is real — it is
the model, not the execution — but its size scales with the square of the
daily move, so the volatility regime matters more than the horizon.
Scenario 19 prices the full cost stack on that path: the taker fee plus a
borrow fee of 2 bps/day plus price impact of 2 bps (illustrative
sensitivity parameters, not venue quotes — the point is that the model now
prices them, where scenarios 8-9 priced only the position fee): 0.30% of
the NAV per day, -66.6% a year if settled in full every day, worse than
the -48.2% taker-only figure.

Intermediate volatility (scenarios 23-24): scenarios 3, 18 and 23 are the
same 30-day sideways idea at three daily moves — +-10%, +-2% and +-5% —
so the decay's square law is now measured at three points, not two: the
monthly decay is -1.17% at +-2%, -6.91% at +-5% and -24.06% at +-10%
(each 2-day cycle multiplies the NAV by (2 - 1.05) x (2 - 1/1.05) =
0.99524 at +-5%). Scenario 24 is the +-5% path NET of the same full
daily settlement stack as scenario 19: the decay is heavier than at +-2%
(-6.91% vs -1.17% gross), so the NET NAV ends below scenario 19's
(76,535.21 vs 81,276.09) — the full stack costs the same 0.30% of the NAV
per day on both paths, and the extra decay is pure volatility. Over its
30 days the +-5% path NET of the full stack loses -14.96%, more than the
+-10% path lost NET of taker-only costs in 10 days (-10.42%, scenario 8):
the longer horizon and the heavier stack outweigh the lighter decay.

Liquidation boundary (scenarios 20-22, adversarial review finding C1):
the gross model zeroes the NAV at +100% in one period — that is the
model's floor, not the liquidation. On a real perp the short is liquidated
much earlier, at about +50% in one period, because the margin is in
dollars: the short loses 2x the move, so at +50% the loss equals the whole
margin. The margin cannot be in wBTC to dodge this — on GMX v2 a short
takes stablecoin collateral (wBTC posted as margin is swapped to USDC)
and on Hyperliquid the margin asset is USDC as well, so on both candidate
venues the margin is fixed in dollars and does not appreciate with BTC.
(An earlier note in RELATORIO_VIABILIDADE.md argued the boundary was
~+98% by pricing the liquidation with wBTC margin via the GMX v2 SDK
formula; that premise does not apply to a short on GMX v2, so the note
was corrected — see the Adendo.) The boundary is per rebalance period:
a slower rise spread over days survives as long as no single period
exceeds it (a +60% rise over two days at +25.2% then +27.8% — 1.252 x
1.278 = +60.01% in total — leaves the
NAV at 48,605.04). The model uses +50% as the optimistic boundary;
maintenance margin and liquidation fees pull it slightly below. The LIQ
track in scenarios 20-22 applies the boundary to the gross model: once a
period's rise reaches it, the short is liquidated and the NAV is zero
from that day on, terminal.

USDC depeg and redemption-swap stress (scenarios 25-26, adversarial
review finding M6, Tese 11): the remaining M6 stress cases, both for the
USDC-collateral design — under it the whole NAV is in USDC, so a depeg
cuts the NAV by the depeg itself whatever BTC does (USDC traded at
$0.87 in March 2023: -13%), and redeeming in BTC means market-buying
wBTC with USDC at exit, so the swap cost scales with the redemption
multiple — in the +159% scenario the vault must buy 7.44x the deposited
BTC in a crash, when liquidity is thinnest. Scenario 25 holds BTC flat
and moves only the peg (1.00, then 0.87 for seven days, then 1.00
again): the PEG NAV falls to 78,300 and recovers in full — the loss is
only realized by redeeming during the depeg. Scenario 26 is scenario
4's path with a 100 bps stress impact on the exit swap: the SWAP
redemption is 7.3644 BTC instead of 7.4388, a 0.0744 BTC haircut
(US$ 2,334.37), 2.48x what the same 100 bps costs on scenario 1's
3 BTC redemption. The 100 bps is an illustrative stress assumption,
not a venue quote (10 bps costs 0.0074 BTC, 500 bps 0.3719 BTC).

T15 put vault (scenario 27, tese radical T15, integrated 2026-12-11):
the numbers are NOT computed by this script — they come from
``sim_t15_puts.py`` (Black-Scholes, deep in-the-money puts, strike
1.33x spot at roll, 30-day expiry, IV 60%, spread 50 bps on premium)
and are read back from its ``results_t15_puts.csv`` by
``print_t15_comparison()`` below. The put vault replaces the 2x perp
short with bought puts (delta -1x): it survives the +50% day (NAV
US$ 68,740, -23.62%, instead of the perp's LIQ zero) and the +100%
day (NAV US$ 85,592, -4.90%), but it stops being -1x on large
rallies — the convexity that saves the vault is the tracking error.
On a realistic sideways year it costs -20.65%/yr (theta -7.86%,
gamma +3.21%, execution -4.81%), far cheaper than daily perp
settlement (-54.20%/yr) but far dearer than the USDC weekly package
(~-7.6%/yr). Full table in ``teses-radicais/T15_opcoes-puts.md``.

T16 DLC vault (scenario 28, tese radical T16, integrated 2026-12-11):
the numbers are NOT computed by this script — they come from
``sim_t16_dlc.py`` (peer-to-peer Discreet Log Contract on Bitcoin L1:
vault locks 1 BTC, hedge provider locks C_p BTC, 7-day legs, payout
NAV(P)/P capped to the locked total, 5-of-7 FROST oracle set) and are
read back from its ``results_t16_dlc.csv`` by ``print_t16_comparison()``
below. The DLC replaces the 2x perp short with a pre-signed payout
contract: it survives the +50% day that liquidates the perp (NAV
US$ 45,000, exactly the model) and keeps the -1x promise exactly
inside the covered range, but the crash gain is capped by the locked
funds and compounds only weekly (S4: US$ 164,137 vs model
US$ 233,437), and at the SATD-default 3% APY premium it costs
-6.58%/yr of NAV. Full table in ``teses-radicais/T16_dlc-p2p.md``.

T17 monthly target (scenario 29, tese radical T17, integrated
2026-12-11): the numbers are NOT computed by this script — they come
from ``sim_t17_mensal.py`` (same NAV formula, NAV(P) = NAV0 * (2 -
P/P0), but re-anchored once per 30 days instead of every day, or at a
+-20% band in the M8 variant) and are read back from its
``results_t17_mensal.csv`` by ``print_t17_comparison()`` below. The
monthly target cuts execution drag to -0.72%/yr at maker (2x short),
cheaper than the USDC weekly package (-1.55%/yr), and kills intra-month
volatility decay entirely (sideways months end exactly flat, where the
daily token loses -1.17% at +-2% and -24.06% at +-10%) — but the
effective daily leverage drifts: -1.50x at +20% month-to-date, -0.375x
at -45%, and the +50% liquidation boundary becomes per month, not per
day, so a steady +2%/day rally liquidates the 2x vault on day 21
(M5). The 20% band variant (M8) survives the same rally at
US$ 42,875 with 3 settlements. Full table in
``teses-radicais/T17_alvo-mensal.md``.

T18 signal-based rebalancing (scenario 30, tese radical T18, integrated
2026-12-11): the numbers are NOT computed by this script — they come
from ``sim_t18_sinal.py`` (same NAV formula, but the vault re-anchors
only when 7-day BTC momentum crosses 5% — 10% in the strict variant —
with a 14-day backstop, instead of on a calendar) and are read back
from its ``results_t18_sinal.csv`` by ``print_t18_comparison()`` below.
In quiet sideways markets the signal sits still and avoids decay
(30 days at +-2%: NAV -0.06% vs -2.06% daily), but the 5% threshold
fires 136-146 times a year on the seeded paths (-4.00% to -4.29%/yr
execution drag vs the weekly package's -1.55%/yr); the strict 10%
variant beats weekly on cost in one seeded year (-1.16%/yr) and not
the other (-2.46%/yr). It does not move the C1 liquidation boundary:
a +45% single-day jump leaves NAV US$ 49,500 with or without the
signal. Full table in ``teses-radicais/T18_rebalanceamento-por-sinal.md``.

Path-correlated funding (scenario 31, M8 of the adversarial review,
disposed 2026-12-11): scenarios 7 and 12-15 charge funding as a
constant bps/day, but real funding follows the perp-spot premium,
which follows market direction — in a rally funding goes positive
and the short RECEIVES while losing; in a crash it goes negative
and the short PAYS while winning. Funding is a partial hedge of the
directional PnL. Scenario 31 models funding_bps/day = 1.53 + 300*r
(r = the day's BTC return; 1.53 bps/day is the 2026 baseline on the
notional, 300 bps per unit return is an illustrative sensitivity,
NOT calibrated — calibrating it is part of the M9 real-history
backtest) on three paths, against funding zero and the constant
+3 bps/day of scenarios 12-15. Crash -10%/day x10: correlated
funding takes US$ 7,947.60 back, NAV US$ 221,630.90 vs US$ 233,436.82
at zero and US$ 234,713.24 at constant +3 — the constant overstates
the crash gain. Rally +5%/day x10: correlated funding adds
US$ 2,422.03, NAV US$ 55,791.21 vs US$ 53,886.32 at zero — the short
is more resilient than the constant model says. Sideways scenario-3
path: US$ 83,039.95, above constant +3 (US$ 82,611.21), because the
+10% days pay +31.53 bps while the -9.09% days charge only
-25.74 bps. The funding baseline is a distribution, not a constant:
2026 mean 5.6%/yr on the notional with 20.1% of hours negative.

T19 paired UP/DOWN vault (scenario 32, tese radical T19, added
2026-12-11): the numbers are NOT computed by this script — they come
from ``sim_t19_pareado.py`` (a second token, UP, deposits on the long
side of the same vault; NAV_DOWN = NAV0*(2 - P/P0) per 7-day epoch,
NAV_UP = 2*NAV0 - NAV_DOWN in the stable 1:1 variant, or a 3 BTC pool
with a +2x UP in the BTC 1:2 variant) and are read back from its
``results_t19_pareado.csv`` by ``print_t19_comparison()`` below. No
external short: no venue, funding, margin, bridge (M7) or async
execution (Tese 4). Against the weekly USDC perp package the paired
vault saves only the maker drag (-1.55%/yr) and forfeits positive
funding (flat 28d: paired US$ 90,000 vs perp+funding US$ 90,277.94)
while avoiding negative funding in a crash (-10%/day x14: paired
US$ 208,402.23 vs perp+funding US$ 201,541.00). The binding constraint
is demand for the other side, and re-pairing is pro-cyclical: after a
-50% epoch only 33.3% of the DOWN pool re-pairs without new UP money.
Full analysis in ``teses-radicais/T19_vault-pareado-up-down.md``.

Dated futures instead of perp (scenario 33, tese radical T20,
quantifying Tese 13): cross-referenced from ``sim_t20_futuros.py`` /
``results_t20_futuros.csv`` by ``print_t20_comparison()`` below.
USDC collateral, 1x short, weekly steps over 52 weeks: the weekly
perp package (full settle 0.03% NAV + funding +5.6%/yr, the 2026
baseline) against a quarterly future with weekly delta adjustment
(maker 0.015% on the delta only, quarterly roll 0.03%, basis locked
at entry instead of floating funding) and the same future held
unadjusted for the quarter. At a neutral basis of +5.6%/yr the
delta-adjusted future ends the flat year at US$ 95,094.49 vs the
perp's US$ 93,708.98, with a break-even basis of +4.13%/yr — but
that gap is the full-settle fee the delta adjustment avoids, and a
perp can delta-adjust too, so the measured advantage is an artifact
of the package's cost model, not of futures. What futures really
buy is carry locked per quarter, paid with centralized-venue
custody. Full analysis in ``teses-radicais/T20_futuros-datados.md``.

Volatility-target leverage (scenario 34, tese radical T21):
cross-referenced from ``sim_t21_vol.py`` / ``results_t21_vol.csv``
by ``print_t21_comparison()`` below. Questions the fixed -1x target:
L = clip(3.5%/RMS(last 4 weekly returns), 0.25, 1.0) on the weekly
USDC package, against fixed L=1 and fixed L=0.5. Adapt wins only the
sustained violent sideways (US$ 79,088.18 vs 58,200.46 fixed-1 and
76,880.63 fixed-0.5) and pays with the crash (US$ 185,750.88 vs
323,097.62), dies on the week-1 +100% ambush like fixed-1 (fixed-0.5
survives with US$ 45,942.78) and is blind to a calm +2%/week trend
(L stays 1, US$ 32,812.03). The rule is symmetric — it cannot tell
good volatility (crash) from bad (sideways). Full analysis in
``teses-radicais/T21_alavancagem-por-volatilidade.md``.

Collateral yield (scenario 35, tese radical T22): cross-referenced
from ``sim_t22_yield.py`` / ``results_t22_yield.csv`` by
``print_t22_comparison()`` below. Questions idle collateral: the
collateral is the short's margin, so earning yield outside the venue
means segregating a fraction f, shrinking margin to (1-f)*NAV,
lowering the weekly liquidation boundary to +(1-f) and leaving a
floor of f*NAV after liquidation. At an illustrative y=4%/yr (not a
quote), SEG-0.5 ends the flat year at US$ 95,600.17 vs 93,708.98
base, but the break-even yield to zero the sideways year is
16.67%/yr on the segregated half (86.42%/yr volatile sideways) —
yield does not fix decay. The big effect is the floor: +100% week 1
leaves SEG-0.5 at US$ 47,767.02 while base and on-margin yield zero.
Full analysis in ``teses-radicais/T22_rendimento-do-colateral.md``.

Staggered tranches (scenario 36, tese radical T23): cross-referenced
from ``sim_t23_escalonado.py`` / ``results_t23_escalonado.csv`` by
``print_t23_comparison()`` below. Questions the single weekly anchor
of the section-10 package: split the vault into 7 tranches, each
rebalancing on a different weekday. Each tranche still settles once
a week (same proportional maker cost, 0.03% of NAV/week), but the
aggregate NAV exists daily, so mint/redeem can be daily instead of
the T+7 batch wait. Daily partial compounding wins in trends (crash
-3%/day x14: US$ 134,576.50 vs 133,082.89 weekly block; fast rally
+10%/day x7: 24,080.81 vs 4,900.21) and ties flat/sideways, but a
+100% one-day gap zeroes all 7 tranches together, phase luck is not
diversified (10-day cycle amplitude 7,594.33 vs 7,117.16), the
entrant buys average exposure (L_eff != 1) and fixed keeper/gas cost
is paid 7x per week. Full analysis in
``teses-radicais/T23_tranches-escalonadas.md``.

Numeraire (scenario 37, tese radical T24): cross-referenced from
``sim_t24_numerario.py`` / ``results_t24_numerario.csv`` by
``print_t24_comparison()`` below. Questions which numeraire the -1x
target is measured in: the package is -1x in USD but about -2x in
BTC near the anchor (a -10% BTC week redeems +22.22% in BTC, a +10%
week -18.18%). Anchoring redemption at exactly -1x in BTC makes the
weekly USD factor 1-r^2 (never gains in USD: -50% and +50% both end
at US$ 67,500) — a linear BTC accumulator, not a USD inverse token.
Its concave payoff cannot be held statically (delta zero at the
anchor); daily delta hedging super-replicates (discrete error
-0.5*V''*dP^2 > 0) and dies on a second +60% jump in the same week.
Full analysis in ``teses-radicais/T24_numerario-btc.md``.

Smoothing reserve (scenario 38, tese radical T25): cross-referenced
from ``sim_t25_reserva.py`` / ``results_t25_reserva.csv`` by
``print_t25_comparison()`` below. Retain part of good weeks' gains in
a cash reserve and spend it on bad weeks (SUAVE 30%/50%, FORTE
50%/100%) on the weekly package. Smoothing creates no money — totals
differ only by cash drag (volatile sideways US$ 62,373.44 vs
58,200.46; crash US$ 279,922.07 vs 323,097.62) — and the insurance
only exists for whoever already gained (week-1 +100% zeroes
everything; crash-then-ambush leaves US$ 54,971.93). Path order
matters at identical package results: that gap is cohort transfer.
Full analysis in ``teses-radicais/T25_reserva-suavizacao.md``.

Price band (scenario 39, tese radical T26): cross-referenced from
``sim_t26_banda.py`` / ``results_t26_banda.csv`` by
``print_t26_comparison()`` below. Re-anchor when BTC moves +/-band
from the anchor instead of by calendar (daily paths, 364 days).
Narrow bands are a regime bet and lose badly: +/-7% daily oscillation
makes BANDA-5 fire daily (US$ 15,996.94 vs package 73,799.63) and
+/-12% does the same to BANDA-10 (US$ 745.64 vs 47,654.81). A wide
band with the 7-day cap is a circuit breaker instead: BANDA-25 is
identical to the package on 11 of 14 paths and saves the fast
intraweek rally (+10%/day x7: US$ 37,745.54 vs 4,901.34). No age cap
never re-anchors in oscillation (US$ 95,013.00, 1 epoch) — the T17
extreme. A +100% gap zeroes every variant. Full analysis in
``teses-radicais/T26_banda-de-preco.md``.

Multi-venue split (scenario 40, tese radical T27): cross-referenced
from ``sim_t27_multivenue.py`` / ``results_t27_multivenue.csv`` by
``print_t27_comparison()`` below. Questions the single-venue premise
of the section-10 package: split the short 50/50 or 4x25% across
independent venues with segregated margin. Splitting buys severity,
not mean — expected loss is p of NAV for any split (linearity), and
with an illustrative fixed cost per venue the mean is strictly worse
(US$ 265.22/yr per extra venue at this NAV); P(total loss) falls
from p to p^2 (DIV-50) while P(any loss) rises from p to ~2p. A
one-venue failure zeroes UNICA and leaves DIV-50 at US$ 46,854.49
(flat) or US$ 161,548.81 (after the crash); systemic failure zeroes
every split; a 4-week halt in the double ambush kills the frozen
slice only. Full analysis in ``teses-radicais/T27_short-multivenue.md``.

Lending-loop short (scenario 41, tese radical T28): cross-referenced
from ``sim_t28_emprestimo.py`` / ``results_t28_emprestimo.csv`` by
``print_t28_comparison()`` below. Reopens Tese 6 under the section-10
package: with USDC collateral the short is 1x NAV, so borrowing BTC,
selling it and supplying the proceeds (the loop) reaches -1x — the
loop cap is E*LTV/(1-LTV), 4x NAV at illustrative LTV 80%. What bites
is the liquidation boundary (+60% per epoch for EMP-1.0 at
illustrative LT 80%, vs +100% for the perp package) and carry with
the sign flipped (net 2*y_s - y_b = +1%/yr illustrative vs +5.6%/yr
funding; flat EMP-1.0 US$ 89,497.38 vs package US$ 93,708.98).
Liquidation leaves a floor (the +70% ambush closes at US$ 28,800.00);
a +100% gap zeroes both. Full analysis in
``teses-radicais/T28_emprestimo-com-loop.md``.

Funding-gated exposure (scenario 42, tese radical T29): cross-referenced
from ``sim_t29_funding_gate.py`` / ``results_t29_funding_gate.csv`` by
``print_t29_comparison()`` below. Questions the always-on -1x premise
(the Tese 5 monitor, quantified): switch exposure off (GATE-0/GATE-10)
or halve it (MEIA) when trailing 4-week funding is negative. Flat with
-20%/yr funding the gate saves a lot (US$ 89,599.96 vs package
US$ 72,512.68), but funding is negative typically in the crash (M8) —
there the gate switches the hedge off (crash -10%/wk x13 at -20%
funding: gate0 US$ 101,280.89 vs package US$ 304,807.91; slow slide
gate0 US$ 93,199.22 vs US$ 224,928.53). It only wins in the perverse
regime (rally with negative funding) and loses whipsaw to its own lag
(13 toggles). Full analysis in ``teses-radicais/T29_funding-gate.md``.

Swing pricing / anti-dilution levy (scenario 43, tese radical T30):
cross-referenced from ``sim_t30_swing.py`` /
``results_t30_swing.csv`` by ``print_t30_comparison()`` below.
Questions the flat 0.05%-0.1% mint/redeem fee: unwinding a fraction
q of the vault costs claim*(s + k*q) (k illustrative), and under the
flat fee the part beyond the fee is socialised to whoever stays.
Small flows barely matter (10% stress redemption leaves stayers at
US$ 99.94/token; a 5%/week bleed for 52 weeks at US$ 99.32), but a
90% stress redemption leaves stayers at US$ 59.50 under flat vs
US$ 100.00 under swing (cap 1%: US$ 67.60), a 9x10% run leaves
US$ 95.56 vs US$ 100.00, and netting offsetting 50% mint/redeem in
the weekly batch saves the full US$ 1,965.00 gross cost. Swing
protects stayers but not the first-mover premium (99.40 vs
97.40/token in the run). Full analysis in
``teses-radicais/T30_swing-pricing.md``.

Front-running the rebalance (scenario 44, tese radical T31):
cross-referenced from ``sim_t31_frontrun.py`` /
``results_t31_frontrun.csv`` by ``print_t31_comparison()`` below.
Questions the predictable weekly batch: the delta trade is
deterministic (2*|r| of anchor NAV, NAV and price public), so cost
is modelled as N*(s + (i+f)*q) with s = 0.015% maker and i = f = 1%
illustrative (M4 decides; nothing bites at US$ 90k). Predictability
costs where the delta is large (volatile fixo US$ 56,846.91 vs
no-front-run ruler US$ 59,044.05, extraction US$ 1,301.53/yr;
+60% ambush single trade costs US$ 2,607.06), not where the clock is
exact (flat: all variants within US$ 5). Delayed defences
(aleat/twap7) beat even the ruler in volatile sideways
(US$ 61,684.55/US$ 62,818.53) and lose to fixo in every trend —
delay is a regime bet, not execution. Immediate defences buy what
they promise: privado between fixo and ruler everywhere, leilao
(RFQ, 0.10% illustrative spread) best at large q (ambush
US$ 38,041.87) and worst at small q (small sideways US$ 93,075.26,
below fixo). Full analysis in
``teses-radicais/T31_frontrun-rebalanceamento.md``.

Inverse contract, BTC margin (scenario 45, tese radical T32):
cross-referenced from ``sim_t32_inverso.py`` /
``results_t32_inverso.csv`` by ``print_t32_comparison()`` below.
Questions whether the +50% liquidation frontier (C1) is a property
of the design or of the margin currency: with a coin-margined
inverse perp (2x short, contracts in dollars, margin in BTC) the
equity in BTC is 2*P0/P - 1, whose dollar value is exactly the
model NAV 2*P0 - P, but it only zeroes at +100% (+98% at 1%
maintenance), not +50% -- the frontier doubles without switching
collateral to USDC. Without liquidation linear and inverse are the
same number (flat 97,567.75 both, same illustrative grades; inverse
funding is a different market, not quoted); a +60% ambush or
intra-week spike zeroes linear2 and leaves inverso2 at 39,152.99 /
97,567.75 (package 37,544.09 / 93,708.98); the USDC depeg path
hits only the package (81,526.81). Liquid inverse perps are mostly
centralised (custodial BTC margin) and none is quoted. Full
analysis in ``teses-radicais/T32_contrato-inverso.md``.

Contingent recapitalisation (scenario 46, tese radical T33):
cross-referenced from ``sim_t33_recap.py`` /
``results_t33_recap.csv`` by ``print_t33_comparison()`` below.
Questions whether the package frontier (+100% in a week = zero,
terminal) needs to be terminal: standby capital pre-committed in
escrow injects cash margin when equity falls to 25% of the weekly
anchor (+75% week), restoring equity to the anchor for newly
minted DOWN, WITHOUT resizing the short until the next weekly
batch -- the frontier extends to +175% and the original delta is
preserved, at 1.75x temporary leverage. Metric is the original
holder's 900 DOWN, not total NAV (fair injection dilutes the
fraction, not the price). Honest ruler is banda75 (re-anchor at
+75%, T26 family, no new capital). Grades illustrative: cap
US$ 90k, commitment fee 2%/yr on the cap, issuance discount
0%/20%. Without a trigger recap is pure drag (flat 91,872.85 vs
package/band 93,708.98); in every continuation the band beats
recap (+120%: band 17,479.99 vs recap fair 12,437.30, package
zero); recap only wins the spike that reverts (+120% intra-week,
flat close: fair 40,519.74, desc20 34,121.88, band 33,522.29);
+200% exhausts the cap and recap dies like the package while
the band survives. The standby buys distressed DOWN (a reversal
bet), it does not sell neutral insurance, and no provider is
quoted. Full analysis in
``teses-radicais/T33_recapitalizacao-contingente.md``.

Anchor reference price (scenario 47, tese radical T34):
cross-referenced from ``sim_t34_ancora.py`` /
``results_t34_ancora.csv`` by ``print_t34_comparison()`` below.
Questions whether the weekly anchor must be an instantaneous price:
the short notional is q = E/A, so an anchor error e = A/P0 - 1
(wick at the batch instant, illiquid hour) makes the whole week's
leverage L = 1/(1+e) -- under-hedge if e > 0, frontier +100%*(1+e)
instead of +100% if e < 0. Variants: spot, TWAP24, mediana24 and
clamp2 (spot clamped to +-2% around TWAP24). Without a wick clamp2
equals spot to the cent on every path, while TWAP/mediana charge a
trend lag (crash 320,433.30/320,436.62 vs spot 323,097.62) and gain
in volatile (60,187.73 vs 58,200.46) -- a mean-reversion bet, not
precision. A -30% wick before a +80% ambush kills spot (frontier
+70%) and leaves clamp2 at 16,330.64; a +30% wick before +90% makes
spot best (28,880.07) by accidental deleveraging. Wicks are stress
grades, not measurements; measure the real anchor error with M9 and
reconcile the 2% clamp with the 1% divergence pause (Tese 4). Full
analysis in ``teses-radicais/T34_ancora-twap-clamp.md``.

Keeper liveness (scenario 48, tese radical T35): cross-referenced
from ``sim_t35_keeper.py`` / ``results_t35_keeper.csv`` by
``print_t35_comparison()`` below. Questions whether the weekly batch
must happen on time: if the keeper misses, q freezes and leverage
drifts L = (1+r)/(1-r) from the anchor (+50% -> 3x), so the +100%
frontier is reached by compounding ordinary weeks (+50%/+50% kills
miss1, weekly keeps 23,477.69). Variants semanal / miss1 / flat1
(dead-man close) / bounty (permissionless rescue at an illustrative
0.1% of NAV) / atraso2 / atraso4 (chronic slip). Bounty is the only
defence preserving -1x; flat1 survives the ambush (84,257.40) by
being out of the market and loses in the crash; chronic slip is a
fortnightly/monthly product in disguise (volatile 94,703.54 vs
58,200.46). Failure probability not estimated -- conditional cost,
not expected risk. Full analysis in
``teses-radicais/T35_liveness-keeper.md``.

Asymmetric re-anchor (scenario 49, tese radical T36): cross-referenced
from ``sim_t36_assimetrica.py`` / ``results_t36_assimetrica.csv`` by
``print_t36_comparison()`` below. Questions whether the weekly batch
must re-anchor both ways: re-anchoring after a loss keeps the +100%
frontier, re-anchoring after a gain compounds it and exposes the
whole NAV to the rebound (frozen q after -50% leaves L = 0.333x,
frontier +300%). Variants simetrico / so_alta (re-anchor only after
BTC up weeks) / so_queda (only after down weeks) / alta_ou_4sem
(so_alta with a 4-week cap) / limiar (+5%/-8%, no time cap).
So_alta erases most decay (volatile 92,498.78 vs 58,200.46) and
halves the crash (158,806.90 vs 323,097.62) -- smaller exposure,
not efficiency; so_queda and limiar die in the slow +2%/wk rally
by compounding, like the chronic keeper miss of T35. Full analysis
in ``teses-radicais/T36_reancora-assimetrica.md``.

Transient cohorts (scenario 50, tese radical T37): cross-referenced
from ``sim_t37_coortes.py`` / ``results_t37_coortes.csv`` by
``print_t37_comparison()`` below. Questions whether a mid-epoch
entrant buys -1x: in the single fungible token they buy the drifted
leverage L_eff (entry after +50% -> 1.667x; after -50% -> 0.6x) and
dilute the incumbent toward 1x unasked. Variants fungivel /
transitoria (own anchor, merges into the fungible token at the next
re-anchor) / lote (wait for the batch, section-10 package) / vintage
(permanent cohort, costless ceiling). Continuation after +50%:
fungivel 15,757.18 vs transitoria 46,851.83; rebound after -50%:
fungivel 43,086.77 vs transitoria 9,450.95 -- dilution transfers
both ways. Full analysis in
``teses-radicais/T37_coortes-transitorias.md``.

Composability loop (scenario 51, tese radical T38): cross-referenced
from ``sim_t38_loop.py`` / ``results_t38_loop.csv`` by
``print_t38_comparison()`` below. Questions whether DOWN is a
terminal holding: a transferable ERC-20 can be looped as lending
collateral (borrow USDC, buy more DOWN), so the holder's frontier
collapses even though the vault's stays +100%/week -- at LTV 75%
(exposure -4x) liquidation triggers on a +11.76% BTC week, and
volatility decay alone takes loop75 to 445.45 in the volatile year
without any liquidation. Full analysis in
``teses-radicais/T38_loop-composabilidade.md``.

Portfolio hedge (scenario 52, tese radical T39): cross-referenced
from ``sim_t39_hedge.py`` / ``results_t39_hedge.csv`` by
``print_t39_comparison()`` below. Questions evaluating DOWN alone:
for a BTC holder who will not sell, the static hedge is a convex
bet (crash portfolio 345,974.42 on 180,000; rebound 99,687.39),
while the weekly-rebalanced full hedge reproduces selling
(181,059.08 in the crash) -- and needs cash buffer beyond the
hedge notional to buy back after rallies. Full analysis in
``teses-radicais/T39_hedge-carteira.md``.
"""


import csv
import os

P0 = 90_000.0
NAV0 = 90_000.0
SUPPLY = 900.0          # 1 deposited BTC generates 900 DOWN at US$ 100 each
DOWN0 = NAV0 / SUPPLY  # US$ 100

RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.csv")
T15_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t15_puts.csv")
T16_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t16_dlc.csv")
T17_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t17_mensal.csv")
T18_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t18_sinal.csv")
T19_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t19_pareado.csv")
T20_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t20_futuros.csv")
T21_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t21_vol.csv")
T22_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t22_yield.csv")
T23_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t23_escalonado.csv")
T24_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t24_numerario.csv")
T25_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t25_reserva.csv")
T26_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t26_banda.csv")
T27_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t27_multivenue.csv")
T28_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t28_emprestimo.csv")
T29_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t29_funding_gate.csv")
T30_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t30_swing.csv")
T31_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t31_frontrun.csv")
T32_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t32_inverso.csv")
T33_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t33_recap.csv")
T34_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t34_ancora.csv")
T35_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t35_keeper.csv")
T36_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t36_assimetrica.csv")
T37_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t37_coortes.csv")
T38_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t38_loop.csv")
T39_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t39_hedge.csv")
T40_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t40_desconto.csv")
T41_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t41_cesta.csv")
T42_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t42_corrida.csv")
T43_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t43_capacidade.csv")
T44_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t44_adl.csv")
T45_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t45_colateral_misto.csv")
T46_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t46_tranche_junior.csv")
T47_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t47_basis_mark.csv")
T48_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t48_prova_hedge.csv")
T49_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t49_oraculo_parado.csv")
T50_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t50_ponte_margem.csv")
T51_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t51_margem_manutencao.csv")
T52_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t52_doacao_direta.csv")
T53_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t53_custo_fixo_keeper.csv")
T54_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t54_depeg_colateral.csv")
T55_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t55_congelamento_emissor.csv")
T56_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t56_direitos_acessorios.csv")
T57_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t57_migracao_venue.csv")
T58_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t58_chave_owner.csv")
T59_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t59_down_perdido.csv")
T60_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t60_denominacao.csv")
T61_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t61_fase_ancora.csv")
T62_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t62_liquidez_amm.csv")
T63_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t63_fatiamento_taxa.csv")
T64_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t64_erro_oraculo_fronteira.csv")
T65_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t65_vault_zumbi.csv")
T66_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t66_realimentacao_fluxo.csv")
T67_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t67_governanca_supply_elastico.csv")
T68_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t68_down_colateral_loop.csv")
T69_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t69_hedge_receita.csv")
T70_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t70_dolar_sintetico.csv")
T71_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t71_hedge_cruzado.csv")
T72_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t72_variancia.csv")
T73_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t73_kelly.csv")
T74_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t74_reserva_antiliquidacao.csv")
T75_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t75_down_cdp.csv")
T76_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t76_short_down.csv")
T77_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t77_dca_down.csv")
T78_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t78_regras_saida.csv")
T79_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t79_lp_amm.csv")
T80_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t80_staking_taxas.csv")
T81_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t81_down_vs_put.csv")
T82_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t82_down_vs_perp.csv")
T83_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t83_down_call.csv")
T84_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t84_collar.csv")
T85_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t85_down_straddle.csv")
T86_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t86_down_strangle.csv")
T87_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t87_down_strangle_vendido.csv")
T88_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t88_iron_condor.csv")
T89_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t89_asas_assimetricas.csv")
T90_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t90_frequencia_reset.csv")
T91_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t91_reset_parcial.csv")
T92_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t92_lambda_assimetrico.csv")
T93_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t93_lambda_misto.csv")
T94_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t94_lambda_autocorrelacao.csv")
T95_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t95_lambda_adaptativo.csv")
T96_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t96_lambda_continuo.csv")
T97_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t97_lambda_rampa.csv")
T98_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t98_rampa_janela.csv")
T99_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results_t99_janela_dupla.csv")
T100_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t100_troca_markov.csv")
T101_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t101_duracoes_assimetricas.csv")
T102_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t102_forma_duracao.csv")
T103_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t103_janela_curta.csv")
T104_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t104_janela_minima.csv")
T105_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t105_custo_giro.csv")
T106_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t106_custo_fixo.csv")
T107_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t107_custo_combinado.csv")
T108_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t108_banda_delta.csv")
T109_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t109_gas_correlacionado.csv")
T110_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t110_espera_gas.csv")
T111_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t111_limiar_teto_espera.csv")
T112_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t112_limiar_baixo_espera.csv")
T113_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t113_banda_larga_casada.csv")
T114_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t114_largura_extrema_espera.csv")
T115_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t115_banda_teto_desvio.csv")
T116_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t116_reset_teto.csv")
T117_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t117_reset_parcial_teto.csv")
T118_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t118_piso_baixo_adaptativo.csv")
T119_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t119_residuo_adaptativo_fino.csv")
T120_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t120_reforco_banda.csv")
T121_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t121_largura_reforco.csv")
T122_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t122_teto_extremos.csv")
T123_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t123_residuo_banda.csv")
T124_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t124_residuo_absoluto.csv")
T125_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t125_residuo_absoluto_teto.csv")
T126_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t126_teto_alvo_absoluto.csv")
T127_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t127_custo_proporcional.csv")
T128_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t128_impacto_superlinear.csv")
T129_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t129_fracionamento_twap.csv")
T130_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t130_impacto_permanente.csv")
T131_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t131_impacto_raiz.csv")
T132_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t132_casamento_raiz.csv")
T133_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t133_expoente_impacto.csv")
T134_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t134_permanente_expoente.csv")
T135_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t135_p_fino.csv")
T136_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t136_casamento_alfa.csv")
T137_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t137_gamma_alfa.csv")
T138_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t138_n8_alfa.csv")
T139_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t139_n16_alfa.csv")
T140_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t140_gamma_fino.csv")
T141_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t141_n32_alfa.csv")
T142_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t142_interacao_m_gamma.csv")
T143_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t143_p_fino_gamma.csv")
T144_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t144_n64_alfa.csv")
T145_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t145_gamma_baixo.csv")
T146_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t146_p_fino_m.csv")
T147_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t147_gamma_muito_baixo.csv")
T148_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t148_m_fino_gamma.csv")
T149_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t149_gamma_zero.csv")
T150_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t150_n128_alfa.csv")
T151_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t151_rebate_maker.csv")
T152_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t152_c_taker_alto.csv")
T153_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t153_c_estresse.csv")
T154_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t154_c_estresse_w50.csv")
T155_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t155_c_estresse_curva_w.csv")
T156_RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "results_t156_c_estresse_w_quartos.csv")


def daily_settlement_cost_usd(nav_start, position_fee_bps_per_side=4.5,
                              borrow_bps_per_day=0.0, price_impact_bps=0.0,
                              short_multiple=2.0):
    """Cost of one full daily settlement, in USD, on a real perp.

    Realizing the day's PnL means closing the short and reopening it:
    two trades, each on the full short notional, each paying the position fee
    per side and price impact, plus the borrow fee accrued on the notional
    for the day. With Hyperliquid taker fees (0.045% per side, the default)
    and no borrow or impact, that is 2 * 2 * 0.045% = 0.18% of the NAV per
    day — (1 - 0.0018) ** 365 - 1 = -48.2% per year if settled in full every
    day. GMX v2 (0.05-0.07% per side) is 0.20-0.28% of the NAV per day
    (-51.8% to -64.1% per year). Maker fees (0.015% per side on Hyperliquid)
    are 0.06% of the NAV per day. The USDC->wBTC swap on realized short
    profit and the keeper fee are NOT in this model (see README.md
    "Limitations") — they are extra cost, not zero. ``short_multiple``
    (default 2.0) is the short notional as a multiple of the NAV — the
    -1x design; a smaller short (Tese 6, spot loan at 80% LTV: 0.8) pays
    proportionally less, because the notional it settles is smaller.
    """
    if nav_start <= 0.0:
        return 0.0
    notional = short_multiple * nav_start
    per_trade_bps = 2.0 * position_fee_bps_per_side + 2.0 * price_impact_bps
    return notional * per_trade_bps / 10_000.0 + notional * borrow_bps_per_day / 10_000.0


def nav_after(nav, p_prev, p_new, funding_bps_per_day=0.0, costs=None, fees=None,
              short_multiple=2.0):
    """NAV after 1 period, with rebalancing at the start of the period.

    NAV return = (1 - short_multiple) * BTC return. With the default
    short_multiple = 2.0 (BTC collateral, short of 2x the NAV) that is
    -1x: if BTC rises more than 100% in a period, the NAV goes to zero
    (floor at 0) — that is the model's floor, NOT the liquidation. On a
    real perp the short is liquidated at about +50% in a period (see
    scenarios 20-22 and the module docstring): the margin is in dollars
    (USDC) on both GMX v2 and Hyperliquid, so the short's loss of 2x the
    move equals the whole margin at +50%. The formula below is only valid
    while the short is alive, i.e. while the period's rise stays below
    that boundary. A smaller short
    (Tese 6: a spot loan at 80% LTV funds at most 0.8x) leaves a net LONG
    exposure of 1 - 0.8 = +0.2x — the token moves with BTC, it does not
    invert. The NAV factor is s + (1 - s) * p_new / p_prev, which is
    2 - p_new / p_prev at s = 2.0.

    Returns (new_nav, fee_usd): ``fee_usd`` is what the explicit rebalance
    fee (Tese 9, ``fees``) took that day — the annual NAV fee plus the
    performance-fee slice of positive funding — and goes to the reserve,
    not to holders. Without ``fees`` it is 0.0.

    Funding (optional, in basis points per day, default 0): the short
    notional is 2x the NAV at the start of the day, so the funding settled
    that day is ``funding_bps_per_day / 10_000 * 2 * nav``. Positive rate =
    the short receives funding (NAV up); negative rate = the short pays
    (NAV down) — the same sign convention as the vault's ``settleFunding``,
    where funding > 0 adds to the NAV. Funding paid that exceeds the NAV
    zeroes it (floor at 0), like in the vault. If the NAV is already zero
    (terminal vault), funding no longer touches it: in the vault, realized
    funding with no holders goes to the insurance fund instead. When
    ``fees`` carries ``funding_perf_fee_pct``, that percent of POSITIVE
    funding is diverted to the reserve instead of being credited to the
    NAV — negative funding (the short pays) is never sliced, because
    there is nothing to take a performance fee from.

    ``costs`` (optional dict, see ``daily_settlement_cost_usd``): when given,
    the full daily settlement cost is deducted after the price move and the
    funding, on the NAV at the start of the day. Costs that exceed the NAV
    zero it (floor at 0), like funding. The cost is charged on the gross
    NAV — it is the price of realizing that day's PnL, whether the day
    ended up or down.

    ``fees`` (optional dict, Tese 9): ``annual_fee_bps`` is an annual fee
    on the NAV, charged daily as ``nav * bps / 10_000 / 365`` after the
    price move, the funding and the settlement cost, on the NAV at the
    start of the day; ``funding_perf_fee_pct`` diverts that percent of
    positive funding to the reserve (see above). Both are floored at zero
    like funding and costs, and neither is charged on a terminal (zero)
    NAV.
    """
    if p_prev <= 0 or p_new < 0:
        raise ValueError("prices must be positive")
    factor = short_multiple + (1.0 - short_multiple) * p_new / p_prev
    new_nav = max(0.0, nav * factor)
    fee_usd = 0.0
    if funding_bps_per_day and new_nav > 0.0:
        funding_usd = funding_bps_per_day / 10_000.0 * short_multiple * nav
        if fees and fees.get("funding_perf_fee_pct") and funding_usd > 0.0:
            diverted = funding_usd * fees["funding_perf_fee_pct"] / 100.0
            funding_usd -= diverted
            fee_usd += diverted
        new_nav = max(0.0, new_nav + funding_usd)
    if costs and new_nav > 0.0:
        new_nav = max(0.0, new_nav - daily_settlement_cost_usd(
            nav, short_multiple=short_multiple, **costs))
    if fees and fees.get("annual_fee_bps") and new_nav > 0.0:
        annual = nav * fees["annual_fee_bps"] / 10_000.0 / 365.0
        charged = min(annual, new_nav)
        new_nav -= charged
        fee_usd += charged
    return new_nav, fee_usd


def run_series(name, prices, funding_bps_per_day=0.0, costs=None,
               settle_every_n_days=1, fees=None, short_multiple=2.0,
               liquidation_boundary=None, peg=None,
               redemption_swap_bps=0.0):
    """Runs a price series. Returns (name, rows, funding_bps_per_day, costs,
    settle_every_n_days, fees, short_multiple, liquidation_boundary, peg,
    redemption_swap_bps).

    Rows are (day, price, nav, down, redeem_btc, net_nav, net_down,
    net_redeem_btc, reserve_usd, liq_nav, peg_nav, swap_nav). ``nav``/``down``/``redeem_btc`` are the gross model
    (free settlement, like the mock); ``net_*`` is the same price path with
    the settlement cost deducted (see ``nav_after``). Without ``costs`` the
    net columns equal the gross ones. ``settle_every_n_days`` (default 1)
    charges the settlement cost only on days that are multiples of it —
    the gross NAV is still marked to market every day; only the realization
    of PnL (and its cost) is less frequent. Day 0 never settles.
    ``fees`` (optional dict, Tese 9, see ``nav_after``) is charged on the
    NET track only, every day — the gross NAV never pays it, so the fee's
    drag is the gap between the gross and net columns. ``reserve_usd`` is
    the running total of what the fee took (0.0 without ``fees``): the
    money that would pay the settlement costs. ``short_multiple`` (default
    2.0) is the short notional as a multiple of the NAV — the -1x design;
    a smaller short (Tese 6, spot loan at 80% LTV: 0.8) changes the NAV
    itself, because the net exposure becomes 1 - short_multiple.
    ``liquidation_boundary`` (optional, C1 — see the module docstring) is
    the largest rise in one period, as a fraction (0.50 = +50%), that the
    short survives: the short loses ``short_multiple`` times the move, so
    at a rise of ``1 / short_multiple`` the loss equals the whole margin
    and the position is liquidated. ``liq_nav`` is the gross model with
    that boundary applied — once a period's rise reaches it, the short is
    liquidated and ``liq_nav`` is zero from that day on, terminal. Without
    a boundary ``liq_nav`` equals the gross NAV.
    ``peg`` (optional, M6 — see the module docstring) is the USDC price in
    USD, one value per day (same length as ``prices``): under the Tese 11
    USDC-collateral design the whole NAV is in USDC, so its true USD
    value is the gross NAV times the peg. ``peg_nav`` is that value
    (without a peg it equals the gross NAV). ``redemption_swap_bps``
    (optional, M6, default 0.0) is the market impact of the exit swap in
    basis points: under Tese 11, redeeming in BTC means the vault
    market-buys wBTC with USDC at exit, so the swap takes that fraction
    of the NAV. ``swap_nav`` is the gross NAV after that haircut (without
    a swap it equals the gross NAV).
    """
    if peg is not None and len(peg) != len(prices):
        raise ValueError("peg must have one value per day, like prices")
    pegs = peg if peg is not None else [1.0] * len(prices)
    swap_factor = 1.0 - redemption_swap_bps / 10_000.0
    rows = [(0, prices[0], NAV0, DOWN0, NAV0 / prices[0], NAV0, DOWN0, NAV0 / prices[0], 0.0, NAV0, NAV0 * pegs[0], NAV0 * swap_factor)]
    nav = NAV0
    net_nav = NAV0
    liq_nav = NAV0
    liquidated = False
    reserve = 0.0
    for day in range(1, len(prices)):
        nav, _ = nav_after(nav, prices[day - 1], prices[day], funding_bps_per_day,
                           short_multiple=short_multiple)
        day_costs = costs if (costs and day % settle_every_n_days == 0) else None
        net_nav, day_fee = nav_after(net_nav, prices[day - 1], prices[day],
                                     funding_bps_per_day, day_costs, fees,
                                     short_multiple=short_multiple)
        reserve += day_fee
        if liquidation_boundary is not None:
            if liquidated or prices[day] / prices[day - 1] >= 1.0 + liquidation_boundary:
                liquidated = True
                liq_nav = 0.0
            else:
                liq_nav, _ = nav_after(liq_nav, prices[day - 1], prices[day],
                                       short_multiple=short_multiple)
        rows.append((day, prices[day], nav, nav / SUPPLY,
                     nav / prices[day] if prices[day] else 0.0,
                     net_nav, net_nav / SUPPLY,
                     net_nav / prices[day] if prices[day] else 0.0,
                     reserve, liq_nav, nav * pegs[day], nav * swap_factor))
    return name, rows, funding_bps_per_day, costs, settle_every_n_days, fees, short_multiple, liquidation_boundary, peg, redemption_swap_bps


def print_scenario(name, rows, funding_bps_per_day=0.0, costs=None,
                   settle_every_n_days=1, fees=None, short_multiple=2.0,
                   liquidation_boundary=None, peg=None,
                   redemption_swap_bps=0.0):
    print(f"\n== {name} ==")
    if short_multiple != 2.0:
        print(f"Short: {short_multiple:.1f}x the NAV (spot-loan hedge, Tese 6) — "
              f"net exposure {1.0 - short_multiple:+.1f}x, NOT inverse")
    if funding_bps_per_day:
        print(f"Funding: {funding_bps_per_day:+.2f} bps/day on the 2x short notional "
              f"({'+' if funding_bps_per_day > 0 else ''}means the short "
              f"{'receives' if funding_bps_per_day > 0 else 'pays'} funding)")
    if fees:
        parts = []
        if fees.get("annual_fee_bps"):
            parts.append(f"annual fee {fees['annual_fee_bps'] / 100:.2f}%/year on the NAV "
                         f"({fees['annual_fee_bps'] / 365:.4f} bps/day)")
        if fees.get("funding_perf_fee_pct"):
            parts.append(f"performance fee {fees['funding_perf_fee_pct']:.0f}% of positive funding received")
        print(f"Explicit rebalance fee (Tese 9): {'; '.join(parts)} — diverted to the reserve, not to holders")
    if costs:
        daily_cost = daily_settlement_cost_usd(NAV0, **costs)
        cost_frac = daily_cost / NAV0
        if settle_every_n_days == 1:
            freq = "every day"
        else:
            freq = f"every {settle_every_n_days} days"
        print(f"Execution costs: settlement {freq}, "
              f"{costs.get('position_fee_bps_per_side', 4.5) / 100:.3f}% position fee per side"
              f"{', borrow ' + str(costs['borrow_bps_per_day']) + ' bps/day' if costs.get('borrow_bps_per_day') else ''}"
              f"{', price impact ' + str(costs['price_impact_bps']) + ' bps' if costs.get('price_impact_bps') else ''}"
              f" — {cost_frac * 100:.2f}% of the NAV per settlement, "
              f"{((1 - cost_frac) ** (365 / settle_every_n_days) - 1) * 100:+.1f}% per year at this frequency")
    if liquidation_boundary is not None:
        print(f"Liquidation boundary (C1): a rise of {liquidation_boundary * 100:.0f}% in one "
              f"period liquidates the short — the margin is in USDC, so a "
              f"{short_multiple:.0f}x short loses the whole margin at "
              f"+{100 / short_multiple:.0f}%. LIQ NAV is the gross NAV with that boundary applied")
    if peg is not None:
        print("USDC peg (Tese 11, M6): the whole NAV is in USDC, so its true USD value "
              "is NAV x peg — USDC traded at $0.87 in March 2023. PEG NAV is the "
              "gross NAV with the peg applied")
    if redemption_swap_bps:
        print(f"Redemption swap (Tese 11, M6): redeeming in BTC means the vault "
              f"market-buys wBTC with USDC at exit — {redemption_swap_bps:.0f} bps of "
              f"the NAV, an illustrative stress impact, not a venue quote. SWAP NAV "
              f"is the gross NAV after that haircut")
    print(f"{'day':>3} | {'BTC (US$)':>12} | {'NAV (US$)':>12} | {'DOWN (US$)':>11} | {'redemption (BTC)':>13}", end="")
    if costs:
        print(f" | {'NET NAV (US$)':>12} | {'NET DOWN (US$)':>11} | {'NET redemption':>13}", end="")
    if fees:
        print(f" | {'reserve (US$)':>12}", end="")
    if liquidation_boundary is not None:
        print(f" | {'LIQ NAV (US$)':>12} | {'LIQ DOWN (US$)':>11} | {'LIQ redemption':>13}", end="")
    if peg is not None:
        print(f" | {'PEG NAV (US$)':>12} | {'PEG DOWN (US$)':>11} | {'PEG redemption':>13}", end="")
    if redemption_swap_bps:
        print(f" | {'SWAP NAV (US$)':>12} | {'SWAP DOWN (US$)':>11} | {'SWAP redemption':>13}", end="")
    print()
    print("-" * (63 + (47 if costs else 0) + (15 if fees else 0) + (47 if liquidation_boundary is not None else 0) + (47 if peg is not None else 0) + (47 if redemption_swap_bps else 0)))
    for day, price, nav, down, redeem, net_nav, net_down, net_redeem, reserve, liq_nav, peg_nav, swap_nav in rows:
        print(f"{day:>3} | {price:>12,.2f} | {nav:>12,.2f} | {down:>11,.2f} | {redeem:>13,.4f}", end="")
        if costs:
            print(f" | {net_nav:>12,.2f} | {net_down:>11,.2f} | {net_redeem:>13,.4f}", end="")
        if fees:
            print(f" | {reserve:>12,.2f}", end="")
        if liquidation_boundary is not None:
            print(f" | {liq_nav:>12,.2f} | {liq_nav / SUPPLY:>11,.2f} | {(liq_nav / price if price else 0.0):>13,.4f}", end="")
        if peg is not None:
            print(f" | {peg_nav:>12,.2f} | {peg_nav / SUPPLY:>11,.2f} | {(peg_nav / price if price else 0.0):>13,.4f}", end="")
        if redemption_swap_bps:
            print(f" | {swap_nav:>12,.2f} | {swap_nav / SUPPLY:>11,.2f} | {(swap_nav / price if price else 0.0):>13,.4f}", end="")
        print()
    first = rows[0]
    last = rows[-1]
    print(f"BTC change: {(last[1] / first[1] - 1) * 100:+.2f}% | "
          f"NAV/DOWN change: {(last[2] / first[2] - 1) * 100:+.2f}% | "
          f"Final redemption: {last[4]:.4f} BTC per 1 deposited BTC")
    if costs:
        print(f"NET (after execution costs): NAV/DOWN change: "
              f"{(last[5] / first[5] - 1) * 100:+.2f}% | "
              f"Final redemption: {last[7]:.4f} BTC per 1 deposited BTC")
    if fees:
        print(f"Reserve (explicit rebalance fee collected): US$ {last[8]:,.2f} "
              f"({last[8] / first[2] * 100:.2f}% of the initial NAV)")
    if liquidation_boundary is not None:
        print(f"LIQ (after the liquidation boundary): NAV/DOWN change: "
              f"{(last[9] / first[9] - 1) * 100:+.2f}% | "
              f"Final redemption: {(last[9] / last[1] if last[1] else 0.0):.4f} BTC per 1 deposited BTC")
        if last[9] == 0.0 and last[2] > 0.0:
            print("LIQ NAV is zero — the short was liquidated in this period: the gross NAV "
                  "is the model's number only; on a real perp the vault is terminal here.")
    if peg is not None:
        print(f"PEG (true USD value at the USDC peg): NAV/DOWN change: "
              f"{(last[10] / first[10] - 1) * 100:+.2f}% | "
              f"Final redemption: {(last[10] / last[1] if last[1] else 0.0):.4f} BTC per 1 deposited BTC")
    if redemption_swap_bps:
        print(f"SWAP (after the exit swap): NAV/DOWN change: "
              f"{(last[11] / first[11] - 1) * 100:+.2f}% | "
              f"Final redemption: {(last[11] / last[1] if last[1] else 0.0):.4f} BTC per 1 deposited BTC")
        print(f"Exit-swap haircut: {last[4] - last[11] / last[1]:.4f} BTC per 1 deposited BTC "
              f"(US$ {last[2] - last[11]:,.2f}, {redemption_swap_bps:.0f} bps of the NAV)")
    if last[2] == 0.0:
        print("NAV is zero — the vault is terminal: DOWN is worthless, "
              "redemption is 0 BTC, and no later rebalance can recover it.")


def print_t15_comparison():
    """Scenario 27 — T15 put vault vs the perp, cross-referenced.

    The T15 numbers are NOT computed here: they come from
    ``sim_t15_puts.py`` (Black-Scholes deep ITM puts, strike 1.33x
    spot at roll, 30-day expiry, IV 60%, spread 50 bps on premium)
    and are read back from its ``results_t15_puts.csv``. If that file
    is absent (the T15 script was never run) print a note and return
    — the perp scenarios above are unaffected. Full analysis in
    ``teses-radicais/T15_opcoes-puts.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 15).
    """
    print("\n== Scenario 27 — T15: inverse via bought BTC puts instead of a 2x perp short ==")
    print("Put vault (T15-B, deep ITM puts) vs the perp on the same paths. Source:")
    print("sim_t15_puts.py / results_t15_puts.csv — cross-referenced here, not recomputed.")
    try:
        with open(T15_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {r["scenario"].split(" — ")[0]: r for r in csv.DictReader(f)}
    except FileNotFoundError:
        print("results_t15_puts.csv not found — run sim_t15_puts.py to generate it.")
        return
    wanted = [
        ("T15-B-1", "BTC -50% in 1 day"),
        ("T15-B-2", "BTC +50% in 1 day"),
        ("T15-B-6", "BTC +100% in 1 day"),
        ("T15-B-S365", "Sideways +-2%, 365 days"),
        ("T15-B-F365", "Flat, 365 days (pure theta + rolls)"),
        ("T15-A-S365", "ATM puts, sideways 365 days (REJECTED variant)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t15_puts.csv: {', '.join(missing)} — re-run sim_t15_puts.py.")
        return
    print(f"{'path':<38} | {'T15 NAV':>12} | {'perp gross':>12} | {'perp net':>12} | {'T15 redeem':>10}")
    print("-" * 100)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | {float(r['final_nav_usd']):>12,.2f} | "
              f"{float(r['perp_gross_usd']):>12,.2f} | {float(r['perp_net_usd']):>12,.2f} | "
              f"{float(r['final_redeem_btc']):>10.4f}")
    s365 = rows["T15-B-S365"]
    print(f"Sideways-year cost split (T15-B-S365): theta US$ {float(s365['cum_theta_usd']):,.2f}, "
          f"gamma US$ {float(s365['cum_gamma_usd']):+,.2f}, execution US$ "
          f"{float(s365['cum_costs_usd']):,.2f} — net hedge P&L "
          f"US$ {float(s365['cum_theta_usd']) + float(s365['cum_gamma_usd']) - float(s365['cum_costs_usd']):,.2f}.")
    print("Read it as asymmetry: the put vault survives every rally that liquidates the perp,")
    print("and that survival IS the tracking error — -23.62% instead of -50% on the +50% day,")
    print("-4.90% instead of -100% on the +100% day. It is -1x on crashes and small moves only.")


def print_t16_comparison():
    """Scenario 28 — T16 DLC vault vs the perp, cross-referenced.

    The T16 numbers are NOT computed here: they come from
    ``sim_t16_dlc.py`` (peer-to-peer Discreet Log Contract on Bitcoin
    L1: vault locks 1 BTC, provider locks C_p BTC, 7-day legs, payout
    NAV(P)/P capped to the locked total, 5-of-7 FROST oracle set over a
    1-hour TWAP) and are read back from the first section of its
    ``results_t16_dlc.csv`` (price paths). The file has later sections
    with different headers, so reading stops at the first row that is
    not a price path. If the file is absent print a note and return —
    the perp scenarios above are unaffected. Full analysis in
    ``teses-radicais/T16_dlc-p2p.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 16).
    """
    print("\n== Scenario 28 — T16: inverse via a peer-to-peer DLC instead of a 2x perp short ==")
    print("DLC vault (T16, C_p = 2 BTC, 7-day legs) vs the model and the perp LIQ on the same")
    print("paths. Source: sim_t16_dlc.py / results_t16_dlc.csv — cross-referenced here, not recomputed.")
    try:
        with open(T16_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("scenario") or "").strip()
                if not key or key.startswith("provider_collateral"):
                    break
                rows[key.split(" ")[0]] = r
    except FileNotFoundError:
        print("results_t16_dlc.csv not found — run sim_t16_dlc.py to generate it.")
        return
    wanted = [
        ("S1", "BTC -50% in 1 day"),
        ("S2", "BTC +50% in 1 day"),
        ("S3", "Sideways +-10%, 10 days"),
        ("S4", "BTC -10%/day x10 (crash)"),
        ("S5", "BTC +60%/day x2"),
        ("S6", "BTC +100% in 1 day"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t16_dlc.csv: {', '.join(missing)} — re-run sim_t16_dlc.py.")
        return
    print(f"{'path':<28} | {'model NAV':>12} | {'DLC (2x)':>12} | {'DLC (2.2x)':>12} | {'perp LIQ':>12}")
    print("-" * 90)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<28} | {float(r['model_nav_usd']):>12,.2f} | "
              f"{float(r['dlc_nav_cp2_usd']):>12,.2f} | {float(r['dlc_nav_cp2.2_usd']):>12,.2f} | "
              f"{float(r['perp_liq_nav_usd']):>12,.2f}")
    print("Read it as a trade, not a free win: the DLC survives the +50% day (S2, NAV US$ 45,000)")
    print("that liquidates the perp and keeps -1x exact inside the covered range, but the crash")
    print("gain is capped and compounds only weekly (S4: US$ 164,137 vs model US$ 233,437), and")
    print("two +60% days inside one leg still zero it (S5). At the SATD-default 3% APY premium")
    print("the DLC costs -6.58%/yr of NAV (premium 6.00% + on-chain 0.58%); the breakeven premium")
    print("vs the section-10 package is -5.11% APY — the provider would have to PAY the vault.")


def print_t17_comparison():
    """Scenario 29 — T17 monthly -1x target vs the daily-rebalanced token.

    The T17 numbers are NOT computed here: they come from
    ``sim_t17_mensal.py`` (same NAV formula, NAV(P) = NAV0 * (2 - P/P0),
    re-anchored once per 30 days instead of every day; M8 re-anchors at
    a +-20% band; M5-1x is the same rally with a 1x short on USDC
    collateral, boundary +100%/month; M9 adds 2026 funding at +1.53
    bps/day) and are read back from its ``results_t17_mensal.csv``.
    If the file is absent print a note and return — the perp scenarios
    above are unaffected. Full analysis in
    ``teses-radicais/T17_alvo-mensal.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 17).
    """
    print("\n== Scenario 29 — T17: monthly -1x target instead of daily (rebalance 1x/month) ==")
    print("Monthly-target NAV (T17) vs the daily-rebalanced token on the same 30-day paths.")
    print("Source: sim_t17_mensal.py / results_t17_mensal.csv — cross-referenced here, not recomputed.")
    try:
        with open(T17_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("scenario") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t17_mensal.csv not found — run sim_t17_mensal.py to generate it.")
        return
    wanted = [
        ("M1", "Sideways +-2%, 30 days"),
        ("M2", "Sideways +-5%, 30 days"),
        ("M3", "Sideways +-10%, 30 days"),
        ("M4", "BTC -2%/day x30 (crash)"),
        ("M5", "BTC +2%/day x30 (rally, 2x)"),
        ("M5-1x", "Same rally, 1x short (USDC)"),
        ("M6", "V-shape -30%, back flat"),
        ("M7", "BTC +1.25%/day x30 (+45%)"),
        ("M8", "Rally + 20% band (3 settles)"),
        ("M9", "Sideways +-2% + funding 2026"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t17_mensal.csv: {', '.join(missing)} — re-run sim_t17_mensal.py.")
        return
    print(f"{'path':<30} | {'BTC':>7} | {'monthly NAV':>12} | {'daily NAV':>12} | {'LIQ monthly':>12} | {'days out':>8}")
    print("-" * 104)
    for key, label in wanted:
        r = rows[key]
        liq = f"{float(r['liq_nav_usd']):>12,.2f}"
        if r["liquidated"] == "1":
            liq += f" (LIQ d{r['liq_day']})"
        print(f"{label:<30} | {float(r['btc_change_pct']):>+6.2f}% | "
              f"{float(r['monthly_nav_usd']):>12,.2f} | {float(r['daily_nav_usd']):>12,.2f} | "
              f"{liq} | {r['days_outside']:>8}")
    print("Execution drag (maker): monthly 2x -0.72%/yr, monthly 1x (USDC) -0.36%/yr — cheaper")
    print("than the USDC weekly package (-1.55%/yr). But the promise drifts: the monthly token is")
    print("-1x only at month-end (M4 pays +45.45% where daily compounding pays +81.14%; M7 loses")
    print("-45.16% where daily loses -31.43%), and a steady +2%/day rally liquidates the 2x vault")
    print("on day 21 (M5) — the +50% boundary is per month, not per day. The 20% band (M8)")
    print("survives at US$ 42,875 with 3 settlements. Borrow is time-based and is NOT saved by")
    print("monthly rebalancing (2 bps/day = -13.59%/yr on its own); funding at the 2026 rate pays")
    print("for the monthly settlement ~15x over (M9: +US$ 826.20 funding, NET US$ 90,772.20).")


def print_t18_comparison():
    """Scenario 30 — T18 signal-based rebalancing vs calendar schemes.

    The T18 numbers are NOT computed here: they come from
    ``sim_t18_sinal.py`` (same NAV formula, NAV(P) = NAV0 * (2 - P/P0),
    but re-anchored only when |7-day momentum| >= 5% — 10% in the
    strict T18-S variant — with a 14-day backstop; USDC maker cost
    0.03%/settlement, funding zero) and are read back from its
    ``results_t18_sinal.csv``. If the file is absent print a note and
    return — the perp scenarios above are unaffected. Full analysis in
    ``teses-radicais/T18_rebalanceamento-por-sinal.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 18).
    """
    print("\n== Scenario 30 — T18: signal-based rebalancing (7d momentum) vs calendar ==")
    print("Signal NAV (T18 5% / T18-S 10%) vs daily and weekly on the same paths.")
    print("Source: sim_t18_sinal.py / results_t18_sinal.csv — cross-referenced here, not recomputed.")
    try:
        with open(T18_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("path") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t18_sinal.csv not found — run sim_t18_sinal.py to generate it.")
        return
    wanted = [
        ("T18-A", "Sideways +-10%, 10 days"),
        ("T18-B", "Sideways +-2%, 30 days"),
        ("T18-C", "Sideways +-5%, 30 days"),
        ("T18-D", "Crash -10%/day, 10 days"),
        ("T18-E", "Whipsaw spike +8%, back"),
        ("T18-F", "Slow rally +3%/day x5"),
        ("T18-G", "Ambush +45% in 1 day"),
        ("T18-H", "Seeded year, sigma 2%/day"),
        ("T18-I", "Seeded year, regimes"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t18_sinal.csv: {', '.join(missing)} — re-run sim_t18_sinal.py.")
        return
    print(f"{'path':<28} | {'daily NAV':>12} | {'weekly NAV':>12} | {'T18 NAV (reb)':>18} | {'T18-S NAV (reb)':>18}")
    print("-" * 104)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<28} | {float(r['daily_nav_usd']):>12,.2f} | "
              f"{float(r['weekly_nav_usd']):>12,.2f} | "
              f"{float(r['t18_nav_usd']):>12,.2f} ({r['t18_reb']:>3}) | "
              f"{float(r['t18s_nav_usd']):>12,.2f} ({r['t18s_reb']:>3})")
    print("Read it as regime-dependent: in quiet sideways the signal sits still and wins")
    print("(T18-B: -0.06% in 30 days vs -2.06% daily, 2 settlements), and in trends it")
    print("tracks better than weekly (crash +102.31% vs +93.35%; regime year -8.44% vs")
    print("-37.46%). But the 5% threshold fires 136-146x/year on the seeded paths")
    print("(-4.00% to -4.29%/yr drag vs weekly -1.55%/yr); strict 10% beats weekly on")
    print("cost in one seeded year (-1.16%/yr, 39 fires) and not the other (-2.46%/yr,")
    print("83 fires). Structural limits: 11 of 12 fires whipsawed at +-5% sideways,")
    print("blind for the first 6 days of a trend (-21.79% behind daily on crash day 7),")
    print("and a +45% jump day leaves NAV US$ 49,500 with or without the signal — the")
    print("C1 liquidation boundary does not move. Verdict in the thesis: do not adopt")
    print("as written; the real-history backtest (M9) decides the strict variant.")


def print_m8_correlated_funding():
    """Scenario 31 — path-correlated funding (M8, adversarial review).

    Funding_bps/day = 1.53 + 300*r, r = the day's BTC return. The
    1.53 bps/day intercept is the 2026 baseline on the notional
    (5.6%/yr, 20.1% of hours negative — a distribution, not a
    constant); the 300 bps-per-unit-return slope is an illustrative
    sensitivity, not calibrated (that is M9 backtest work). Compared
    against funding zero and the constant +3 bps/day of scenarios
    12-15 on the crash, rally and sideways paths. Gross of execution
    costs, like scenarios 3-4.
    """
    def run(prices, mode):
        nav, total_funding = NAV0, 0.0
        for day in range(1, len(prices)):
            r = prices[day] / prices[day - 1] - 1.0
            bps = {"zero": 0.0, "const": 3.0, "corr": 1.53 + 300.0 * r}[mode]
            if nav > 0.0:
                total_funding += bps / 10_000.0 * 2.0 * nav
            nav, _ = nav_after(nav, prices[day - 1], prices[day], bps)
        return nav, total_funding

    sideways = [P0]
    for day in range(10):
        sideways.append(sideways[-1] * (1.10 if day % 2 == 0 else 1.0 / 1.10))
    paths = [
        ("Crash -10%/day x10 (scen. 4)", [P0 * 0.9 ** d for d in range(11)]),
        ("Rally +5%/day x10", [P0 * 1.05 ** d for d in range(11)]),
        ("Sideways +-10% x10 (scen. 3)", sideways),
    ]
    print("\n== Scenario 31 — path-correlated funding (M8): funding = 1.53 + 300*r bps/day ==")
    print("Real funding follows the perp premium: positive in rallies (short receives")
    print("while losing), negative in crashes (short pays while winning) — a partial")
    print("hedge of the directional PnL that constant-funding scenarios 7/12-15 miss.")
    print("Intercept 1.53 bps/day = 2026 baseline on the notional (5.6%/yr, 20.1% of")
    print("hours negative); slope 300 bps per unit return is illustrative, NOT")
    print("calibrated — calibrating it belongs to the M9 real-history backtest.")
    print(f"{'path':<32} | {'funding 0':>12} | {'const +3bps':>12} | {'correlated':>12} | {'corr. funding $':>15}")
    print("-" * 96)
    expected = [(233_436.82, 234_713.24, 221_630.90, -7_947.60),
                (53_886.32, 54_227.63, 55_791.21, 2_422.03),
                (82_110.34, 82_611.21, 83_039.95, 714.73)]
    for (label, prices), exp in zip(paths, expected, strict=True):
        zero, _ = run(prices, "zero")
        const, _ = run(prices, "const")
        corr, corr_funding = run(prices, "corr")
        assert abs(zero - exp[0]) < 0.01, f"M8 {label} zero: {zero}"
        assert abs(const - exp[1]) < 0.01, f"M8 {label} const: {const}"
        assert abs(corr - exp[2]) < 0.01, f"M8 {label} corr: {corr}"
        assert abs(corr_funding - exp[3]) < 0.01, f"M8 {label} funding: {corr_funding}"
        print(f"{label:<32} | {zero:>12,.2f} | {const:>12,.2f} | {corr:>12,.2f} | {corr_funding:>15,.2f}")
    print("Read: constant +3 bps/day overstates the crash (US$ 234,713.24 vs correlated")
    print("US$ 221,630.90 — the short pays US$ 7,947.60 of funding while winning) and")
    print("understates rally resilience (US$ 54,227.63 vs US$ 55,791.21). Neither tail")
    print("changes the Tese 1/4/7 recommendations; both say funding numbers quoted")
    print("without the path are incomplete.")


def print_t19_comparison():
    """Scenario 32 — T19 paired UP/DOWN vault vs weekly perp package.

    The T19 numbers are NOT computed here: they come from
    ``sim_t19_pareado.py`` (UP deposits on the long side of the same
    vault, 7-day epochs, NAV_DOWN = NAV0*(2 - P/P0); perp track is the
    weekly USDC package at maker 0.03%/settle, perp+funding adds the
    scenario-31 correlated funding on the 1x notional) and are read
    back from its ``results_t19_pareado.csv``. If the file is absent
    print a note and return — the perp scenarios above are unaffected.
    Full analysis in ``teses-radicais/T19_vault-pareado-up-down.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 19).
    """
    print("\n== Scenario 32 — T19: paired UP/DOWN vault (no external short) ==")
    print("Paired NAV (gross payoff, no execution cost, no funding; assumes full")
    print("re-pairing each 7d epoch) vs weekly USDC perp, with/without funding.")
    print("Source: sim_t19_pareado.py / results_t19_pareado.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T19_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("path") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t19_pareado.csv not found — run sim_t19_pareado.py to generate it.")
        return
    wanted = [
        ("T19-A", "Flat 28d"),
        ("T19-B", "Sideways +-5% 28d"),
        ("T19-C", "Crash -10%/day x14"),
        ("T19-D", "Rally +5%/day x14"),
        ("T19-E", "Ambush +50% d1, flat"),
        ("T19-F", "Drop -50% d1, flat"),
        ("T19-G", "+100% in epoch, flat"),
        ("T19-H", "-90% in epoch, flat"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t19_pareado.csv: {', '.join(missing)} — re-run sim_t19_pareado.py.")
        return
    print(f"{'path':<24} | {'paired':>12} | {'perp':>12} | {'perp+fund':>12} | {'funding $':>11}")
    print("-" * 84)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<24} | {float(r['paired_nav_usd']):>12,.2f} | "
              f"{float(r['perp_nav_usd']):>12,.2f} | "
              f"{float(r['perp_funding_nav_usd']):>12,.2f} | "
              f"{float(r['funding_usd']):>11,.2f}")
    print("Read: the paired vault saves only the maker drag (-1.55%/yr) against")
    print("the perp and forfeits positive funding (flat 28d: US$ 90,000 vs")
    print("perp+funding US$ 90,277.94), but pays no negative funding in a crash")
    print("(US$ 208,402.23 vs US$ 201,541.00) and needs no venue, bridge, margin")
    print("or keeper. The constraint is demand for UP, and re-pairing is")
    print("pro-cyclical: after a -50% epoch only 33.3% of the DOWN pool re-pairs")
    print("without US$ 90,000 of new UP money — capacity shrinks in the crash,")
    print("when DOWN is worth most. Verdict in the thesis: hybrid layer")
    print("candidate, not a perp replacement; decide with the section-10 package.")


def print_t20_comparison():
    """Scenario 33 — T20 dated quarterly futures vs weekly perp package.

    The T20 numbers are NOT computed here: they come from
    ``sim_t20_futuros.py`` (USDC collateral, 1x short, weekly steps,
    52 weeks; perp = weekly full settle 0.03% NAV + funding
    +5.6%/yr; fut-adj = quarterly future, weekly delta adjustment at
    maker 0.015% on the delta, quarterly roll 0.03%, basis +5.6%/yr
    locked per quarter; fut-hold = same future unadjusted) and are
    read back from its ``results_t20_futuros.csv``. If the file is
    absent print a note and return — the perp scenarios above are
    unaffected. Full analysis in ``teses-radicais/T20_futuros-datados.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 20).
    """
    print("\n== Scenario 33 — T20: dated quarterly futures (basis, no funding) ==")
    print("Weekly USDC perp package vs quarterly future with weekly delta")
    print("adjustment and the same future held unadjusted. Basis +5.6%/yr")
    print("(neutral: equal to the 2026 funding baseline). Source:")
    print("sim_t20_futuros.py / results_t20_futuros.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T20_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("path") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t20_futuros.csv not found — run sim_t20_futuros.py to generate it.")
        return
    wanted = [
        ("T20-A", "Flat 52w"),
        ("T20-B", "Sideways +5%/-4.76% 52w"),
        ("T20-C", "Crash -10%/wk x13, flat"),
        ("T20-D", "Rally +5%/wk x13, flat"),
        ("T20-E", "Ambush +50% wk1, flat"),
        ("T20-F", "Drop -50% wk1, flat"),
        ("T20-G", "+100% wk1, flat"),
        ("T20-H", "Rally +2%/wk x52"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t20_futuros.csv: {', '.join(missing)} — re-run sim_t20_futuros.py.")
        return
    print(f"{'path':<26} | {'perp':>12} | {'fut-adj':>12} | {'fut-hold':>12}")
    print("-" * 72)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<26} | {float(r['perp_nav_usd']):>12,.2f} | "
              f"{float(r['fut_adj_nav_usd']):>12,.2f} | "
              f"{float(r['fut_hold_nav_usd']):>12,.2f}")
    print("Read: at a neutral basis the delta-adjusted future beats the perp")
    print("on the flat year (US$ 95,094.49 vs US$ 93,708.98; break-even basis")
    print("+4.13%/yr vs funding +5.6%/yr) — but the gap is the weekly")
    print("full-settle fee the delta adjustment avoids, and a perp can")
    print("delta-adjust too: the advantage is an artifact of the package")
    print("cost model. What futures really buy is carry locked per quarter,")
    print("paid with centralized-venue custody; backwardation at -10%/yr")
    print("costs ~US$ 8,647 on the flat year. Fut-hold is T17 with a quarter:")
    print("wins sideways (US$ 94,176.61), loses in trends. Verdict in the")
    print("thesis: not a main path; its value is forcing the delta-adjustment")
    print("question on the package itself. Decide with the section-10 package.")



def print_t21_comparison():
    """Scenario 34 — T21 volatility-target leverage vs fixed -1x/-0.5x.

    The T21 numbers are NOT computed here: they come from
    ``sim_t21_vol.py`` (USDC collateral, weekly steps, 52 weeks;
    fixo-1 = weekly package, fixo-0.5 = honest -0.5x, adapt =
    L = clip(3.5%/RMS(last 4 weekly returns), 0.25, 1.0), first
    4 weeks L=1; settle 0.03% of notional, funding +5.6%/yr on
    notional) and are read back from ``results_t21_vol.csv``. If the
    file is absent print a note and return. Full analysis in
    ``teses-radicais/T21_alavancagem-por-volatilidade.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 21).
    """
    print("\n== Scenario 34 — T21: volatility-target leverage ==")
    print("Fixed -1x (weekly USDC package) vs fixed -0.5x vs adaptive")
    print("L = clip(3.5%/RMS(last 4 weekly returns), 0.25, 1.0). Source:")
    print("sim_t21_vol.py / results_t21_vol.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T21_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("path") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t21_vol.csv not found — run sim_t21_vol.py to generate it.")
        return
    wanted = [
        ("T21-A", "Flat 52w"),
        ("T21-B", "Sideways +5%/-4.76% 52w"),
        ("T21-C", "Volatile +10%/-9.09% 52w"),
        ("T21-D", "Crash -10%/wk x13, flat"),
        ("T21-E", "Rally +5%/wk x13, flat"),
        ("T21-F", "Ambush +50% wk1, flat"),
        ("T21-G", "Drop -50% wk1, flat"),
        ("T21-H", "+100% wk1, flat"),
        ("T21-I", "Rally +2%/wk x52"),
        ("T21-J", "Calm 26w, then volatile"),
        ("T21-K", "Volatile 26w, then crash"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t21_vol.csv: {', '.join(missing)} — re-run sim_t21_vol.py.")
        return
    print(f"{'path':<28} | {'fixo-1':>12} | {'fixo-0.5':>12} | {'adapt':>12}")
    print("-" * 76)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<28} | {float(r['fixo1_nav_usd']):>12,.2f} | "
              f"{float(r['fixo05_nav_usd']):>12,.2f} | "
              f"{float(r['adapt_nav_usd']):>12,.2f}")
    print("Read: adapt wins only the sustained violent sideways")
    print("(US$ 79,088.18 vs 58,200.46 fixed-1) and pays with the crash")
    print("(US$ 185,750.88 vs 323,097.62 — 42% of the gain given up),")
    print("dies on the week-1 +100% like fixed-1 (fixed-0.5 survives")
    print("with US$ 45,942.78) and is blind to a calm +2%/week trend")
    print("(L stays 1: US$ 32,812.03). The rule is symmetric: it cannot")
    print("tell good volatility (crash) from bad (sideways). If a lower-")
    print("leverage series ever exists, fixed -0.5x is its honest form;")
    print("the asymmetric version is Tese 7. Decide with the section-10")
    print("package and Tese 7.")


def print_t22_comparison():
    """Scenario 35 — T22 collateral yield vs section-10 package.

    Numbers come from ``sim_t22_yield.py`` (USDC, weekly, 52 weeks;
    base = package, SEG-f = fraction f segregated earning an
    illustrative y=4%/yr with margin (1-f) and liquidation boundary
    +(1-f)/week, margem-y = yield on 100% of margin) and are read
    back from ``results_t22_yield.csv``. Full analysis in
    ``teses-radicais/T22_rendimento-do-colateral.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 22).
    """
    print("\n== Scenario 35 — T22: collateral yield ==")
    print("Collateral is the margin: segregating f to earn yield")
    print("(illustrative y=4%/yr, not a quote) lowers the weekly")
    print("liquidation boundary to +(1-f) and leaves a floor f*NAV.")
    print("Source: sim_t22_yield.py / results_t22_yield.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T22_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t22_yield.csv not found — run sim_t22_yield.py to generate it.")
        return
    wanted = [
        ("T22-A", "Flat 52w"), ("T22-B", "Sideways +5%/-4.76% 52w"),
        ("T22-C", "Volatile +10%/-9.09% 52w"),
        ("T22-D", "Crash -10%/wk x13, flat"),
        ("T22-E", "Rally +5%/wk x13, flat"),
        ("T22-F", "Ambush +60% wk1, flat"),
        ("T22-G", "Ambush +100% wk1, flat"),
        ("T22-H", "Rally +30%/wk x4, flat"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t22_yield.csv: {', '.join(missing)} — re-run sim_t22_yield.py.")
        return
    print(f"{'path':<28} | {'base':>12} | {'seg-0.25':>12} | "
          f"{'seg-0.5':>12} | {'seg-0.75':>12} | {'margem-y':>12}")
    print("-" * 104)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<28} | {float(r['base']):>12,.2f} | "
              f"{float(r['seg_0.25']):>12,.2f} | "
              f"{float(r['seg_0.5']):>12,.2f} | "
              f"{float(r['seg_0.75']):>12,.2f} | "
              f"{float(r['margem_y']):>12,.2f}")
    print("Read: yield is f*y per year and does not fix sideways decay")
    print("(break-even 16.67%/yr on the segregated half, 86.42%/yr")
    print("volatile). The real effect is the floor: +100% week 1 leaves")
    print("SEG-0.5 at US$ 47,767.02 while base zeroes — a knock-out with")
    print("floor, bought with a lower boundary, intraday whipsaw and")
    print("third-party risk on the collateral. Decide with the")
    print("section-10 package and Tese 7.")



def print_t23_comparison():
    """Scenario 36 — T23 staggered tranches vs section-10 package.

    Numbers come from ``sim_t23_escalonado.py`` (USDC, daily steps,
    364 days; semanal = one weekly tranche, esc-7 = seven tranches
    each rebalancing on a different weekday, diario = daily
    settlement ruler) and are read back from
    ``results_t23_escalonado.csv``. Full analysis in
    ``teses-radicais/T23_tranches-escalonadas.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 23).
    """
    print("\n== Scenario 36 — T23: staggered tranches (ESC-7) ==")
    print("Seven tranches, each rebalancing on a different weekday:")
    print("same proportional maker cost as the weekly package, but")
    print("aggregate NAV exists daily (daily mint/redeem, no T+7).")
    print("Source: sim_t23_escalonado.py / results_t23_escalonado.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T23_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t23_escalonado.csv not found — run sim_t23_escalonado.py to generate it.")
        return
    wanted = [
        ("T23-A", "Flat 364d"),
        ("T23-B", "Sideways +2%/-1.96% 364d"),
        ("T23-C", "Crash -3%/d x14, flat"),
        ("T23-D", "Rally +3%/d x14, flat"),
        ("T23-E", "Rally +10%/d x7, flat"),
        ("T23-F", "Ambush +60% day100"),
        ("T23-G", "Ambush +100% day100"),
        ("T23-H", "Drop -50% day100"),
        ("T23-I", "Weekly net-zero cycle"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t23_escalonado.csv: {', '.join(missing)} — re-run sim_t23_escalonado.py.")
        return
    print(f"{'path':<28} | {'semanal':>12} | {'esc-7':>12} | {'diario':>12}")
    print("-" * 76)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<28} | {float(r['semanal']):>12,.2f} | "
              f"{float(r['esc7']):>12,.2f} | {float(r['diario']):>12,.2f}")
    print("Read: same proportional cost, daily partial compounding —")
    print("ESC-7 ties flat/sideways, wins the crash (134,576.50 vs")
    print("133,082.89) and survives the fast rally far better")
    print("(24,080.81 vs 4,900.21), with daily mint/redeem instead of")
    print("the T+7 batch. But a +100% one-day gap zeroes all seven")
    print("tranches, phase luck is not diversified, the entrant buys")
    print("average exposure (L_eff != 1) and fixed keeper/gas cost is")
    print("paid 7x per week. Decide with the section-10 package.")


def print_t24_comparison():
    """Scenario 37 — T24 numeraire: -1x in USD vs -1x in BTC.

    Numbers come from ``sim_t24_numerario.py`` (weekly, 52 weeks;
    pacote = section-10 package, alvo = exact BTC-anchored redemption
    at zero cost, hedge = daily delta hedge of the alvo) and are read
    back from ``results_t24_numerario.csv``. Full analysis in
    ``teses-radicais/T24_numerario-btc.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 24).
    """
    print("\n== Scenario 37 — T24: the numeraire (-1x in USD or in BTC?) ==")
    print("The package is -1x in USD but about -2x in BTC near the")
    print("anchor (-10% BTC week redeems +22.22% in BTC). Anchoring")
    print("redemption at -1x in BTC makes the USD factor 1-r^2.")
    print("Source: sim_t24_numerario.py / results_t24_numerario.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T24_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t24_numerario.csv not found — run sim_t24_numerario.py to generate it.")
        return
    wanted = [
        ("T24-A", "Flat 52w"),
        ("T24-B", "Sideways +5%/-4.76% 52w"),
        ("T24-C", "Volatile +10%/-9.09% 52w"),
        ("T24-D", "Crash -10%/wk x13, flat"),
        ("T24-E", "Rally +5%/wk x13, flat"),
        ("T24-F", "Ambush +60% wk1 (1d), flat"),
        ("T24-G", "Ambush +100% wk1 (1d), flat"),
        ("T24-H", "Drop -50% wk1 (1d), flat"),
        ("T24-I", "Rally +2%/wk x52"),
        ("T24-J", "Slide -2%/wk x52"),
        ("T24-K", "Wide sideways +20%/-16.67% 52w"),
        ("T24-L", "Intraweek whipsaw, wk flat"),
        ("T24-M", "Double jump +60%+60% wk1"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t24_numerario.csv: {', '.join(missing)} — re-run sim_t24_numerario.py.")
        return
    print(f"{'path':<30} | {'pacote US$':>12} {'pac BTC':>8} | "
          f"{'alvo US$':>12} {'alvo BTC':>8} | {'hedge US$':>12} {'hed BTC':>8}")
    print("-" * 110)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<30} | {float(r['pacote_usd']):>12,.2f} "
              f"{float(r['pacote_btc']):>8.4f} | {float(r['alvo_usd']):>12,.2f} "
              f"{float(r['alvo_btc']):>8.4f} | {float(r['hedge_usd']):>12,.2f} "
              f"{float(r['hedge_btc']):>8.4f}")
    print("Read: in BTC the package is the strong product (crash")
    print("14.1234 BTC vs alvo 3.4523) and the alvo is the exact one")
    print("(rally +2%/wk and slide -2%/wk both end at US$ 88,146.97 —")
    print("USD factor 1-r^2). The daily delta hedge super-replicates")
    print("the concave alvo (whipsaw 2.1637 BTC, +100% jump leaves")
    print("US$ 90,277.40) and dies on the second +60% jump. Name the")
    print("numeraire; decide any BTC series against T15, with the")
    print("section-10 package.")


def print_t25_comparison():
    """Scenario 38 — T25 smoothing reserve (self-funded insurance?).

    Numbers come from ``sim_t25_reserva.py`` (weekly, 52 weeks;
    SUAVE retains 30% of gains / covers 50% of losses, FORTE
    50%/100%; reserve in cash) and are read back from
    ``results_t25_reserva.csv``. Full analysis in
    ``teses-radicais/T25_reserva-suavizacao.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 25).
    """
    print("\n== Scenario 38 — T25: smoothing reserve (self-funded insurance?) ==")
    print("Retain part of good weeks' gains in a cash reserve, spend")
    print("it on bad weeks (SUAVE 30%/50%, FORTE 50%/100%).")
    print("Source: sim_t25_reserva.py / results_t25_reserva.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T25_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t25_reserva.csv not found — run sim_t25_reserva.py to generate it.")
        return
    wanted = [
        ("T25-A", "Flat 52w"),
        ("T25-B", "Sideways +5%/-4.76% 52w"),
        ("T25-C", "Volatile +10%/-9.09% 52w"),
        ("T25-D", "Crash -10%/wk x13, flat"),
        ("T25-E", "Rally +5%/wk x13, flat"),
        ("T25-F", "Ambush +60% wk1, flat"),
        ("T25-G", "Ambush +100% wk1, flat"),
        ("T25-H", "Crash then ambush +100%"),
        ("T25-I", "Rally +2%/wk x52"),
        ("T25-J", "Slide -2%/wk x52"),
        ("T25-K", "Wide sideways +20%/-16.67% 52w"),
        ("T25-L", "Crash first, rally after"),
        ("T25-M", "Rally first, crash after"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t25_reserva.csv: {', '.join(missing)} — re-run sim_t25_reserva.py.")
        return
    print(f"{'path':<34} | {'pacote':>12} | {'suave total':>12} {'R':>10} | "
          f"{'forte total':>12} {'R':>10}")
    print("-" * 104)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<34} | {float(r['pacote_usd']):>12,.2f} | "
              f"{float(r['suave_total']):>12,.2f} {float(r['suave_r']):>10,.2f} | "
              f"{float(r['forte_total']):>12,.2f} {float(r['forte_r']):>10,.2f}")
    print("Read: smoothing creates no money — totals differ only by")
    print("cash drag (volatile 62,373.44 vs 58,200.46; crash")
    print("279,922.07 vs 323,097.62). The insurance only exists for")
    print("whoever already gained: week-1 +100% zeroes everything,")
    print("crash-then-ambush leaves 54,971.93. Order matters")
    print("(crash-first vs rally-first differ by 11,550.99 at the")
    print("same package result) — that gap is cohort transfer.")
    print("Decide with the section-10 package, Tese 7 and T22.")


def print_t26_comparison():
    """Scenario 39 — T26 price-band rebalancing (calendar or price?).

    Numbers come from ``sim_t26_banda.py`` (daily, 364 days; band
    checked at the daily close, 7-day age cap unless stated) and are
    read back from ``results_t26_banda.csv``. Full analysis in
    ``teses-radicais/T26_banda-de-preco.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 26).
    """
    print("\n== Scenario 39 — T26: price-band rebalancing ==")
    print("Re-anchor on +/-band from the anchor instead of calendar")
    print("(banda5/10/25 with 7d cap, b10 s/teto without).")
    print("Source: sim_t26_banda.py / results_t26_banda.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T26_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t26_banda.csv not found — run sim_t26_banda.py to generate it.")
        return
    wanted = [
        ("T26-A", "Flat 364d"),
        ("T26-C", "Volatile osc +3%/-2.91% 364d"),
        ("T26-D", "Wide osc +7%/-6.54% 364d"),
        ("T26-N", "Extreme osc +12%/-10.71% 364d"),
        ("T26-E", "Crash -2%/d x14, flat"),
        ("T26-F", "Rally +2%/d x14, flat"),
        ("T26-G", "Fast rally +10%/d x7, flat"),
        ("T26-I", "Slow slide -0.3%/d 364d"),
        ("T26-J", "Ambush +60% d1, flat"),
        ("T26-K", "Ambush +100% d1, flat"),
        ("T26-L", "Stair crash -10% wk jumps x13"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t26_banda.csv: {', '.join(missing)} — re-run sim_t26_banda.py.")
        return
    print(f"{'path':<34} | {'pacote':>11} | {'banda5':>11} | {'banda10':>11} | "
          f"{'b10 s/teto':>11} | {'banda25':>11}")
    print("-" * 104)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<34} | {float(r['pacote_usd']):>11,.2f} | "
              f"{float(r['banda5_usd']):>11,.2f} | {float(r['banda10_usd']):>11,.2f} | "
              f"{float(r['banda10_st_usd']):>11,.2f} | {float(r['banda25_usd']):>11,.2f}")
    print("Read: narrow bands are a regime bet — wide oscillation makes")
    print("them fire daily (banda5 15,996.94 and banda10 745.64 vs")
    print("package 73,799.63 / 47,654.81). A wide band with the 7d cap")
    print("is a circuit breaker: banda25 ties the package on 11 of 14")
    print("paths and saves the fast rally (37,745.54 vs 4,901.34).")
    print("No cap never re-anchors in oscillation (95,013.00, 1 epoch)")
    print("— the T17 extreme. +100% gap zeroes every variant.")
    print("Decide with the section-10 package and T23.")


def print_t27_comparison():
    """Scenario 40 — T27 multi-venue split (single-venue premise?).

    Numbers come from ``sim_t27_multivenue.py`` (weekly, 52 weeks;
    DIV-50/DIV-4 split the short across independent venues, _c adds
    an illustrative US$ 5/venue/week fixed cost) and are read back
    from ``results_t27_multivenue.csv``. Full analysis in
    ``teses-radicais/T27_short-multivenue.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 27).
    """
    print("\n== Scenario 40 — T27: multi-venue split ==")
    print("Split the short across 2 or 4 venues instead of one")
    print("(div50_c/div4_c add illustrative fixed cost per venue).")
    print("Source: sim_t27_multivenue.py / results_t27_multivenue.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T27_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t27_multivenue.csv not found — run sim_t27_multivenue.py to generate it.")
        return
    wanted = [
        ("T27-A", "Flat 52w"),
        ("T27-C", "Crash -10%/wk x13, flat"),
        ("T27-E", "Flat, 1 venue fails wk27"),
        ("T27-G", "Flat, 1 venue 50% recovery wk27"),
        ("T27-H", "Crash, 1 venue fails wk14"),
        ("T27-J", "Flat, systemic failure wk27"),
        ("T27-K", "Halt 4w in rally +10%/wk"),
        ("T27-M", "Halt, ambush +60%+60%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t27_multivenue.csv: {', '.join(missing)} — re-run sim_t27_multivenue.py.")
        return
    print(f"{'path':<38} | {'unica':>11} | {'div50':>11} | {'div4':>11} | "
          f"{'div50_c':>11} | {'div4_c':>11}")
    print("-" * 104)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | {float(r['unica_usd']):>11,.2f} | "
              f"{float(r['div50_usd']):>11,.2f} | {float(r['div4_usd']):>11,.2f} | "
              f"{float(r['div50_c_usd']):>11,.2f} | {float(r['div4_c_usd']):>11,.2f}")
    print("Read: splitting buys severity, not mean — expected loss is")
    print("p of NAV for any split, and fixed cost makes the mean worse")
    print("(flat div50_c 93,178.54 vs unica 93,708.98). One venue")
    print("failing zeroes unica, leaves div50 at 46,854.49 flat and")
    print("161,548.81 after the crash; systemic failure zeroes all.")
    print("Decide with the section-10 package and Tese 4.")


def print_t28_comparison():
    """Scenario 41 — T28 lending-loop short (Tese 6 reopened?).

    Numbers come from ``sim_t28_emprestimo.py`` (weekly, 52 weeks;
    EMP-b borrows b x NAV in BTC against USDC collateral with the
    loop, illustrative borrow 5%/yr, supply 3%/yr, LT 80%) and are
    read back from ``results_t28_emprestimo.csv``. Full analysis in
    ``teses-radicais/T28_emprestimo-com-loop.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 28).
    """
    print("\n== Scenario 41 — T28: lending-loop short ==")
    print("Borrow BTC against USDC collateral, sell, supply proceeds")
    print("(emp10_s0 zeroes supply yield; boundaries +60/+80/+140%).")
    print("Source: sim_t28_emprestimo.py / results_t28_emprestimo.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T28_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t28_emprestimo.csv not found — run sim_t28_emprestimo.py to generate it.")
        return
    wanted = [
        ("T28-A", "Flat 52w"),
        ("T28-B", "Volatile +10%/-9.09% 52w"),
        ("T28-C", "Crash -10%/wk x13, flat"),
        ("T28-E", "Ambush +70% wk1, flat"),
        ("T28-F", "Ambush +100% wk1, flat"),
        ("T28-H", "Flat, borrow spike 30% wk1-4"),
        ("T28-J", "Rally +2%/wk x52"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t28_emprestimo.csv: {', '.join(missing)} — re-run sim_t28_emprestimo.py.")
        return
    print(f"{'path':<38} | {'pacote':>11} | {'emp10':>11} | "
          f"{'emp10_s0':>11} | {'emp08':>11} | {'emp05':>11}")
    print("-" * 104)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | {float(r['pacote_usd']):>11,.2f} | "
              f"{float(r['emp10_usd']):>11,.2f} | {float(r['emp10_s0_usd']):>11,.2f} | "
              f"{float(r['emp08_usd']):>11,.2f} | {float(r['emp05_usd']):>11,.2f}")
    print("Read: the loop reaches -1x (Tese 6 died of BTC collateral,")
    print("not of borrowing), but EMP-1.0 liquidates at +60%/epoch vs")
    print("+100% for the package and carry has the sign flipped")
    print("(flat 89,497.38 vs 93,708.98). Liquidation leaves a floor:")
    print("+70% ambush closes at 28,800.00; +100% gap zeroes both.")
    print("Decide with the section-10 package, Tese 4 and T27.")


def print_t29_comparison():
    """Scenario 42 — T29 funding-gated exposure (always-on -1x?).

    Numbers come from ``sim_t29_funding_gate.py`` (weekly, 52 weeks;
    GATE-0/GATE-10 switch off and MEIA halves exposure when trailing
    4-week funding is below the threshold; regime funding grades are
    illustrative) and are read back from
    ``results_t29_funding_gate.csv``. Full analysis in
    ``teses-radicais/T29_funding-gate.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 29).
    """
    print("\n== Scenario 42 — T29: funding-gated exposure ==")
    print("Switch off / halve exposure when trailing funding < 0")
    print("(regime funding grades illustrative, not measurements).")
    print("Source: sim_t29_funding_gate.py / results_t29_funding_gate.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T29_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t29_funding_gate.csv not found — run sim_t29_funding_gate.py to generate it.")
        return
    wanted = [
        ("T29-A", "Flat, funding +5.6% 52w"),
        ("T29-B", "Flat, funding -20% 52w"),
        ("T29-D", "Flat, funding -20/+20% 4w blocks"),
        ("T29-E", "Crash -10%/wk x13, funding -20%"),
        ("T29-G", "Rally +2%/wk x52, funding -10%"),
        ("T29-H", "Slide -2%/wk x52, funding -10%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t29_funding_gate.csv: {', '.join(missing)} — re-run sim_t29_funding_gate.py.")
        return
    print(f"{'path':<38} | {'pacote':>11} | {'gate0':>11} | "
          f"{'gate10':>11} | {'meia':>11}")
    print("-" * 104)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | {float(r['pacote_usd']):>11,.2f} | "
              f"{float(r['gate0_usd']):>11,.2f} | {float(r['gate10_usd']):>11,.2f} | "
              f"{float(r['meia_usd']):>11,.2f}")
    print("Read: flat at -20% funding the gate saves (89,599.96 vs")
    print("72,512.68), but negative funding comes with the crash (M8):")
    print("gate0 switches the hedge off (101,280.89 vs 304,807.91;")
    print("slow slide 93,199.22 vs 224,928.53). It only wins the")
    print("perverse rally-with-negative-funding regime and loses")
    print("whipsaw to its own lag. Decide with the section-10")
    print("package, Tese 5 and T27.")


def print_t30_comparison():
    """Scenario 43 — T30 swing pricing / anti-dilution levy.

    Numbers come from ``sim_t30_swing.py`` (event arithmetic, BTC
    price flat to isolate flows; impact coefficient k illustrative,
    not a quote) and are read back from ``results_t30_swing.csv``.
    Full analysis in ``teses-radicais/T30_swing-pricing.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 30).
    """
    print("\n== Scenario 43 — T30: swing pricing (who pays for flows?) ==")
    print("Flat fee socialises unwind cost to stayers; swing charges")
    print("the flow (impact k illustrative, BTC price flat).")
    print("Source: sim_t30_swing.py / results_t30_swing.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T30_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t30_swing.csv not found — run sim_t30_swing.py to generate it.")
        return
    wanted = [
        ("T30-R10-stress", "Redeem 10% stress, stayer price"),
        ("T30-R50-stress", "Redeem 50% stress, stayer price"),
        ("T30-R90-stress", "Redeem 90% stress, stayer price"),
        ("T30-M200-stress", "Mint +200% NAV stress, stayer price"),
        ("T30-BLEED-stress", "Bleed 5%/wk x52 stress, stayer price"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t30_swing.csv: {', '.join(missing)} — re-run sim_t30_swing.py.")
        return
    print(f"{'path':<38} | {'flat':>11} | {'swing':>11} | {'teto':>11}")
    print("-" * 104)
    for key, label in wanted:
        r = rows[key]
        teto = f"{float(r['teto_stay_price']):>11,.2f}" if r['teto_stay_price'] else f"{'—':>11}"
        print(f"{label:<38} | {float(r['flat_stay_price']):>11,.2f} | "
              f"{float(r['swing_stay_price']):>11,.2f} | {teto}")
    print("Read: small flows barely dilute (10% stress: 99.94 flat;")
    print("52-week bleed: 99.32), but a 90% stress redemption leaves")
    print("stayers at 59.50 under the flat fee vs 100.00 under swing")
    print("(1% cap: 67.60) — a transfer, not a fee. Netting offsetting")
    print("50% mint/redeem in the batch saves the full 1,965.00 gross")
    print("cost for free. Decide with the section-10 package and Tese 4.")


def print_t31_comparison():
    """Scenario 44 — T31 front-running the rebalance.

    Numbers come from ``sim_t31_frontrun.py`` (daily engine, weekly
    delta trades, impact/front-run grades illustrative, not quotes)
    and are read back from ``results_t31_frontrun.csv``. Full
    analysis in ``teses-radicais/T31_frontrun-rebalanceamento.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 31).
    """
    print("\n== Scenario 44 — T31: front-running the rebalance ==")
    print("Predictable weekly delta trade: fixo vs privado/aleat/")
    print("twap7/leilao (i = f = 1% illustrative, M4 decides).")
    print("Source: sim_t31_frontrun.py / results_t31_frontrun.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T31_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t31_frontrun.csv not found — run sim_t31_frontrun.py to generate it.")
        return
    wanted = [
        ("T31-A", "Flat 52w"),
        ("T31-B", "Volatile +10%/-9.09% wk"),
        ("T31-C", "Small sideways +-2% wk"),
        ("T31-D", "Crash -10%/wk x13"),
        ("T31-G", "Rally fast +10%/wk x7"),
        ("T31-H", "Ambush +60% wk1"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t31_frontrun.csv: {', '.join(missing)} — re-run sim_t31_frontrun.py.")
        return
    cols = ["sem_fr", "fixo", "privado", "aleat", "twap7", "leilao"]
    print(f"{'path':<28} | " + " | ".join(f"{c:>11}" for c in cols))
    print("-" * 104)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<28} | " + " | ".join(
            f"{float(r[c + '_usd']):>11,.2f}" for c in cols))
    print("Read: flat, all variants within US$ 5; volatile fixo")
    print("56,846.91 vs ruler 59,044.05 (extraction 1,301.53/yr),")
    print("ambush single predictable trade costs 2,607.06. Delayed")
    print("aleat/twap7 beat the ruler in volatile (61,684.55 /")
    print("62,818.53) and lose to fixo in every trend — delay is a")
    print("regime bet, not execution. Leilao best at large q")
    print("(ambush 38,041.87), worst at small q (93,075.26).")
    print("Decide with the section-10 package and Tese 4.")


def print_t32_comparison():
    """Scenario 45 — T32 inverse contract (BTC margin).

    Numbers come from ``sim_t32_inverso.py`` (weekly engine, same
    illustrative grades for linear/inverse; no inverse venue quoted)
    and are read back from ``results_t32_inverso.csv``. Full
    analysis in ``teses-radicais/T32_contrato-inverso.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 32).
    """
    print("\n== Scenario 45 — T32: inverse contract (BTC margin) ==")
    print("Is the +50% frontier (C1) the design or the margin")
    print("currency? Coin-margined 2x short: equity BTC = 2*P0/P - 1,")
    print("frontier ~+100% (+98% at 1% maintenance), BTC collateral.")
    print("Source: sim_t32_inverso.py / results_t32_inverso.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T32_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t32_inverso.csv not found — run sim_t32_inverso.py to generate it.")
        return
    wanted = [
        ("T32-A", "Flat 52w"),
        ("T32-B", "Volatile +10%/-9.09% wk"),
        ("T32-C", "Crash -10%/wk x13"),
        ("T32-E", "Ambush +60% wk1"),
        ("T32-G", "Ambush +99% wk1"),
        ("T32-I", "Spike +60% intra-wk, revert"),
        ("T32-K", "Flat, funding -20%"),
        ("T32-L", "Flat, USDC depeg -13% wk1"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t32_inverso.csv: {', '.join(missing)} — re-run sim_t32_inverso.py.")
        return
    cols = ["linear2", "inverso2", "inverso_mm1", "pacote"]
    print(f"{'path':<28} | " + " | ".join(f"{c:>11}" for c in cols))
    print("-" * 82)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<28} | " + " | ".join(
            f"{float(r[c + '_usd']):>11,.2f}" for c in cols))
    print("Read: without liquidation linear == inverse to the cent")
    print("(flat 97,567.75 both, same illustrative grades — inverse")
    print("funding is another market, not quoted). The frontier is")
    print("the difference: +60% ambush/spike zeroes linear2, leaves")
    print("inverso2 at 39,152.99 / 97,567.75; depeg hits only the")
    print("package (81,526.81). Liquid inverse perps are mostly")
    print("centralised (custodial BTC margin), none quoted. Decide")
    print("with the section-10 package and Tese 4.")


def print_t33_comparison():
    """Scenario 46 — T33 contingent recapitalisation (standby).

    Numbers come from ``sim_t33_recap.py`` (weekly engine, value
    of the original holder's 900 DOWN; cap/fee/discount are
    illustrative grades, no standby provider quoted) and are
    read back from ``results_t33_recap.csv``. Full analysis in
    ``teses-radicais/T33_recapitalizacao-contingente.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 33).
    """
    print("\n== Scenario 46 — T33: contingent recapitalisation ==")
    print("Must the +100%/week frontier be terminal? Standby escrow")
    print("injects margin at equity 25% of anchor (+75% week),")
    print("short untouched: frontier +175%, delta preserved,")
    print("1.75x until the next batch. Value of original 900 DOWN.")
    print("Source: sim_t33_recap.py / results_t33_recap.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T33_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t33_recap.csv not found — run sim_t33_recap.py to generate it.")
        return
    wanted = [
        ("T33-A", "Flat 52w"),
        ("T33-F", "Ambush +90% wk1"),
        ("T33-G", "Ambush +120% wk1"),
        ("T33-H", "Ambush +200% wk1"),
        ("T33-I", "Spike +120% intra-wk, revert"),
        ("T33-K", "Ambush +90% x2 wk"),
        ("T33-L", "Ambush +90%, then crash"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t33_recap.csv: {', '.join(missing)} — re-run sim_t33_recap.py.")
        return
    cols = ["pacote", "banda75", "recap_justo", "recap_desc20"]
    print(f"{'path':<30} | " + " | ".join(f"{c:>12}" for c in cols))
    print("-" * 86)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<30} | " + " | ".join(
            f"{float(r[c + '_usd']):>12,.2f}" for c in cols))
    print("Read: no trigger = pure fee drag (flat 91,872.85 vs")
    print("93,708.98). Band beats recap in every continuation")
    print("(+120%: 17,479.99 vs 12,437.30); recap only wins the")
    print("spike that reverts (40,519.74 vs band 33,522.29).")
    print("+200% exhausts the US$ 90k cap: recap dies, band lives.")
    print("Standby buys distressed DOWN — reversal bet, not")
    print("neutral insurance; no provider quoted. Decide with")
    print("the section-10 package, T26 and Tese 7.")



def print_t34_comparison():
    """Scenario 47 — T34 anchor reference price (spot/TWAP/clamp).

    Numbers come from ``sim_t34_ancora.py`` (weekly engine, anchor
    error e sets leverage L = 1/(1+e); wicks are stress grades, not
    measurements) and are read back from ``results_t34_ancora.csv``.
    Full analysis in ``teses-radicais/T34_ancora-twap-clamp.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 34).
    """
    print("\n== Scenario 47 — T34: anchor reference price ==")
    print("Must the weekly anchor be an instantaneous price? Anchor")
    print("error e makes the week's leverage L = 1/(1+e). Spot vs")
    print("TWAP24/mediana24/clamp2 (spot within +-2% of TWAP24).")
    print("Source: sim_t34_ancora.py / results_t34_ancora.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T34_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t34_ancora.csv not found — run sim_t34_ancora.py to generate it.")
        return
    wanted = [
        ("T34-A", "Flat 52w"),
        ("T34-B", "Volatile +10%/-9.09% wk"),
        ("T34-C", "Crash -10%/wk x13"),
        ("T34-E", "Wick +10% wk1, crash"),
        ("T34-F", "Wick -10% wk1, rally"),
        ("T34-G", "Wick +30% wk1, ambush +90%"),
        ("T34-H", "Wick -30% wk1, ambush +80%"),
        ("T34-J", "Wick -10% every wk, volatile"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t34_ancora.csv: {', '.join(missing)} — re-run sim_t34_ancora.py.")
        return
    cols = ["spot", "twap24", "mediana24", "clamp2"]
    print(f"{'path':<30} | " + " | ".join(f"{c:>12}" for c in cols))
    print("-" * 86)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<30} | " + " | ".join(
            f"{float(r[c + '_usd']):>12,.2f}" for c in cols))
    print("Read: no wick, clamp2 = spot to the cent everywhere;")
    print("TWAP/mediana charge trend lag (crash 320,433.30 vs")
    print("323,097.62) and gain in volatile (60,187.73 vs")
    print("58,200.46) — mean-reversion bet. Wick -30% + ambush")
    print("+80% kills spot, clamp2 keeps 16,330.64; wick +30%")
    print("makes spot best by accidental deleveraging. Measure")
    print("real anchor error with M9; reconcile with Tese 4 pause.")


def print_t35_comparison():
    """Scenario 48 — T35 keeper liveness (missed weekly batch).

    Numbers come from ``sim_t35_keeper.py`` (weekly engine, frozen q
    drifts leverage L = (1+r)/(1-r); bounty 0.1% is an illustrative
    grade, failure probability not estimated) and are read back from
    ``results_t35_keeper.csv``. Full analysis in
    ``teses-radicais/T35_liveness-keeper.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 35).
    """
    print("\n== Scenario 48 — T35: keeper liveness ==")
    print("Must the weekly batch happen on time? A missed batch")
    print("freezes q and drifts leverage L = (1+r)/(1-r). Miss1 vs")
    print("dead-man flat1 vs permissionless bounty vs chronic slip.")
    print("Source: sim_t35_keeper.py / results_t35_keeper.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T35_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t35_keeper.csv not found — run sim_t35_keeper.py to generate it.")
        return
    wanted = [
        ("T35-A", "Flat 52w"),
        ("T35-B", "Volatile +10%/-9.09% wk"),
        ("T35-C", "Crash -10%/wk x13"),
        ("T35-E", "+50% x2 wk (miss wk1)"),
        ("T35-F", "-50% x2 wk (miss wk1)"),
        ("T35-G", "+50% then -33.3% revert"),
        ("T35-H", "-50% then +90% rebound"),
        ("T35-I", "+10% then ambush +90%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t35_keeper.csv: {', '.join(missing)} — re-run sim_t35_keeper.py.")
        return
    cols = ["semanal", "miss1", "flat1", "bounty", "atraso2"]
    print(f"{'path':<28} | " + " | ".join(f"{c:>11}" for c in cols))
    print("-" * 96)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<28} | " + " | ".join(
            f"{float(r[c + '_usd']):>11,.2f}" for c in cols))
    print("Read: one calm miss is cheap (flat miss1 93,736.96);")
    print("continuation kills (+50%/+50% miss1 zero vs weekly")
    print("23,477.69), reversal rewards the miss (93,787.34 vs")
    print("62,523.05). Bounty preserves -1x for ~0.1% once; flat1")
    print("survives by being out and loses in the crash; chronic")
    print("slip is another product (volatile 94,703.54). Decide")
    print("with the section-10 package and Tese 4.")


def print_t36_comparison():
    """Scenario 49 — T36 asymmetric re-anchor (one-way weekly batch).

    Numbers come from ``sim_t36_assimetrica.py`` (weekly engine;
    so_alta re-anchors only after BTC up weeks, so_queda only after
    down weeks, alta_ou_4sem caps the drift at 4 weeks, limiar is
    +5%/-8% with no time cap) and are read back from
    ``results_t36_assimetrica.csv``. Full analysis in
    ``teses-radicais/T36_reancora-assimetrica.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 36).
    """
    print("\n== Scenario 49 — T36: asymmetric re-anchor ==")
    print("Must the batch re-anchor both ways? so_alta only")
    print("de-levers (L decays after gains), so_queda only")
    print("re-levers, alta_ou_4sem caps drift, limiar has no clock.")
    print("Source: sim_t36_assimetrica.py /")
    print("results_t36_assimetrica.csv — cross-referenced here,")
    print("not recomputed.")
    try:
        with open(T36_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t36_assimetrica.csv not found — run sim_t36_assimetrica.py to generate it.")
        return
    wanted = [
        ("T36-A", "Flat 52w"),
        ("T36-B", "Volatile +10%/-9.09% wk"),
        ("T36-C", "Crash -10%/wk x13"),
        ("T36-E", "+50% x2 wk"),
        ("T36-G", "+50% then -33.3% revert"),
        ("T36-H", "-50% then +90% rebound"),
        ("T36-J", "Slow rally +2%/wk x52"),
        ("T36-K", "Slow fall -2%/wk x52"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t36_assimetrica.csv: {', '.join(missing)} — re-run sim_t36_assimetrica.py.")
        return
    cols = ["simetrico", "so_alta", "so_queda", "alta_ou_4sem", "limiar"]
    print(f"{'path':<28} | " + " | ".join(f"{c:>11}" for c in cols))
    print("-" * 96)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<28} | " + " | ".join(
            f"{float(r[c + '_usd']):>11,.2f}" for c in cols))
    print("Read: so_alta erases decay (volatile 92,498.78 vs")
    print("58,200.46) and halves the crash (158,806.90 vs")
    print("323,097.62) — smaller exposure after gains, not")
    print("efficiency; rebound -50%/+90% keeps 99,711.77 vs")
    print("14,187.39. so_queda/limiar die in the slow rally")
    print("(never re-anchor upward). alta_ou_4sem buys back")
    print("crash (251,768.07). Decide with section-10/T17/Tese 7.")


def print_t37_comparison():
    """Scenario 50 — T37 transient cohorts (mid-epoch entry).

    Numbers come from ``sim_t37_coortes.py`` (entrant puts in
    US$ 90,000 after the epoch move r1, then r2 to epoch end, then
    50 flat weeks; fungivel = continuous mint in the single token,
    transitoria = own anchor merging at the next re-anchor, lote =
    wait for the batch, vintage = permanent cohort ceiling) and are
    read back from ``results_t37_coortes.csv``. Full analysis in
    ``teses-radicais/T37_coortes-transitorias.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 37).
    """
    print("\n== Scenario 50 — T37: transient cohorts ==")
    print("Does a mid-epoch entrant buy -1x? In the fungible")
    print("token they buy drifted L_eff (after +50%: 1.667x;")
    print("after -50%: 0.6x) and dilute the incumbent.")
    print("Source: sim_t37_coortes.py / results_t37_coortes.csv")
    print("— cross-referenced here, not recomputed.")
    try:
        with open(T37_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t37_coortes.csv not found — run sim_t37_coortes.py to generate it.")
        return
    wanted = [
        ("T37-A", "Enter flat, then -10%"),
        ("T37-B", "Enter after +50%, +50% more"),
        ("T37-C", "Enter after +50%, revert -33.3%"),
        ("T37-D", "Enter after -50%, -50% more"),
        ("T37-E", "Enter after -50%, rebound +90%"),
        ("T37-F", "Enter after +10%, ambush +90%"),
        ("T37-G", "Enter after -10%, -10% more"),
        ("T37-H", "Enter after +10%, revert -9.09%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t37_coortes.csv: {', '.join(missing)} — re-run sim_t37_coortes.py.")
        return
    cols = ["fungivel", "transitoria", "lote", "vintage"]
    print(f"{'path (entrant US$ 90k)':<32} | " + " | ".join(f"{c:>11}" for c in cols) + f" | {'L_eff':>6}")
    print("-" * 96)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c + '_usd']):>11,.2f}" for c in cols)
            + f" | {float(r['l_eff']):>6.3f}")
    print("Read: after +50% continuation fungivel keeps")
    print("15,757.18 vs transitoria 46,851.83 (the promised")
    print("-1x); after -50% rebound dilution protects the")
    print("entrant (43,086.77 vs 9,450.95) and rescues/hurts")
    print("the incumbent unasked. Lote is honest but waits.")
    print("Decide with section-10, T23 and Tese 4.")


def print_t38_comparison():
    """Scenario 51 — T38 composability loop (DOWN as collateral).

    Numbers come from ``sim_t38_loop.py`` (holder equity US$ 90,000,
    52 weeks; sem_loop = -1x package, loop50/67/75 = lending loop
    at target LTV 50% / 2/3 / 75%, debt at illustrative 8%/yr,
    liquidation at 85% LTV with 2% discount) and are read back
    from ``results_t38_loop.csv``. Full analysis in
    ``teses-radicais/T38_loop-composabilidade.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 38).
    """
    print("\n== Scenario 51 — T38: composability loop ==")
    print("Is DOWN a terminal holding? Looped as lending")
    print("collateral, holder exposure is -1/(1-LTV) and")
    print("liquidation triggers at +41.18%/+21.57%/+11.76%")
    print("BTC weeks (LTV 50/67/75), though the vault's")
    print("frontier stays +100%/week.")
    print("Source: sim_t38_loop.py / results_t38_loop.csv")
    print("— cross-referenced here, not recomputed.")
    try:
        with open(T38_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t38_loop.csv not found — run sim_t38_loop.py to generate it.")
        return
    wanted = [
        ("T38-A", "Flat 52w"),
        ("T38-B", "Volatile +10%/-9.09% wk"),
        ("T38-C", "Crash -10%/wk x13"),
        ("T38-D", "+50% x2 wk"),
        ("T38-F", "+50% then -33.3% revert"),
        ("T38-G", "-50% then +90% rebound"),
        ("T38-I", "Slow rally +2%/wk x52"),
        ("T38-K", "+15% 1 wk, then flat"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t38_loop.csv: {', '.join(missing)} — re-run sim_t38_loop.py.")
        return
    cols = ["sem_loop", "loop50", "loop67", "loop75"]
    print(f"{'path (equity US$ 90k)':<32} | " + " | ".join(f"{c:>11}" for c in cols))
    print("-" * 88)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c + '_usd']):>11,.2f}" for c in cols))
    print("Read: volatile year liquidates nobody yet loop75")
    print("decays to 445.45 (sem_loop 58,200.46); +15% week")
    print("liquidates loop75 (41,294.12 vs sem_loop")
    print("79,667.76); crash amplification is an arithmetic")
    print("ceiling needing borrowing/mint capacity. Decide")
    print("with section-10 and Tese 4.")


def print_t39_comparison():
    """Scenario 52 — T39 DOWN as a portfolio hedge.

    Numbers come from ``sim_t39_hedge.py`` (portfolio US$ 180,000
    = 1 BTC + US$ 90,000 cash, 52 weeks; sem_hedge / vender rulers,
    h50/h100 static vs weekly-rebalanced hedge ratio, 0.10%
    illustrative adjustment fee) and are read back from
    ``results_t39_hedge.csv``. Full analysis in
    ``teses-radicais/T39_hedge-carteira.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 39).
    """
    print("\n== Scenario 52 — T39: DOWN as portfolio hedge ==")
    print("For a BTC holder who will not sell, is DOWN")
    print("protection? Static h100 is a convex bet (crash")
    print("345,974.42, rebound 99,687.39 on 180,000); the")
    print("rebalanced h100 reproduces selling (crash")
    print("181,059.08) but cannot buy back after rallies")
    print("without a cash buffer beyond the hedge.")
    print("Source: sim_t39_hedge.py / results_t39_hedge.csv")
    print("— cross-referenced here, not recomputed.")
    try:
        with open(T39_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t39_hedge.csv not found — run sim_t39_hedge.py to generate it.")
        return
    wanted = [
        ("T39-A", "Flat 52w"),
        ("T39-B", "Volatile +10%/-9.09% wk"),
        ("T39-C", "Crash -10%/wk x13"),
        ("T39-D", "+50% x2 wk"),
        ("T39-F", "+50% then -33.3% revert"),
        ("T39-G", "-50% then +90% rebound"),
        ("T39-I", "Slow rally +2%/wk x52"),
        ("T39-J", "Slow fall -2%/wk x52"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t39_hedge.csv: {', '.join(missing)} — re-run sim_t39_hedge.py.")
        return
    cols = ["sem_hedge", "vender", "h50_estatico", "h100_estatico",
            "h50_rebal", "h100_rebal"]
    print(f"{'path (portfolio US$ 180k)':<32} | " + " | ".join(f"{c:>12}" for c in cols))
    print("-" * 118)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c + '_usd']):>12,.2f}" for c in cols))
    print("Read: static hedge over-hedges the crash and")
    print("bleeds the rebound/volatile year (148,200.46);")
    print("h50_rebal harvests volatility (181,440.88);")
    print("h100_rebal equals static when the path starts")
    print("up (no cash to buy back). Decide with")
    print("section-10 and T23.")


def print_t40_comparison():
    """Scenario 53 — T40 secondary discount / arbitrage band.

    Numbers come from ``sim_t40_desconto.py`` (US$ 90,000 position
    at the anchor; exit mid-epoch after r1, rest-of-epoch r2;
    esperar_lote vs vender at 1/3/5% discount, vender_mm at an
    illustrative 0.35%, resgate_continuo counterfactual) and are
    read back from ``results_t40_desconto.csv``. Full analysis in
    ``teses-radicais/T40_desconto-secundario.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 40).
    """
    print("\n== Scenario 53 — T40: secondary discount / arbitrage band ==")
    print("Exit between weekly batches has no mechanical anchor")
    print("to NAV: breakeven r2* ~= d/L is +1.63% after +50%")
    print("(L=3x) but +14.71% after -50% (L=0.333x) at d=5% —")
    print("the discount is dear exactly when DOWN is winning.")
    print("Source: sim_t40_desconto.py / results_t40_desconto.csv")
    print("— cross-referenced here, not recomputed.")
    try:
        with open(T40_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t40_desconto.csv not found — run sim_t40_desconto.py to generate it.")
        return
    wanted = [
        ("T40-A", "Anchor, rest flat"),
        ("T40-B", "Anchor, rest +10%"),
        ("T40-E", "After +50%, rest +10%"),
        ("T40-F", "After +50%, revert -33.3%"),
        ("T40-G", "After -50%, rest flat"),
        ("T40-H", "After -50%, rebound +90%"),
        ("T40-J", "After +10%, ambush +90%"),
        ("T40-L", "After +30%, rest +30%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t40_desconto.csv: {', '.join(missing)} — re-run sim_t40_desconto.py.")
        return
    cols = ["esperar_lote", "vender_1", "vender_3", "vender_5",
            "vender_mm", "resgate_continuo"]
    print(f"{'path (exit proceeds)':<32} | " + " | ".join(f"{c:>16}" for c in cols))
    print("-" * 142)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c + '_usd']):>16,.2f}" for c in cols))
    print("Read: after -50% flat, vender_5 keeps 128,250.00 vs")
    print("esperar 134,865.00; after +10% ambush esperar is zero")
    print("vs vender_5 76,950.00. A narrow band needs a committed")
    print("MM or continuous redemption, not hope. Decide with")
    print("section-10, T23 and T37.")

def print_t41_comparison():
    """Scenario 54 — T41 multi-asset basket.

    Numbers come from ``sim_t41_cesta.py`` (US$ 90,000 position,
    52 weeks; BTC/ETH sleeves of the section-10 package; btc100 /
    eth100 rulers, cesta_estatica, cesta_rebal, cesta_75_25) and
    are read back from ``results_t41_cesta.csv``. Full analysis in
    ``teses-radicais/T41_cesta-multiativo.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 41).
    """
    print("\n== Scenario 54 — T41: multi-asset basket ==")
    print("A 50/50 BTC/ETH basket diversifies the +100% frontier")
    print("only idiosyncratically: synchronized, it equals pure")
    print("BTC to the cent (volatile US$ 58,200.46 everywhere);")
    print("BTC +100% / ETH +20% zeroes btc100, basket keeps")
    print("US$ 37,493.67 — at half the BTC-only crash payoff.")
    print("Source: sim_t41_cesta.py / results_t41_cesta.csv")
    print("— cross-referenced here, not recomputed.")
    try:
        with open(T41_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t41_cesta.csv not found — run sim_t41_cesta.py to generate it.")
        return
    wanted = [
        ("T41-B", "Volatile synchronized"),
        ("T41-C", "Volatile desynchronized"),
        ("T41-D", "Joint crash BTC-10 ETH-15"),
        ("T41-E", "BTC-only crash"),
        ("T41-F", "ETH-only crash"),
        ("T41-G", "BTC +100%, ETH +20%"),
        ("T41-H", "Ambush BTC, ETH milder"),
        ("T41-I", "Slow rise BTC+2 ETH+3"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t41_cesta.csv: {', '.join(missing)} — re-run sim_t41_cesta.py.")
        return
    cols = ["btc100", "eth100", "cesta_estatica", "cesta_rebal",
            "cesta_75_25"]
    print(f"{'path (final US$)':<32} | " + " | ".join(f"{c:>16}" for c in cols))
    print("-" * 124)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c + '_usd']):>16,.2f}" for c in cols))
    print("Read: basket = crypto hedge, not -1x BTC (ETH-only")
    print("crash pays 208,403.30 with BTC flat). Separate series")
    print("at most; decide with section-10 and T26.")


def print_t42_comparison():
    """Scenario 55 — T42 run under unrecognized impairment.

    Numbers come from ``sim_t42_corrida.py`` (published NAV
    US$ 90,000, 900 DOWN at US$ 100; haircut h on real assets
    not yet in the NAV; q = supply fraction redeeming) and are
    read back from ``results_t42_corrida.csv``. Full analysis
    in ``teses-radicais/T42_corrida-impairment.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 42).
    """
    print("\n== Scenario 55 — T42: run under unrecognized impairment ==")
    print("Redeeming at a stale published NAV transfers the whole")
    print("haircut to whoever stays: h=20%, q=50% pays runners 100")
    print("and leaves stayers 60 (pro-rata: 80 for everyone);")
    print("at q = 1-h stayers are zeroed on assets worth 80/token.")
    print("Source: sim_t42_corrida.py / results_t42_corrida.csv")
    print("— cross-referenced here, not recomputed.")
    try:
        with open(T42_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t42_corrida.csv not found — run sim_t42_corrida.py to generate it.")
        return
    wanted = [
        ("T42-B", "h=10% q=25%"),
        ("T42-E", "h=20% q=50%"),
        ("T42-F", "h=20% q=80% (threshold)"),
        ("T42-G", "h=20% q=90%"),
        ("T42-H", "h=50% q=25%"),
        ("T42-J", "h=20% q=50% recov. 50%"),
        ("T42-K", "h=20% pause, BTC +10%"),
        ("T42-M", "Mint +50% NAV, h=20%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t42_corrida.csv: {', '.join(missing)} — re-run sim_t42_corrida.py.")
        return
    cols = ["fifo_primeiro", "fifo_fica", "prorata_todos",
            "gate25_fica", "pausa_todos"]
    print(f"{'case (US$/token)':<32} | " + " | ".join(f"{c:>16}" for c in cols))
    print("-" * 124)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c + '_usd']):>16,.2f}" for c in cols))
    print("Read: the weekly batch is the pro-rata mechanism only")
    print("if the haircut is marked before pricing it; a gate")
    print("without recognition only schedules the same run.")
    print("Decide with section-10, Tese 4 and T30/T40.")

def print_t43_comparison():
    """Scenario 56 — T43 capacity / mint cap.

    Numbers come from ``sim_t43_capacidade.py`` (weekly full
    settlement trades the whole 1x notional twice; impact
    A*sqrt(trade/ADV), grades A=50 bps, ADV=US$ 2bn/day, M4;
    US$ 90,000 holder, flat year) and are read back from
    ``results_t43_capacidade.csv``. Full analysis in
    ``teses-radicais/T43_capacidade-teto-mint.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 43).
    """
    print("\n== Scenario 56 — T43: capacity / mint cap ==")
    print("Full weekly settlement does not scale: impact drag")
    print("equals the +5.6%/yr funding at NAV ~US$ 24.5m (grade);")
    print("at US$ 90m the flat-year holder ends at 83,910.55.")
    print("Delta-only adjustment cuts the drag ~31.6x.")
    print("Source: sim_t43_capacidade.py / results_t43_capacidade.csv")
    print("— cross-referenced here, not recomputed.")
    try:
        with open(T43_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t43_capacidade.csv not found — run sim_t43_capacidade.py to generate it.")
        return
    wanted = [
        ("T43-A", "NAV US$ 90k (reference)"),
        ("T43-C", "NAV US$ 9m"),
        ("T43-D", "NAV US$ 25m"),
        ("T43-E", "NAV US$ 90m (demand)"),
        ("T43-F", "NAV US$ 900m"),
        ("T43-TETO_25M", "Cap US$ 25m, demand 90m"),
        ("T43-TETO_10M", "Cap US$ 10m, demand 90m"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t43_capacidade.csv: {', '.join(missing)} — re-run sim_t43_capacidade.py.")
        return
    cols = ["arrasto_impacto_ano_pct", "holder_ano_plano_usd",
            "holder_ano_plano_delta_usd", "holder_crash50_usd"]
    print(f"{'case':<32} | " + " | ".join(f"{c:>16}" for c in cols))
    print("-" * 124)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c]):>16,.2f}" for c in cols))
    print("Read: capacity is a carry bleed (104 full trades/yr),")
    print("not a crash event; cap or delta-only before scaling.")
    print("Decide with section-10, T20 and T30; measure A/ADV (M4).")


def print_t44_comparison():
    """Scenario 57 — T44 ADL forced close of the profitable short.

    Numbers come from ``sim_t44_adl.py`` (section-10 package,
    US$ 90,000 vault, 1 BTC short; ADL closes fraction f at Pa,
    grades without source, M4) and are read back from
    ``results_t44_adl.csv``. Full analysis in
    ``teses-radicais/T44_adl-fechamento-forcado.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 44).
    """
    print("\n== Scenario 57 — T44: ADL forced close ==")
    print("The venue can force-close the profitable short in the")
    print("crash: ADL 50% at -30% cuts the -50% payoff 135,000 ->")
    print("126,000; ADL 100% early at -10% leaves only 99,000.")
    print("Immediate rehedge restores it for US$ 4.73 of fees.")
    print("Source: sim_t44_adl.py / results_t44_adl.csv")
    print("— cross-referenced here, not recomputed.")
    try:
        with open(T44_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t44_adl.csv not found — run sim_t44_adl.py to generate it.")
        return
    wanted = [
        ("T44-A", "crash -50%, ADL 50% at -30%"),
        ("T44-B", "crash -50%, ADL 25% at -30%"),
        ("T44-C", "crash -50%, ADL 100% at -10%"),
        ("T44-D", "crash -75%, ADL 50% at -30%"),
        ("T44-E", "crash -50%, rebound 90k"),
        ("T44-F", "wick -10%, back to 90k"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t44_adl.csv: {', '.join(missing)} — re-run sim_t44_adl.py.")
        return
    cols = ["sem_adl_usd", "adl_sem_rehedge_usd",
            "adl_com_rehedge_usd", "duas_venues_usd", "haircut20_usd"]
    print(f"{'case':<32} | " + " | ".join(f"{c:>16}" for c in cols))
    print("-" * 124)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c]):>16,.2f}" for c in cols))
    print("Read: timing dominates fraction; detection + rehedge")
    print("outside the batch is the cheap defence, if it executes.")
    print("Decide with section-10, Tese 4, T27 and T35; measure ADL (M4).")


def print_t45_comparison():
    """Scenario 58 — T45 mixed collateral (alpha wBTC / USDC).

    Numbers come from ``sim_t45_colateral_misto.py`` (US$ 90,000
    vault; alpha=1 is the current design, alpha=0 the section-10
    package; gross payoff 180,000-P for every alpha, frontier
    1/(1+alpha); USDC depeg -13% scenario 25, wBTC discount
    -10% grade, M4) and are read back from
    ``results_t45_colateral_misto.csv``. Full analysis in
    ``teses-radicais/T45_colateral-misto.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 45).
    """
    print("\n== Scenario 58 — T45: mixed collateral ==")
    print("Collateral as a dial: alpha in wBTC, (1-alpha) in USDC,")
    print("short L=1+alpha. Gross payoff identical for every alpha;")
    print("alpha=0.5 frontier +66.67% survives the +60% rally")
    print("(36,000) where alpha=1 dies; minimax alpha=13/23 caps")
    print("the worst single depeg at 84,913.04 (-5.65% of NAV).")
    print("Source: sim_t45_colateral_misto.py /")
    print("results_t45_colateral_misto.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T45_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t45_colateral_misto.csv not found — run sim_t45_colateral_misto.py to generate it.")
        return
    wanted = [
        ("T45-a0.0000", "alpha=0 (section-10 package)"),
        ("T45-a0.2500", "alpha=0.25"),
        ("T45-a0.5000", "alpha=0.50"),
        ("T45-a0.5652", "alpha=0.5652 (minimax)"),
        ("T45-a0.7500", "alpha=0.75"),
        ("T45-a1.0000", "alpha=1 (current design)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t45_colateral_misto.csv: {', '.join(missing)} — re-run sim_t45_colateral_misto.py.")
        return
    cols = ["fronteira_alta_pct", "crash_menos50_usd",
            "alta_mais60_usd", "alta_mais70_usd",
            "pior_despeg_usd", "ambos_despegs_usd"]
    print(f"{'case':<32} | " + " | ".join(f"{c:>16}" for c in cols))
    print("-" * 124)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c]):>16,.2f}" for c in cols))
    print("Read: alpha buys frontier without changing exposure;")
    print("no alpha wins frontier and depeg-minimax at once.")
    print("Decide with section-10 and Tese 7; measure wBTC (M4).")


def print_t46_comparison():
    """Scenario 59 — T46 junior first-loss tranche.

    Numbers come from ``sim_t46_tranche_junior.py`` (senior NAV
    US$ 90,000, external junior J=b*S inside the margin, short
    notional S, junior absorbs the first weekly loss, senior
    pays a premium grade on J) and are read back from
    ``results_t46_tranche_junior.csv``. Full analysis in
    ``teses-radicais/T46_tranche-junior.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 46).
    """
    print("\n== Scenario 59 — T46: junior first-loss tranche ==")
    print("External junior capital absorbs the first weekly loss;")
    print("junior25 without top-up survives the +100% jump")
    print("(23,453.32 vs zero, frontier +125%) for a flat-year")
    print("premium of 2,363.96. With weekly top-up at a fixed")
    print("premium the junior absorbs 859,815.87 in the volatile")
    print("year — a weekly put spread sold far too cheap (T15).")
    print("Source: sim_t46_tranche_junior.py /")
    print("results_t46_tranche_junior.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T46_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t46_tranche_junior.csv not found — run sim_t46_tranche_junior.py to generate it.")
        return
    wanted = [
        ("T46-A", "flat 52w"),
        ("T46-B", "volatile +10%/-9.09%"),
        ("T46-C", "crash -10% x13"),
        ("T46-D", "slow rally +2% x52"),
        ("T46-F", "ambush +10%/+90%"),
        ("T46-G", "jump +100%"),
        ("T46-H", "jump +125%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t46_tranche_junior.csv: {', '.join(missing)} — re-run sim_t46_tranche_junior.py.")
        return
    cols = ["pacote_senior_usd", "junior25_sem_reposicao_senior_usd",
            "junior25_com_reposicao_senior_usd",
            "junior50_com_reposicao_senior_usd",
            "junior25_junior_liquido_usd"]
    print(f"{'case':<32} | " + " | ".join(f"{c:>16}" for c in cols))
    print("-" * 124)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c]):>16,.2f}" for c in cols))
    print("Read: no-top-up is single-event insurance priced as")
    print("an option; fixed-premium top-up is arbitrage vs junior.")
    print("Decide with section-10, T15, T25 and T33; quote M4.")


def print_t47_comparison():
    """Scenario 60 — T47 mark/index basis.

    Numbers come from ``sim_t47_basis_mark.py`` (package USDC +
    1x perp short, PnL/liquidation marked at the venue mark
    price, mint/redeem NAV at the oracle index; basis
    b = mark/index - 1, weekly mark return
    (1+r)*(1+b1)/(1+b0) - 1) and are read back from
    ``results_t47_basis_mark.csv``. Full analysis in
    ``teses-radicais/T47_basis-mark-index.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 47).
    """
    print("\n== Scenario 60 — T47: mark/index basis ==")
    print("The basis level does not matter (fixed +2% basis =")
    print("package to the cent); its weekly change does. With")
    print("beta+10 (mark overshoots index) the liquidation")
    print("frontier in index terms falls from +100% to +84.43%:")
    print("the +85% jump leaves 14,142.06 in the package and")
    print("zero under beta+10, and the ambush/rebound paths die")
    print("too. The week-1 oracle-vs-venue NAV gap on a +50%")
    print("week is 6,750.00 (7.5% of NAV) — the M5 free option.")
    print("Source: sim_t47_basis_mark.py /")
    print("results_t47_basis_mark.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T47_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t47_basis_mark.csv not found — run sim_t47_basis_mark.py to generate it.")
        return
    wanted = [
        ("T47-A", "flat 52w"),
        ("T47-B", "volatile +10%/-9.09%"),
        ("T47-C", "crash -10% x13"),
        ("T47-E", "rally +50% x2"),
        ("T47-F", "ambush +10%/+90%"),
        ("T47-G", "jump +100%"),
        ("T47-H", "jump +85%"),
        ("T47-I", "rebound -50%/+90%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t47_basis_mark.csv: {', '.join(missing)} — re-run sim_t47_basis_mark.py.")
        return
    cols = ["pacote_usd", "basis_fixo_2pct_usd", "beta_mais10_usd",
            "beta_menos10_usd", "alarga_2pp_sem1_usd",
            "beta_mais10_gap_sem1_usd"]
    print(f"{'case':<32} | " + " | ".join(f"{c:>16}" for c in cols))
    print("-" * 124)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c]):>16,.2f}" for c in cols))
    print("Read: frontier and NAV live at the venue mark, not")
    print("the oracle; measure delta-b/beta in M4/M9 first.")
    print("Decide with section-10, Tese 1, T34 and T42.")


def print_t48_comparison():
    """Scenario 61 — T48 proof of hedge.

    Numbers come from ``sim_t48_prova_hedge.py`` (package USDC +
    1x perp short; published NAV assumes the full hedge, real
    equity runs with fraction h of the target short; detection
    after L weeks re-anchors published to real) and are read
    back from ``results_t48_prova_hedge.csv``. Full analysis in
    ``teses-radicais/T48_prova-do-hedge.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 48).
    """
    print("\n== Scenario 61 — T48: proof of hedge ==")
    print("The published NAV assumes a short nobody checked. With")
    print("no hedge, real equity is idle cash (90,000.00 on every")
    print("path) while the published NAV travels alone: flat BTC")
    print("still grows a 3,708.98 phantom-funding gap in 52 weeks,")
    print("and the crash publishes 323,097.62 over 90,000.00 real")
    print("(27.86 cents per published dollar — the first 27.86% of")
    print("supply redeeming at published NAV drains everything).")
    print("Detection lag is a risk parameter: in the crash, proof")
    print("in 1 week ends at 293,525.80, in 4 weeks at 220,081.66.")
    print("Skipping the hedge even beats the package sideways")
    print("(90,000.00 vs 58,200.46 published) — the holder pays")
    print("the crash tail. Source: sim_t48_prova_hedge.py /")
    print("results_t48_prova_hedge.csv — cross-referenced here,")
    print("not recomputed.")
    try:
        with open(T48_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t48_prova_hedge.csv not found — run sim_t48_prova_hedge.py to generate it.")
        return
    wanted = [
        ("T48-A", "flat 52w"),
        ("T48-B", "volatile +10%/-9.09%"),
        ("T48-C", "crash -10% x13"),
        ("T48-E", "rally +50% x2"),
        ("T48-G", "jump +100%"),
        ("T48-I", "rebound -50%/+90%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t48_prova_hedge.csv: {', '.join(missing)} — re-run sim_t48_prova_hedge.py.")
        return
    cols = ["integro_usd", "sem_hedge_nunca_usd",
            "meio_hedge_nunca_usd", "sem_hedge_detecta_1sem_usd",
            "sem_hedge_detecta_4sem_usd", "sem_hedge_gap_max_usd",
            "sem_hedge_gap_min_usd"]
    print(f"{'case':<32} | " + " | ".join(f"{c:>16}" for c in cols))
    print("-" * 140)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<32} | " + " | ".join(
            f"{float(r[c]):>16,.2f}" for c in cols))
    print("Read: proof frequency caps silent impairment; declare")
    print("L and the residual rule. Decide with section-10,")
    print("Tese 4, T42 and T43.")

def print_t49_comparison():
    """Scenario 62 — T49 stale oracle (preco velho).

    Numbers come from ``sim_t49_oraculo_parado.py`` (published
    NAV 90,000 at the stale print, true equity 90,000*(1-r);
    mint/redeem at the stale price is a free option against
    whoever stays; the 1% divergence pause cannot see both
    feeds frozen together) and are read back from
    ``results_t49_oraculo_parado.csv``. Full analysis in
    ``teses-radicais/T49_oraculo-parado.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 49).
    """
    print("\n== Scenario 62 — T49: stale oracle ==")
    print("Divergence measures one feed against the other, not")
    print("against the market: both frozen together means zero")
    print("divergence and no pause, while flow at the stale price")
    print("extracts 1,800.00 at +20% real and 4,500.00 at +50%")
    print("(f=10%). Pausing only mint leaves the bigger leak")
    print("open — stale redeem has no denominator and drains:")
    print("at +90% real, redeeming 10% of supply at the stale")
    print("price takes the whole 9,000.00 true equity. With one")
    print("feed alive the 1% trigger caps extraction at 90.00;")
    print("the 0.1% flow fee covers 9.00 of it. Source:")
    print("sim_t49_oraculo_parado.py /")
    print("results_t49_oraculo_parado.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T49_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t49_oraculo_parado.csv not found — run sim_t49_oraculo_parado.py to generate it.")
        return
    wanted = [
        ("T49-A", "real 0% (control)"),
        ("T49-D", "real -5%"),
        ("T49-E", "real +5%"),
        ("T49-F", "real -20%"),
        ("T49-G", "real +20%"),
        ("T49-I", "real +50%"),
        ("T49-J", "real +90%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t49_oraculo_parado.csv: {', '.join(missing)} — re-run sim_t49_oraculo_parado.py.")
        return
    cols = ["equity_verdadeira_usd", "sem_pausa_usd",
            "pausa_so_mint_usd", "pausa_so_resgate_usd",
            "gatilho_1pct_observavel_usd", "ambos_congelados_usd",
            "preco_quem_fica_usd"]
    print(f"{'case':<22} | " + " | ".join(f"{c:>24}" for c in cols))
    print("-" * 196)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<22} | " + " | ".join(
            f"{float(r[c]):>24,.2f}" for c in cols))
    print("Read: declare print freshness (max age) next to the")
    print("1% divergence pause; stale redeem is the draining")
    print("side. Decide with section-10, Tese 4, T34, T40, T42.")

def print_t50_comparison():
    """Scenario 63 — T50 bridge / trapped margin (ponte).

    Numbers come from ``sim_t50_ponte_margem.py`` (local buffer
    b that never crosses the bridge; payoff identical for every
    b while the short lives, frontier 1-b, floor b*NAV only if
    margin is non-recourse) and are read back from
    ``results_t50_ponte_margem.csv``. Full analysis in
    ``teses-radicais/T50_ponte-margem-presa.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 50).
    """
    print("\n== Scenario 63 — T50: bridge / trapped margin ==")
    print("Margin on another chain has three unpriced states:")
    print("in transit (unhedged), trapped (bridge halted,")
    print("redemption queued) and lost. A local buffer b costs")
    print("no drag on normal paths (flat/volatile/crash are")
    print("identical for every b) — it costs frontier: margin")
    print("zeroes at +100%*(1-b). The floor is real only if")
    print("margin is non-recourse: at +100% buffer20 keeps")
    print("18,727.25 and buffer50 46,818.11 where the package")
    print("zeroes; with recourse every column collapses to the")
    print("package. Bridge halted, 50% redeeming: buffer20 pays")
    print("18,000.00 now, 27,000.00 queues; b=0 pays nothing.")
    print("Source: sim_t50_ponte_margem.py /")
    print("results_t50_ponte_margem.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T50_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t50_ponte_margem.csv not found — run sim_t50_ponte_margem.py to generate it.")
        return
    wanted = [
        ("T50-A", "flat 52w"),
        ("T50-B", "volatile +10%/-9.09%"),
        ("T50-C", "crash -10% x13"),
        ("T50-D", "ambush +10%/+90%"),
        ("T50-E", "jump +85%"),
        ("T50-F", "jump +100%"),
        ("T50-G", "rally +50% x2"),
        ("T50-H", "reversal +60%/-50%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t50_ponte_margem.csv: {', '.join(missing)} — re-run sim_t50_ponte_margem.py.")
        return
    cols = ["pacote_b0_usd", "buffer10_usd", "buffer20_usd",
            "buffer50_usd", "buffer20_sem_rehedge_usd"]
    print(f"{'case':<28} | " + " | ".join(f"{c:>24}" for c in cols))
    print("-" * 158)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<28} | " + " | ".join(
            f"{float(r[c]):>24,.2f}" for c in cols))
    print("Read: buffer trades frontier for a floor that exists")
    print("only without recourse; measure recourse/maintenance/")
    print("bridge latency in M4/M7. Decide with section-10,")
    print("Tese 4, T27, T40, T42.")

def print_t51_comparison():
    """Scenario 64 — T51 maintenance margin (margem de manutencao).

    Numbers come from ``sim_t51_margem_manutencao.py`` (the
    package frontier +100% assumes maintenance margin mm=0;
    liquidation fires at r*=(1-mm)/(1+mm), residual
    E*2mm/(1+mm) if execution is at the limit, zero in a gap)
    and are read back from
    ``results_t51_margem_manutencao.csv``. Full analysis in
    ``teses-radicais/T51_margem-de-manutencao.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 51).
    """
    print("\n== Scenario 64 — T51: maintenance margin ==")
    print("The published +100% frontier assumes mm=0. Real")
    print("venues liquidate at r*=(1-mm)/(1+mm): mm=5% ->")
    print("+90.48%, mm=10% -> +81.82%, mm=25% -> +60.00%.")
    print("mm costs no drag on flat/volatile/crash paths; it")
    print("costs frontier and truncates: at +100% mm10 keeps")
    print("17,024.77 and mm25 37,454.49 where the package")
    print("zeroes — but mm10 in a gap zeroes too, so the")
    print("floor is execution, not a rule. Liquidation looks")
    print("at the intraweek peak, not the weekly close:")
    print("+90%/-50% closes -5% (package 98,389.38) yet mm10")
    print("liquidates at the peak and ends at 17,024.77.")
    print("Source: sim_t51_margem_manutencao.py /")
    print("results_t51_margem_manutencao.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T51_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t51_margem_manutencao.csv not found — run sim_t51_margem_manutencao.py to generate it.")
        return
    wanted = [
        ("T51-A", "flat 52w"),
        ("T51-B", "volatile +10%/-9.09%"),
        ("T51-C", "crash -10% x13"),
        ("T51-D", "ambush +10%/+90%"),
        ("T51-E", "jump +85%"),
        ("T51-F", "jump +100%"),
        ("T51-G", "rally +50% x2"),
        ("T51-H", "reversal +60%/-50%"),
        ("T51-I", "intra +60%/-50% close -20%"),
        ("T51-J", "intra +90%/-50% close -5%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t51_margem_manutencao.csv: {', '.join(missing)} — re-run sim_t51_margem_manutencao.py.")
        return
    cols = ["pacote_mm0_usd", "mm1_usd", "mm5_usd",
            "mm10_usd", "mm25_usd", "mm10_gap_usd"]
    print(f"{'case':<28} | " + " | ".join(f"{c:>24}" for c in cols))
    print("-" * 184)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<28} | " + " | ".join(
            f"{float(r[c]):>24,.2f}" for c in cols))
    print("Read: publish the frontier as a function of the")
    print("venue mm; measure mm table/tiers/hikes in M4.")
    print("Decide with section-10, Tese 7, T32, T43, T44, T50.")


def print_t52_comparison():
    """Scenario 65 — T52 direct wBTC transfer / donation (doacao direta).

    Numbers come from ``sim_t52_doacao_direta.py`` (the vault NAV is
    stored-NAV accounting while the short is open, so a direct
    transfer does not move the DOWN price; the balance only enters
    the NAV with the short closed or in the full-redemption sweep
    to insurance) and are read back from
    ``results_t52_doacao_direta.csv``. Full analysis in
    ``teses-radicais/T52_doacao-direta.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 52).
    """
    print("\n== Scenario 65 — T52: direct transfer / donation ==")
    print("With the short open the NAV is stored-NAV accounting,")
    print("not balance-based: donating 10 BTC after a 0.001 BTC")
    print("deposit leaves the DOWN price at 100.10 and the next")
    print("1 BTC deposit mints a normal 898.2009 DOWN — the")
    print("inflation attack loses the full 10 BTC to the")
    print("insurance sweep. Even balance-based (ERC-4626")
    print("counterfactual, price 1,001,101.10) 18-decimal DOWN")
    print("kills the rounding leg: attacker net -0.0091 BTC.")
    print("The real risk is the fat-finger: a direct 1 BTC")
    print("transfer mints 0, moves nothing, and only surfaces")
    print("as 1.0010 BTC of insurance at full redemption — no")
    print("automatic way back. State decides the destination:")
    print("after emergencyClose the NAV turns balance-based,")
    print("the same 1 BTC doubles the price to 200.20 and")
    print("incumbent holders capture it (next deposit mints")
    print("449.1005 instead of 899.1000 DOWN); in a terminal")
    print("vault it cannot revive the NAV, and in a +150% jump")
    print("it covers the 0.2 BTC shortfall for venue/insurance,")
    print("never for holders (0.8000 BTC insurance remains).")
    print("Source: sim_t52_doacao_direta.py /")
    print("results_t52_doacao_direta.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T52_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t52_doacao_direta.csv not found — run sim_t52_doacao_direta.py to generate it.")
        return
    wanted = [
        ("T52-A", "inflation attack, short open"),
        ("T52-B", "attack, balance-NAV counterfactual"),
        ("T52-C", "fat-finger, normal operation"),
        ("T52-D", "donation before 1st deposit"),
        ("T52-E", "donation after emergencyClose"),
        ("T52-F", "donation to terminal vault"),
        ("T52-G", "donation as buffer, +150% jump"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t52_doacao_direta.csv: {', '.join(missing)} — re-run sim_t52_doacao_direta.py.")
        return
    cols = ["doacao_btc", "preco_down_usd", "down_novo_deposito",
            "doador_liquido_btc", "seguro_final_btc"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 158)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: document direct transfer = donation to")
    print("insurance; sweep the excess visibly. No new")
    print("arbitrary-withdrawal power without demand.")
    print("Decide with section-10 package and T42.")


def print_t53_comparison():
    """Scenario 66 — T53 fixed cost per lot / minimum NAV.

    Numbers come from ``sim_t53_custo_fixo_keeper.py`` (drag =
    lots/year * F / NAV, F grades US$ 0.50/5/50/500 per lot with no
    source in repo, flat BTC) and are read back from
    ``results_t53_custo_fixo_keeper.csv``. Full analysis in
    ``teses-radicais/T53_custo-fixo-keeper.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 53).
    """
    print("\n== Scenario 66 — T53: fixed cost per lot / minimum NAV ==")
    print("Every cost priced so far is proportional; the fixed")
    print("gas+keeper cost per settlement lot was unmodeled.")
    print("At the model NAV (US$ 90k) the weekly package at")
    print("F=US$ 50/lot adds 2.8889%/year of fixed drag — almost")
    print("triple its proportional cost (-1.55%/year); at F=5 it")
    print("adds 0.2889%/year. Daily at F=5 costs 2.0278%/year")
    print("fixed, and T23 tranches (364 lots/year) pay 1.73pp/year")
    print("more than the single weekly lot at F=5. Keeper reward")
    print("of 0.1% of NAV/lot is US$ 90 at US$ 90k — covers F=50,")
    print("not F=500; flat BTC at F=500 weekly zeroes the vault")
    print("in 3.46 years. Minimum NAV for drag <= 0.10%/year:")
    print("US$ 260k at weekly F=5, US$ 2.6M at F=50.")
    print("Source: sim_t53_custo_fixo_keeper.py /")
    print("results_t53_custo_fixo_keeper.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T53_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t53_custo_fixo_keeper.csv not found — run sim_t53_custo_fixo_keeper.py to generate it.")
        return
    wanted = [
        ("T53-B", "weekly F=5 NAV=90k"),
        ("T53-C", "weekly F=50 NAV=90k"),
        ("T53-D", "weekly F=500 NAV=90k"),
        ("T53-E", "daily F=5 NAV=90k"),
        ("T53-G", "tranches x7 F=5 NAV=90k"),
        ("T53-H", "monthly F=50 NAV=90k"),
        ("T53-J", "weekly F=50 NAV=9M"),
        ("T53-L", "user round-trip F=5 ticket=100"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t53_custo_fixo_keeper.csv: {', '.join(missing)} — re-run sim_t53_custo_fixo_keeper.py.")
        return
    cols = ["lotes_ano", "custo_fixo_usd", "custo_anual_usd",
            "drag_anual_pct", "nav_min_drag_0_1pct_usd"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 158)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: measure F in M4; declare minimum NAV as a")
    print("function of F. Decide with section-10 package,")
    print("T17, T23, T35, T43.")



def print_t54_comparison():
    """Scenario 67 — T54 collateral depeg x BTC move.

    Numbers come from ``sim_t54_depeg_colateral.py`` (shortfall =
    d*P: a 10% wBTC discount is 3.33% of published NAV after a -50%
    crash and 30.00% after a +50% rally; death boundary falls from
    +100% to +81.82%; the redemption run extraction f*d*(P-NAV_pub)
    flips sign with the BTC direction) and are read back from
    ``results_t54_depeg_colateral.csv``. Full analysis in
    ``teses-radicais/T54_depeg-colateral.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 54).
    """
    print("\n== Scenario 67 — T54: collateral depeg x BTC move ==")
    print("RISKS section 6 says wBTC can depeg; T45 priced 10% with")
    print("BTC flat. The interaction: shortfall = d*P, so the same")
    print("10% discount is 3.33% of published NAV after a -50% crash")
    print("(real US$ 130,500) and 30.00% after a +50% rally (real")
    print("US$ 31,500); at +90% published NAV is US$ 9,000 over real")
    print("equity of -US$ 8,100. Death boundary: +81.82% at d=10%,")
    print("+60.00% at d=25%, not +100%. Redemption extraction flips")
    print("sign with BTC direction (+US$ 900 rally / -US$ 900 crash")
    print("for a 10% flow); mint-and-sell at published extracts")
    print("US$ 891 net. The BTC/USD oracle cannot see the wBTC/BTC")
    print("basis: divergence is zero, the >1% pause never trips.")
    print("Source: sim_t54_depeg_colateral.py /")
    print("results_t54_depeg_colateral.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T54_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t54_depeg_colateral.csv not found — run sim_t54_depeg_colateral.py to generate it.")
        return
    wanted = [
        ("T54-B", "wBTC d=10% BTC flat"),
        ("T54-C", "wBTC d=10% BTC -50%"),
        ("T54-D", "wBTC d=10% BTC +50%"),
        ("T54-E", "wBTC d=10% BTC +90%"),
        ("T54-H", "wBTC d=25% BTC flat"),
        ("T54-I", "redeem 10% d=10% BTC +50%"),
        ("T54-J", "redeem 10% d=10% BTC -50%"),
        ("T54-L", "mint 10% d=10% sell at pub"),
        ("T54-M", "USDC package d=10% BTC +50%"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t54_depeg_colateral.csv: {', '.join(missing)} — re-run sim_t54_depeg_colateral.py.")
        return
    cols = ["nav_publicado_usd", "equity_real_usd",
            "shortfall_pct_nav_pub", "fronteira_morte_pct",
            "extracao_fluxo_usd"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 158)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: measure the wBTC/BTC basis in M4/M9; if a pause,")
    print("mint-only on the basis. Decide with section-10 package,")
    print("T40, T42, T45, T51.")


def print_t55_comparison():
    """Scenario 68 — T55 issuer freeze of the collateral.

    Numbers come from ``sim_t55_congelamento_emissor.py`` (README
    says nobody can freeze DOWN; true of the token, but the backing
    is an issued asset -- if its issuer freezes the vault address,
    DOWN stays transferable and redemption pays zero: published
    US$ 90,000, liquid US$ 0 at phi=100%. Split balances cap phi
    only if uncorrelated, and the redemption race still zeroes
    stayers at rho=0 for any phi) and are read back from
    ``results_t55_congelamento_emissor.csv``. Full analysis in
    ``teses-radicais/T55_congelamento-emissor.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 55).
    """
    print("\n== Scenario 68 — T55: issuer freeze of collateral ==")
    print("Nobody can freeze DOWN itself; the backing is issued.")
    print("Phi=100% (single vault address): published US$ 90,000,")
    print("liquid US$ 0 -- and a -50% crash only raises the trapped")
    print("published NAV to US$ 135,000. Split balances cap phi if")
    print("the freeze is uncorrelated, but the redemption race at")
    print("published price still extracts (1-phi)*phi*(1-rho)*NAV")
    print("(US$ 22,500 at phi=50%, US$ 8,100 at phi=10%, rho=0) and")
    print("leaves stayers at US$ 0. Full recovery (rho=100%) makes")
    print("it a pure liquidity race. Mint open during the freeze")
    print("subsidises incumbents by US$ 4,090.91 on a 10% flow")
    print("(phi=50%, rho=0); full pause and pro-rata in-kind both")
    print("zero the extraction. Phi/rho grades have no source;")
    print("which collateral assets expose an issuer freeze is M4.")
    print("Source: sim_t55_congelamento_emissor.py /")
    print("results_t55_congelamento_emissor.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T55_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t55_congelamento_emissor.csv not found — run sim_t55_congelamento_emissor.py to generate it.")
        return
    wanted = [
        ("T55-B", "phi=100% rho=0 single address"),
        ("T55-C", "phi=100% rho=100% delay only"),
        ("T55-D", "phi=50% rho=0 max race"),
        ("T55-F", "phi=10% rho=0 max race"),
        ("T55-G", "phi=50% rho=50% max race"),
        ("T55-I", "mint 10% phi=50% rho=0"),
        ("T55-J", "pro-rata in-kind phi=50% rho=0"),
        ("T55-L", "phi=100% BTC -50% post-settle"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t55_congelamento_emissor.csv: {', '.join(missing)} — re-run sim_t55_congelamento_emissor.py.")
        return
    cols = ["nav_publicado_usd", "liquido_usd", "equity_real_usd",
            "extracao_corrida_usd", "preco_quem_fica_usd"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 158)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: verify issuer-freeze power per collateral asset")
    print("in M4; declare the redemption rule under freeze with")
    print("T42. Decide with section-10 package, T27, T42, T45, T54.")


def print_t56_comparison():
    """Scenario 69 — T56 ancillary rights on the backing.

    Numbers come from ``sim_t56_direitos_acessorios.py`` (losses on
    the backing are priced by T42/T54/T55 and deliberate yield by
    T22, but an accidental gain -- fork, airdrop, points -- has no
    ownership rule: uncounted, redeeming at 100 donates the
    windfall to stayers; minting before a fixed W is counted
    dilutes incumbents; counted at face with a haircut it recreates
    T42's run) and are read back from
    ``results_t56_direitos_acessorios.csv``. Full analysis in
    ``teses-radicais/T56_direitos-acessorios.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 56).
    """
    print("\n== Scenario 69 — T56: ancillary rights (fork/airdrop) ==")
    print("Losses on the backing are priced; an accidental gain")
    print("has no ownership rule. W=10% of NAV uncounted: redeem")
    print("50% at published 100 (fair 110) transfers US$ 4,500 to")
    print("stayers (price 120); redeem 90% leaves stayers at 200.")
    print("Mint 10% before a FIXED W is counted extracts US$ 818.18")
    print("(price 109.09); mint before the snapshot with W")
    print("proportional to the balance dilutes nobody (110).")
    print("Counted at face with 50% haircut (published 110, true")
    print("105), redeem 10% extracts US$ 450 -- T42 in reverse.")
    print("Venue/custodian keeping W costs holders the full")
    print("US$ 9,000; W to insurance keeps price 100 and extends")
    print("the frontier to +110%; in-kind claim zeroes the race.")
    print("W grades illustrative, no source; pass-through terms")
    print("per collateral/venue are M4 verification.")
    print("Source: sim_t56_direitos_acessorios.py /")
    print("results_t56_direitos_acessorios.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T56_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t56_direitos_acessorios.csv not found — run sim_t56_direitos_acessorios.py to generate it.")
        return
    wanted = [
        ("T56-B", "W=10% counted pro-rata"),
        ("T56-D", "W=10% uncounted redeem 50%"),
        ("T56-E", "W=10% uncounted redeem 90%"),
        ("T56-F", "mint 10% before fixed W=10%"),
        ("T56-H", "mint 10% W proportional"),
        ("T56-I", "W face haircut 50% redeem 10%"),
        ("T56-J", "venue/custodian keeps W=10%"),
        ("T56-K", "W=10% to insurance (+110%)"),
        ("T56-O", "W=10% after NAV zero"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t56_direitos_acessorios.csv: {', '.join(missing)} — re-run sim_t56_direitos_acessorios.py.")
        return
    cols = ["windfall_usd", "preco_publicado_usd",
            "preco_real_quem_fica_usd", "transferencia_fluxo_usd",
            "equity_real_usd"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 158)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: verify fork/airdrop pass-through per collateral")
    print("and venue in M4; declare ownership/counting rule with")
    print("T42/T55. Decide with section-10 package, T22, T40, T42,")
    print("T55.")


def print_t57_comparison():
    """Scenario 70 — T57 venue migration window (delta 0 or -2).

    Numbers come from ``sim_t57_migracao_venue.py`` (T27 splits the
    short and T50 prices trapped margin, but moving the short
    between venues/adapters while live was never priced:
    close-first leaves delta 0, open-first delta -2 with the death
    frontier halved to +50%) and are read back from
    ``results_t57_migracao_venue.csv``. Full analysis in
    ``teses-radicais/T57_migracao-venue.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 57).
    """
    print("\n== Scenario 70 — T57: venue migration window ==")
    print("Moving the short while live: close-first = delta 0,")
    print("open-first = delta -2. BTC +10% in the window errs")
    print("US$ 9,000 vs target either way, but only overlap")
    print("kills: frontier halves to +50% (NAV 0 vs target")
    print("45,000; +60% raw shortfall 18,000) and needs a")
    print("second margin (pre-positioned capital or 45/45")
    print("split, each leg 2x). Tranches divide the error by k")
    print("(k=10: US$ 900 at +10%); migrating at the weekly")
    print("settlement makes the fee incremental-zero vs US$ 54")
    print("mid-epoch. Stuck window dominates: 7d gap at")
    print("-10%/day delivers 90,000 vs 136,953.28 target; 4d")
    print("overlap at +10%/day leaves 6,462 vs 48,231. Atomic")
    print("close+open would zero the error if a venue pair")
    print("allows it -- unverified, M4. Move grades illustrative.")
    print("Source: sim_t57_migracao_venue.py /")
    print("results_t57_migracao_venue.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T57_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t57_migracao_venue.csv not found — run sim_t57_migracao_venue.py to generate it.")
        return
    wanted = [
        ("T57-B", "close-first gap delta0 BTC+10%"),
        ("T57-C", "close-first gap delta0 BTC-10%"),
        ("T57-D", "open-first overlap delta-2 BTC+10%"),
        ("T57-F", "overlap delta-2 BTC+50% frontier"),
        ("T57-G", "overlap delta-2 BTC+60%"),
        ("T57-H", "tranches k=10 close BTC+10%"),
        ("T57-L", "mid-epoch migration fee"),
        ("T57-M", "at weekly settlement incremental"),
        ("T57-P", "stuck gap 7d BTC-10%/day"),
        ("T57-Q", "stuck overlap 4d BTC+10%/day"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t57_migracao_venue.csv: {', '.join(missing)} — re-run sim_t57_migracao_venue.py.")
        return
    cols = ["delta", "btc_move_pct", "nav_usd", "nav_alvo_usd",
            "erro_vs_alvo_usd"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 158)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: declare default sequence/max window in the")
    print("section-10 package; measure atomicity, overlap margin")
    print("and per-leg wall time in M4. Decide with section-10")
    print("package, Tese 4, T23, T27, T35, T50.")


def print_t58_comparison():
    """Scenario 71 — T58 compromised owner key (extraction vs
    destruction ceilings).

    Numbers come from ``sim_t58_chave_owner.py`` (WHITEPAPER
    section 11 lists the single-key owner's powers but never
    prices a compromised key: extraction is capped low --
    setVault locked, 10 bps fee cap, only withdrawInsurance
    drains directly -- while destruction is uncapped: pause +
    renounce locks the NAV, emergencyClose kills the delta,
    owner rebalance is unguarded) and are read back from
    ``results_t58_chave_owner.csv``. Full analysis in
    ``teses-radicais/T58_chave-owner-comprometida.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 58).
    """
    print("\n== Scenario 71 — T58: compromised owner key ==")
    print("Extraction ceiling is low: setVault locked (unbacked")
    print("mint 0), fee endgame captures 81, direct drain is")
    print("withdrawInsurance only (900/4,500/9,000 at insurance")
    print("1/5/10% of NAV, published NAV unmoved); pause + buy")
    print("10% at -25% secondary discount nets 2,241. Destruction")
    print("ceiling is not: pause + renounce locks 90,000 (loss")
    print("81,000 at 10% recovery grade), emergencyClose at")
    print("BTC -50% delivers 90,000 vs 135,000 target, owner")
    print("rebalance burn 10/day x 7d leaves 76,066.48 if each")
    print("call re-settles in full (M4-conditional). Timelock on")
    print("the insurance withdrawal protects holders (exit fee")
    print("90), not the fund; multisig 2-of-3 zeroes one key.")
    print("Grades illustrative, no source.")
    print("Source: sim_t58_chave_owner.py /")
    print("results_t58_chave_owner.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T58_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t58_chave_owner.csv not found — run sim_t58_chave_owner.py to generate it.")
        return
    wanted = [
        ("T58-C", "drain insurance 5% of NAV"),
        ("T58-E", "setVault locked unbacked mint"),
        ("T58-F", "fee 10bps endgame capture"),
        ("T58-H", "pause buy 10% at -25% discount"),
        ("T58-I", "pause+renounce locks NAV forever"),
        ("T58-J", "emergencyClose BTC-50% delta dead"),
        ("T58-L", "owner rebalance 10/day 7d burn"),
        ("T58-N", "timelock withdrawal holders exit"),
        ("T58-O", "multisig 2-of-3 single key"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t58_chave_owner.csv: {', '.join(missing)} — re-run sim_t58_chave_owner.py.")
        return
    cols = ["extracao_usd", "perda_holder_usd", "nav_restante_usd",
            "perda_pct_nav"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 136)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: declare the power-by-layer matrix in the")
    print("section-10 package (value = multisig + timelock;")
    print("pause = single key with auto-expiry); verify repeat-")
    print("rebalance settlement in M4. Decide with section-10")
    print("package, T35, T40, T57.")


def print_t59_comparison():
    """Scenario 72 — T59 lost DOWN / ghost supply (trapped NAV).

    Numbers come from ``sim_t59_down_perdido.py`` (no thesis prices
    the holder losing the DOWN itself: unlike lost BTC, lost DOWN
    benefits nobody -- the ghost stays in totalSupply so the price
    does not move, and mint-at-NAV caps any scarcity premium; the
    trapped share follows the NAV and blocks the full-redemption
    orphan sweep forever) and are read back from
    ``results_t59_down_perdido.csv``. Full analysis in
    ``teses-radicais/T59_down-perdido.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 59).
    """
    print("\n== Scenario 72 — T59: lost DOWN (ghost supply) ==")
    print("Lost DOWN benefits nobody: at 10% of supply lost, 9,000")
    print("of NAV is trapped, price unmoved at 100.00, scarcity")
    print("premium capped at 100.10 (mint + 10 bps). Trapped value")
    print("follows the NAV (13,500 at BTC -50%, 4,500 at +50%) and")
    print("blocks the orphan sweep (needs totalSupply == 0): active")
    print("holders all redeeming leaves a ghost vault, short 2x the")
    print("trapped 9,000, keeper fixed cost 260/yr at F=5/week,")
    print("2,600/yr at F=50/week. Loss of 1.0%/yr for 10 years is")
    print("9.5618% ghost (8,605.61 at flat NAV). Inactivity sweep")
    print("to remaining holders jumps price to 111.1111 and hands")
    print("them the 9,000 -- or confiscates the dormant cold")
    print("wallet; liveness-proof gas of 5 is 5% of a 100 balance,")
    print("0.05% of 10,000. Grades illustrative, no source; the")
    print("true lost share is unobservable on-chain.")
    print("Source: sim_t59_down_perdido.py /")
    print("results_t59_down_perdido.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T59_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t59_down_perdido.csv not found — run sim_t59_down_perdido.py to generate it.")
        return
    wanted = [
        ("T59-D", "lost 10% of supply"),
        ("T59-E", "lost 25% of supply"),
        ("T59-F", "lost 10% BTC-50%"),
        ("T59-G", "lost 10% BTC+50%"),
        ("T59-H", "scarcity premium cap mint+fee"),
        ("T59-I", "active redeem all ghost stays"),
        ("T59-K", "ghost vault keeper F=50/week"),
        ("T59-N", "loss 1.0%/yr for 10 years"),
        ("T59-O", "inactivity sweep to remaining 10%"),
        ("T59-Q", "dormant alive swept loses all"),
        ("T59-R", "liveness proof F=5 balance 100 pct"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t59_down_perdido.csv: {', '.join(missing)} — re-run sim_t59_down_perdido.py.")
        return
    cols = ["nav_preso_usd", "float_ativo_usd", "preco_down_usd",
            "extra_usd"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 136)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: declare the fate of lost DOWN in the section-10")
    print("package (trapped forever vs sweep vs ghost wind-down")
    print("with redemption from insurance); decide with section-10")
    print("package, T38, T40, T43, T53.")


def print_t60_comparison():
    """Scenario 73 — T60 denomination drift (unit price).

    Numbers come from ``sim_t60_denominacao.py`` (the US$ 100 unit
    is arbitrary and drifts: BTC +1%/day grinds DOWN to US$ 2.55
    in a year and US$ 1 in 458 days; BTC -1%/day inflates it to
    US$ 3,778 in a year; cost drag alone at 0.30%/day reaches
    US$ 1 in 1,533 days with BTC flat, while the section-10
    package leaves it at US$ 98.45 after a year; a US$ 0.01 tick
    is 10% of price at US$ 0.10; fixing the unit later means a
    token migration, deciding ex ante is paper) and are read back
    from ``results_t60_denominacao.csv``. Full analysis in
    ``teses-radicais/T60_denominacao.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 60).
    """
    print("\n== Scenario 73 — T60: denomination drift ==")
    print("The US$ 100 unit drifts: BTC +0.5%/day for a year (BTC")
    print("6.17x) takes DOWN to 16.05; +1%/day to 2.55 in a year,")
    print("US$ 1 in 458 days, US$ 0.10 in 687 days. BTC -1%/day")
    print("inflates the unit to 3,778 in a year, 10,000 in 463")
    print("days. Drag alone, BTC flat: 0.18%/day halves it to")
    print("51.81 in a year, 0.30%/day reaches US$ 1 in 1,533 days;")
    print("the section-10 package (-1.55%/yr) leaves 98.45. A")
    print("0.01 tick is 0.01% of price at 100, 1% at US$ 1, 10% at")
    print("US$ 0.10. Each 10x of initial price buys 229 days at")
    print("+1%/day. Reverse split/split 100:1 restores 100")
    print("arithmetically but needs a token migration. Constant-")
    print("return hand paths, no real history (M9); tick")
    print("illustrative, no venue tick quoted in the repo.")
    print("Source: sim_t60_denominacao.py /")
    print("results_t60_denominacao.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T60_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t60_denominacao.csv not found — run sim_t60_denominacao.py to generate it.")
        return
    wanted = [
        ("T60-C", "BTC +0.5%/day 365d"),
        ("T60-D", "BTC +1.0%/day 365d"),
        ("T60-G", "BTC +1.0%/day to US$ 1"),
        ("T60-K", "BTC -1.0%/day 365d"),
        ("T60-L", "BTC -1.0%/day to US$ 10000"),
        ("T60-N", "drag 0.30%/day 365d BTC flat"),
        ("T60-O", "drag 0.30%/day to US$ 1"),
        ("T60-P", "package -1.55%/yr 365d"),
        ("T60-T", "tick 0.01 at US$ 0.10 pct"),
        ("T60-W", "start US$ 1000 to US$ 1 at +1%/day"),
        ("T60-X", "reverse split 100:1 at US$ 1"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t60_denominacao.csv: {', '.join(missing)} — re-run sim_t60_denominacao.py.")
        return
    cols = ["preco_down_usd", "dias", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: declare the denomination policy in the section-10")
    print("package (never split vs band with migration vs higher")
    print("initial price), with T59. Decide with section-10")
    print("package, T38, T40, T59.")


def print_t61_comparison():
    """Scenario 74 — T61 anchor phase (where the day boundary falls).

    Numbers come from ``sim_t61_fase_ancora.py`` (BTC trades 24/7,
    so the daily boundary is an arbitrary clock choice: the same
    round trip inside one anchor day leaves DOWN at US$ 100, split
    at the peak of a +50% spike it leaves US$ 66.67, split at the
    trough of a -50% crash the reversion day is +100% and DOWN is
    wiped out at US$ 0 with BTC back where it started; staggering
    2/4/24 cohorts dilutes the crash to 50/75/95.83) and are read
    back from ``results_t61_fase_ancora.csv``. Full analysis in
    ``teses-radicais/T61_fase-ancora.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 61).
    """
    print("\n== Scenario 74 — T61: anchor phase ==")
    print("The daily boundary is a clock choice: a round trip inside")
    print("one anchor day leaves DOWN at 100. Split at the peak of a")
    print("+50% spike: 66.67. Split at the trough of a -50% crash:")
    print("0 — wiped out with BTC back where it started. Ten split")
    print("spikes compound to 1.73. Staggered cohorts 2/4/24 dilute")
    print("the crash to 50.00/75.00/95.83 (stylised: one cohort")
    print("straddles). Uniform phase, 2h excursion: expected 97.22")
    print("(spike) / 91.67 (crash); 12h: 83.33 / 50.00. Hand paths,")
    print("no real history (M9); phase assumptions illustrative.")
    print("Source: sim_t61_fase_ancora.py /")
    print("results_t61_fase_ancora.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T61_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t61_fase_ancora.csv not found — run sim_t61_fase_ancora.py to generate it.")
        return
    wanted = [
        ("T61-A", "round trip inside the day"),
        ("T61-B3", "spike +50% split at peak"),
        ("T61-C3", "crash -50% split at trough"),
        ("T61-D", "10 split spikes +50%"),
        ("T61-F2", "2 staggered cohorts, crash"),
        ("T61-F24", "24 staggered cohorts, crash"),
        ("T61-H2", "uniform phase 2h crash expected"),
        ("T61-H12", "uniform phase 12h crash expected"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t61_fase_ancora.csv: {', '.join(missing)} — re-run sim_t61_fase_ancora.py.")
        return
    cols = ["preco_down_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: declare the anchor-phase policy in the section-10")
    print("package (anchor hour, keeper-delay rule, staggered")
    print("cohorts or not), measured per phase in M9. Decide with")
    print("section-10 package, T31, T34, T35, T37.")


def print_t62_comparison():
    """Scenario 75 — T62 secondary liquidity (AMM LP cost).

    Numbers come from ``sim_t62_liquidez_amm.py`` (a constant-product
    DOWN/USDC pool of US$ 90,000 makes the LP short the inverse move:
    IL vs holding -2.02% at DOWN 150 and -5.72% at DOWN 50, only
    sells up to ~US$ 45 beat the 0.10% redemption fee, a US$ 9,000
    exit discounts 16.67% and would need a pool 99.9x the NAV to
    cost at most 0.10%) and are read back from
    ``results_t62_liquidez_amm.csv``. Full analysis in
    ``teses-radicais/T62_liquidez-amm.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 62).
    """
    print("\n== Scenario 75 — T62: secondary liquidity (AMM LP) ==")
    print("Pool US$ 90,000 (450 DOWN at 100 + 45,000 USDC): the LP is")
    print("short the inverse move. IL vs holding: -2.02% at DOWN 150")
    print("(BTC -50%), -5.72% at DOWN 50 (BTC +50%), -42.50% at DOWN")
    print("10 (decay means IL does not unwind). Only sells up to ~US$")
    print("45 beat the 0.10% redemption fee; a US$ 9,000 exit")
    print("discounts 16.67% (US$ 1,500) and needs a US$ 8,991,000")
    print("DOWN side (99.9x NAV) to cost at most 0.10%. LP fee")
    print("break-even volume: 85.79x/14.30x/4.29x the pool at fee")
    print("tiers 0.05/0.30/1.00% (illustrative). Insurance POL burns")
    print("4.29% of the fund on the BTC +50% day. Hand paths, M9.")
    print("Source: sim_t62_liquidez_amm.py /")
    print("results_t62_liquidez_amm.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T62_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t62_liquidez_amm.csv not found — run sim_t62_liquidez_amm.py to generate it.")
        return
    wanted = [
        ("T62-A1", "LP vs hold, DOWN 150 (BTC -50%)"),
        ("T62-A2", "LP vs hold, DOWN 50 (BTC +50%)"),
        ("T62-A4", "LP vs hold, DOWN 10 (deep decay)"),
        ("T62-B4", "sell US$ 9,000 discount cost"),
        ("T62-C1", "pool DOWN side for 9k exit <=0.10%"),
        ("T62-D2", "fee volume to cover IL at 0.30%"),
        ("T62-E1", "insurance POL IL share, DOWN 50"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t62_liquidez_amm.csv: {', '.join(missing)} — re-run sim_t62_liquidez_amm.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: promise redemption at NAV, not a secondary market;")
    print("no insurance-fund POL by default. Decide with section-10")
    print("package, T40, T43, T53.")


def print_t63_comparison():
    """Scenario 76 — T63 fee splitting (redeem fee floor to zero).

    Numbers come from ``sim_t63_fatiamento_taxa.py`` (the redeem fee
    was charged in wBTC with floor division, so at 10 bps any
    redemption below 1,000 sats paid zero fee and splitting 1 BTC
    into 100,101 chunks of 999 sats erased the US$ 90 fee; the
    saving per extra call is capped at 1 sat, break-even gas
    US$ 0.000899/call; the ceil fix applied 2026-12-13 makes the
    split pay 100,101 sats, more than the single fee) and are read
    back from ``results_t63_fatiamento_taxa.csv``. Full analysis in
    ``teses-radicais/T63_fatiamento-taxa.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 63).
    """
    print("\n== Scenario 76 — T63: fee splitting (999-sat chunks) ==")
    print("Redeem fee in wBTC with floor division: below 1,000 sats")
    print("gross the 10 bps fee was zero, so 100,101 chunks of 999")
    print("sats redeemed 1 BTC fee-free (saving US$ 90). Saving per")
    print("extra call is capped at 1 sat (US$ 0.0009 at BTC 90k):")
    print("break-even gas US$ 0.000899/call. Ceil fix applied: the")
    print("split now pays 100,101 sats, more than the single fee;")
    print("minimum redeemable gross 2 sats. Hand arithmetic, M9.")
    print("Source: sim_t63_fatiamento_taxa.py /")
    print("results_t63_fatiamento_taxa.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T63_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t63_fatiamento_taxa.csv not found — run sim_t63_fatiamento_taxa.py to generate it.")
        return
    wanted = [
        ("T63-A1", "largest fee-free chunk, 10 bps (US$)"),
        ("T63-B1", "single 1 BTC redemption fee (US$)"),
        ("T63-B2", "split 999-sat chunks: total fee (US$)"),
        ("T63-B3", "split 1,999-sat chunks: total fee (US$)"),
        ("T63-C1", "break-even gas per extra call (US$)"),
        ("T63-F2", "ceil fix: split total fee (US$)"),
        ("T63-G1", "rounding dust, 100k redemptions max (US$)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t63_fatiamento_taxa.csv: {', '.join(missing)} — re-run sim_t63_fatiamento_taxa.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: fees round up (ceil); splitting is now a penalty.")
    print("Decide ticket minimum with section-10 package, T30,")
    print("T40, T43.")

def print_t64_comparison():
    """Scenario 77 — T64 oracle error inside the 1% band.

    Numbers come from ``sim_t64_erro_oraculo_fronteira.py`` (the
    vault accepts the primary up to 1% from the secondary and prices
    everything off the primary; NAV = NAV0*(2-P/P0), so a 1% price
    error is a NAV error of x/(2-x) percent, x=P/P0: 1% at the
    anchor, 3% at x=1.5, 19% at x=1.9; redeeming 10% of supply at
    the band edge extracts a constant US$ 180, which is 20% of the
    true NAV at x=1.99; false terminal NAV=0 from x=1.9802, masked
    death at x=2 reads NAV US$ 1,782.18) and are read back from
    ``results_t64_erro_oraculo_fronteira.csv``. Full analysis in
    ``teses-radicais/T64_erro-oraculo-fronteira.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 64).
    """
    print("\n== Scenario 77 — T64: oracle error inside the 1% band ==")
    print("Primary accepted up to 1% from the secondary, everything")
    print("priced off the primary: NAV error = x/(2-x) percent per 1%")
    print("of price error (x=P/P0) — 1% at the anchor, 19% at x=1.9.")
    print("Redeem f=10% at the edge extracts a constant US$ 180")
    print("(20% of true NAV at x=1.99); false terminal from x=1.9802;")
    print("masked death at x=2 reads NAV US$ 1,782.18. Keeper on the")
    print("5% deviation caps amplification at ~1.11x. Hand arithmetic, M9.")
    print("Source: sim_t64_erro_oraculo_fronteira.py /")
    print("results_t64_erro_oraculo_fronteira.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T64_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t64_erro_oraculo_fronteira.csv not found — run sim_t64_erro_oraculo_fronteira.py to generate it.")
        return
    wanted = [
        ("T64-A2", "NAV error US$ at x=1.0 (extra=amplification)"),
        ("T64-A5", "NAV error US$ at x=1.5 (extra=amplification)"),
        ("T64-A7", "NAV error US$ at x=1.9 (extra=amplification)"),
        ("T64-B4", "redeem f=10% extraction x=1.99 (extra=% true NAV)"),
        ("T64-C1", "redeem f=100% payout x=1.99 (extra=true NAV)"),
        ("T64-G1", "false terminal x (extra=true NAV there)"),
        ("T64-H1", "masked death read NAV (extra=f=100% payout)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t64_erro_oraculo_fronteira.csv: {', '.join(missing)} — re-run sim_t64_erro_oraculo_fronteira.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: declare the cap in NAV error, scale the band by x,")
    print("guard the terminal settle. Decide with section-10 package,")
    print("Tese 4, T34, T35, T49.")

def print_t65_comparison():
    """Scenario 78 — T65 zombie vault / mass-exit externality.

    Numbers come from ``sim_t65_vault_zumbi.py`` (the fixed batch
    cost F does not shrink when holders redeem: exit fraction f
    multiplies the fixed drag by ~1/(1-f) on whoever stays; at
    F=US$ 5/week a 99% exit leaves NAV US$ 989.10 paying
    26.2865%/yr of fixed cost and zeroing in 3.80 years with BTC
    flat; the retained 10 bps fee pre-funds at most ~18 weeks;
    the 0.1%-of-NAV keeper reward stops covering F after a 94.54%
    exit at F=5, 44.49% at F=50; internalizing one year of F=5
    needs a 29-58 bps exit fee, above the 10 bps cap; the
    wind-down floor where fixed drag equals the package's
    1.55%/yr is NAV US$ 16,774.19 at F=5) and are read back from
    ``results_t65_vault_zumbi.csv``. Full analysis in
    ``teses-radicais/T65_vault-zumbi.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 65).
    """
    print("\n== Scenario 78 — T65: zombie vault (mass-exit externality) ==")
    print("Fixed batch cost does not shrink when holders redeem:")
    print("exit f multiplies fixed drag by ~1/(1-f) on who stays.")
    print("F=US$ 5/week, 99% exit: NAV US$ 989.10, drag 26.2865%/yr,")
    print("zero in 3.80 years with BTC flat; retained 10 bps fee")
    print("pre-funds ~18 weeks max; keeper reward stops covering F")
    print("after 94.54% exit (F=5) / 44.49% (F=50). Hand arithmetic.")
    print("Source: sim_t65_vault_zumbi.py /")
    print("results_t65_vault_zumbi.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T65_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t65_vault_zumbi.csv not found — run sim_t65_vault_zumbi.py to generate it.")
        return
    wanted = [
        ("T65-A1", "exit f=0: remaining NAV (extra=drag %/yr F=5)"),
        ("T65-A3", "exit f=90%: remaining NAV (extra=drag %/yr)"),
        ("T65-A4", "exit f=99%: remaining NAV (extra=drag %/yr)"),
        ("T65-B4", "exit f=99%: years to zero (extra=NAV)"),
        ("T65-C3", "exit f=99%: retained fee (extra=weeks of F=5)"),
        ("T65-D2", "F=5: max exit keeper reward covers (extra=NAV)"),
        ("T65-E3", "exit f=99%: internalizing fee bps (extra=cap)"),
        ("T65-G2", "F=5: wind-down floor NAV (extra=exit f to floor)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t65_vault_zumbi.csv: {', '.join(missing)} — re-run sim_t65_vault_zumbi.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: declare a wind-down NAV floor, or who stays pays")
    print("for who left. Decide with section-10 package, T30, T35,")
    print("T42, T53.")


def print_t66_comparison():
    """Scenario 79 — T66 rebalance-flow feedback.

    Numbers come from ``sim_t66_realimentacao_fluxo.py`` (the
    rebalance delta is pro-cyclical and exact: |trade| = k*NAV*|r|
    with k=4 in the base design, k=2 in the section-10 package;
    with linear impact eta per ADV fraction traded, exogenous moves
    amplify by A = 1/(1-g), g = eta*k*NAV/ADV: at eta=0.10 and
    ADV=US$ 2bn/day, A = 1.0183 at NAV US$ 90M and 1.2195 at
    US$ 900M, an exogenous +82% rally already kills at US$ 900M,
    drag scales with A**2 = 1.4872; the A<=1.01 cap is NAV
    US$ 49.5M, ~US$ 29.8M for A<=1.05 in the stress book) and are
    read back from ``results_t66_realimentacao_fluxo.csv``. Full
    analysis in ``teses-radicais/T66_realimentacao-fluxo.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 66).
    """
    print("\n== Scenario 79 — T66: rebalance-flow feedback ==")
    print("The rebalance delta trades WITH the move: |trade| =")
    print("k*NAV*|r|, k=4 base / k=2 section-10 package. Linear")
    print("impact amplifies exogenous moves by A=1/(1-g):")
    print("eta=0.10, ADV US$ 2bn: A=1.0183 at NAV US$ 90M,")
    print("1.2195 at US$ 900M; exogenous +82% rally kills at")
    print("US$ 900M; drag x A^2 = 1.4872. Hand arithmetic.")
    print("Source: sim_t66_realimentacao_fluxo.py /")
    print("results_t66_realimentacao_fluxo.csv — cross-referenced")
    print("here, not recomputed.")
    try:
        with open(T66_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t66_realimentacao_fluxo.csv not found — run sim_t66_realimentacao_fluxo.py to generate it.")
        return
    wanted = [
        ("T66-A1", "r=+50%: delta trade base US$ (extra=package)"),
        ("T66-B3", "NAV US$ 90M: amplification A base (extra=pkg)"),
        ("T66-B4", "NAV US$ 900M: amplification A base (extra=pkg)"),
        ("T66-C3", "NAV 900M eta=0.20: A base (extra=g)"),
        ("T66-D2", "NAV cap for A<=1.01 base US$ (extra=package)"),
        ("T66-E2", "NAV US$ 900M: exogenous kill rally (extra=pkg)"),
        ("T66-F2", "NAV US$ 900M: drag multiplier A^2 (extra=A)"),
        ("T66-H1", "stress book NAV US$ 90M: A base (extra=g)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t66_realimentacao_fluxo.csv: {', '.join(missing)} — re-run sim_t66_realimentacao_fluxo.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: declare the mint cap also as an amplification")
    print("budget in the stress book; delta-only execution.")
    print("Decide with section-10 package, T31, T35, T43.")


def print_t67_comparison():
    """Scenario 80 — T67 governance on an elastic supply.

    Numbers come from ``sim_t67_governanca_supply_elastico.py``
    (if DOWN itself votes, voting power is rented, not bought:
    minting a majority needs a deposit equal to the whole NAV but
    costs only the round-trip fees -- US$ 179.91 at 10 bps/side on
    NAV US$ 90,000, US$ 260.91 via flash loan at a 9 bps grade;
    buying a majority at NAV costs US$ 45,000 and halves to
    US$ 22,500 after a +50% BTC day; timelock alone does not
    defend if redeem is free during the wait; lock through
    execution exposes the attacker to -1x on the deposit;
    time-weighted power caps a day-1 mint-majority at 3.23%) and
    are read back from
    ``results_t67_governanca_supply_elastico.csv``. Full analysis
    in ``teses-radicais/T67_governanca-supply-elastico.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 67).
    """
    print("\n== Scenario 80 — T67: governance on an elastic supply ==")
    print("If DOWN votes, power is rented: mint a majority with a")
    print("deposit = NAV, vote, redeem -- cost US$ 179.91 at")
    print("10 bps/side (flash loan US$ 260.91); buying the majority")
    print("costs US$ 45,000 and halves after a +50% BTC day.")
    print("Timelock alone does not defend; lock/time-weighting do.")
    print("Source: sim_t67_governanca_supply_elastico.py /")
    print("results_t67_governanca_supply_elastico.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T67_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t67_governanca_supply_elastico.csv not found — run sim_t67_governanca_supply_elastico.py to generate it.")
        return
    wanted = [
        ("T67-A2", "buy majority base US$ (extra=NAV)"),
        ("T67-A3", "buy majority after BTC +50% US$ (extra=NAV)"),
        ("T67-B3", "mint 50% post-mint: deposit US$ (extra=fees)"),
        ("T67-C2", "majority via flash loan: cost US$ (extra=deposit)"),
        ("T67-D1", "lock majority, BTC +10%: loss US$ (extra=frac)"),
        ("T67-D4", "lock 30d sideways +-2%: loss US$ (extra=factor)"),
        ("T67-F1", "time-weighted day 1 share (extra=DOWN to beat)"),
        ("T67-G1", "no quorum, 10% turnout: deposit US$ (extra=fees)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t67_governanca_supply_elastico.csv: {', '.join(missing)} — re-run sim_t67_governanca_supply_elastico.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: decide which asset votes -- DOWN rents control")
    print("for ~0.20% of NAV. Decide with T58, section-10 package,")
    print("Phase 3.")

def print_t68_comparison():
    """Scenario 81 — T68 DOWN as collateral (recursive loop).

    Numbers come from ``sim_t68_down_colateral_loop.py`` (mint DOWN,
    deposit it, borrow BTC against it, mint more: exposure becomes
    -1/(1-lambda)x on own capital, and because the debt is in BTC
    while the collateral is inverse to BTC, a rally moves both legs
    against the borrower -- liquidation at +25.93% for LTV 50%,
    +13.33% at 65%, +6.25% at 75%, vs +41.18%/+23.53%/+11.76% with
    USD debt; surviving the +50% reference day caps LTV at 28.33%)
    and are read back from ``results_t68_down_colateral_loop.csv``.
    Full analysis in ``teses-radicais/T68_down-colateral-loop.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 68).
    """
    print("\n== Scenario 81 — T68: DOWN as collateral, the recursive loop ==")
    print("Borrow BTC against DOWN and mint more: -2x to -4x on own")
    print("capital, but debt and collateral both move against the")
    print("borrower in a rally -- liquidation at +6.25% (LTV 75%).")
    print("Source: sim_t68_down_colateral_loop.py /")
    print("results_t68_down_colateral_loop.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T68_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t68_down_colateral_loop.csv not found — run sim_t68_down_colateral_loop.py to generate it.")
        return
    wanted = [
        ("T68-A3", "LTV 75%: gross DOWN US$ (extra=exposure x)"),
        ("T68-B1", "LTV 50%: liquidation rally, BTC debt (extra=USD debt)"),
        ("T68-B2", "LTV 65%: liquidation rally, BTC debt (extra=USD debt)"),
        ("T68-B3", "LTV 75%: liquidation rally, BTC debt (extra=USD debt)"),
        ("T68-C1", "max LTV to survive +50% (extra=exposure x)"),
        ("T68-D1", "LTV 50%: equity after BTC -50% US$ (extra=multiple)"),
        ("T68-D1b", "LTV 50%: equity at liquidation US$ (extra=loss frac)"),
        ("T68-G1", "LTV 65%, two +10% days: equity US$ (extra=LTV)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t68_down_colateral_loop.csv: {', '.join(missing)} — re-run sim_t68_down_colateral_loop.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: publish r*(lambda) and the honest max LTV (28.33%);")
    print("loop exposure is not the -1x promise. Decide with T40,")
    print("T62, T66, section-10 package.")

def print_t69_comparison():
    """Scenario 82 — T69 DOWN as a hedge for future BTC revenue.

    Numbers come from ``sim_t69_hedge_receita.py`` (buying DOWN at
    the revenue notional locks one day exactly -- US$ 90,000 at BTC
    -50% and +50% -- but the static hedge is long gamma: trends pay
    both ways, volatile sideways bleeds US$ 7,889.66 in 10 days,
    capital is 100% of notional vs 20% perp margin in the grade,
    and receiving only 0.5 BTC with a full hedge leaves US$ 22,500
    in a +50% rally) and are read back from
    ``results_t69_hedge_receita.csv``. Full analysis in
    ``teses-radicais/T69_hedge-receita-futura.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 69).
    """
    print("\n== Scenario 82 — T69: DOWN as future-revenue hedge ==")
    print("Locks one day exactly, bleeds in volatile sideways,")
    print("and ties up 100% of the notional in capital.")
    print("Source: sim_t69_hedge_receita.py /")
    print("results_t69_hedge_receita.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T69_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t69_hedge_receita.csv not found — run sim_t69_hedge_receita.py to generate it.")
        return
    wanted = [
        ("T69-A1", "1d BTC -50%: net wealth US$ (extra=unhedged)"),
        ("T69-A2", "1d BTC +50%: net wealth US$ (extra=unhedged)"),
        ("T69-B2", "-10%/d x10: net wealth US$ (extra=unhedged)"),
        ("T69-C1", "volatile sideways 10d US$ (extra=bleed)"),
        ("T69-C2", "volatile sideways 30d US$ (extra=bleed)"),
        ("T69-D3", "extra capital cost/yr US$ (extra=frac)"),
        ("T69-E2", "receive 0.5 BTC, -50% US$ (extra=target)"),
        ("T69-E3", "receive 0.5 BTC, +50% US$ (extra=target)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t69_hedge_receita.csv: {', '.join(missing)} — re-run sim_t69_hedge_receita.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: size by guaranteed minimum revenue, not expected;")
    print("capital cost vs perp margin is the trade. Decide with")
    print("T39, T40, section-10 package.")


def print_t70_comparison():
    """Scenario 83 — T70 BTC+DOWN 50/50 rebalanced (synthetic dollar).

    Numbers come from ``sim_t70_dolar_sintetico.py`` (trading both
    legs back to 50/50 daily is gross-exact -- US$ 90,000 at BTC
    -50%, +50% and even +100% in a day -- with a fee drag of
    0.72%/year at |r|=2%/day, but the net carry is the short's
    funding: +11.57%/year at +3 bps/day, -10.37%/year at -3, and
    both legs are the same wBTC wrapper) and are read back from
    ``results_t70_dolar_sintetico.csv``. Full analysis in
    ``teses-radicais/T70_dolar-sintetico.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 70).
    """
    print("\n== Scenario 83 — T70: BTC+DOWN 50/50 synthetic dollar ==")
    print("Gross-exact daily, but the carry is the funding")
    print("and both legs share the wBTC wrapper.")
    print("Source: sim_t70_dolar_sintetico.py /")
    print("results_t70_dolar_sintetico.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T70_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t70_dolar_sintetico.csv not found — run sim_t70_dolar_sintetico.py to generate it.")
        return
    wanted = [
        ("T70-A1", "1d BTC -50%: portfolio US$ (extra=BTC leg)"),
        ("T70-A4", "1d BTC +100%: portfolio US$ (extra=BTC leg)"),
        ("T70-A5", "1d BTC +150%: portfolio US$ (extra=DOWN leg)"),
        ("T70-B1", "daily rebal |r|=2% x365 US$ (extra=drag frac)"),
        ("T70-B3", "daily rebal |r|=10% x365 US$ (extra=drag frac)"),
        ("T70-C1", "static sideways 10d US$ (extra=loss frac)"),
        ("T70-D1", "flat 365d funding +3bps/d US$ (extra=carry)"),
        ("T70-D2", "flat 365d funding -3bps/d US$ (extra=carry)"),
        ("T70-E1", "wBTC depeg 13% flat US$ (extra=loss frac)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t70_dolar_sintetico.csv: {', '.join(missing)} — re-run sim_t70_dolar_sintetico.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: document as synthetic cash with the funding")
    print("table, never as a stablecoin. Decide with T39,")
    print("T54/T55, section-10 package.")

def print_t71_comparison():
    """Scenario 84 — T71 cross-hedge: DOWN hedging an altcoin.

    Numbers come from ``sim_t71_hedge_cruzado.py`` (one-factor
    grade r_alt = beta*r_btc + eps, beta=1.2: hedging US$ 90,000
    of altcoin takes US$ 108,000 of DOWN, US$ 198,000 total
    capital; only 59.02% of variance is removable at
    sigma_btc=sigma_eps=2%/day; eps passes through whole; a
    +-10% 10-day sideways bleeds 5.28% of total capital and
    would need +48.36 bps/day funding to break even; beta
    jumping to 1.8 in the crash leaves -13.64%) and are read
    back from ``results_t71_hedge_cruzado.csv``. Full analysis
    in ``teses-radicais/T71_hedge-cruzado-altcoin.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 71).
    """
    print("\n== Scenario 84 — T71: cross-hedge altcoin with DOWN ==")
    print("Factor hedge exact, basis risk whole: capital")
    print("2.2x the position, eps unprotected.")
    print("Source: sim_t71_hedge_cruzado.py /")
    print("results_t71_hedge_cruzado.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T71_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t71_hedge_cruzado.csv not found — run sim_t71_hedge_cruzado.py to generate it.")
        return
    wanted = [
        ("T71-A3", "beta=1.2: DOWN needed US$ (extra=total capital)"),
        ("T71-B2", "variance removed frac (extra=implied corr)"),
        ("T71-C2", "BTC -50% eps -10%: portfolio US$ (extra=ret)"),
        ("T71-C3", "BTC flat eps -30%: portfolio US$ (extra=ret)"),
        ("T71-C5", "BTC +50% eps -30%: portfolio US$ (extra=ret)"),
        ("T71-D1", "sideways +-10% 10d US$ (extra=loss frac)"),
        ("T71-D3", "breakeven funding bps/day (extra=10d loss US$)"),
        ("T71-E3", "beta jumps 1.8 in crash US$ (extra=loss frac)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t71_hedge_cruzado.csv: {', '.join(missing)} — re-run sim_t71_hedge_cruzado.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: document as BTC-factor hedge with the")
    print("basis-risk table, never as altcoin insurance.")
    print("Decide with T39, T41, section-10 package.")

def print_t72_comparison():
    """Scenario 85 — T72 DOWN as a short-variance sale.

    Numbers come from ``sim_t72_variancia.py`` (E[log DOWN
    factor] ~= -mu - sigma^2 per day; at mu=0 the holder pays
    the full realized variance: sigma=2%/day drags -13.58%/yr,
    3% drags -28.00%, 4% drags -44.23%; breakeven funding
    f*=sigma^2/2, so +3 bps/day is premium for 2.45%/day
    implied vol and +1.5 bps/day for 1.73%/day; realized above
    implied is the claim) and are read back from
    ``results_t72_variancia.csv``. Full analysis in
    ``teses-radicais/T72_venda-de-variancia.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 72).
    """
    print("\n== Scenario 85 — T72: DOWN as short variance ==")
    print("Holder sells realized variance; funding is")
    print("the premium, sigma^2/day is the claim.")
    print("Source: sim_t72_variancia.py /")
    print("results_t72_variancia.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T72_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t72_variancia.csv not found — run sim_t72_variancia.py to generate it.")
        return
    wanted = [
        ("T72-A1", "+-2% cycle: DOWN factor 2d (extra=drag bps/day)"),
        ("T72-B2", "sigma=2%/day mu=0: NAV 365d US$ (extra=drag frac)"),
        ("T72-B3", "sigma=3%/day mu=0: NAV 365d US$ (extra=drag frac)"),
        ("T72-C2", "sigma=3%: breakeven funding bps/day (extra=drag bps)"),
        ("T72-C6", "funding +3 bps/day: implied sigma/day (extra=income bps)"),
        ("T72-C5", "funding +1.5 bps/day: implied sigma/day (extra=income bps)"),
        ("T72-C10", "sigma=3% f=+3bps: NAV 365d US$ (extra=ret)"),
        ("T72-C12", "sigma=2% f=+1.5bps: NAV 365d US$ (extra=ret)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t72_variancia.csv: {', '.join(missing)} — re-run sim_t72_variancia.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: publish breakeven sigma sqrt(2f) next to")
    print("NAV; funding alone is not disclosure.")
    print("Decide with T15, T29, section-10 package.")


def print_t73_comparison():
    """Scenario 86 — T73 Kelly position size for DOWN.

    Numbers come from ``sim_t73_kelly.py`` (constant fraction w
    in DOWN, rest cash: g(w) = w*a - w^2*sigma^2/2 with
    a = -mu - sigma^2/2 + 2f, so w* = a/sigma^2 and g(1)
    reproduces T72; at mu=0, sigma=3%/day, f=+3 bps/day the
    growth-maximizing size is w*=0.167 at +0.46%/yr gross
    against -10.37%/yr fully invested, and with no funding
    premium w* is zero at every sigma) and are read back from
    ``results_t73_kelly.csv``. Full analysis in
    ``teses-radicais/T73_tamanho-kelly.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 73).
    """
    print("\n== Scenario 86 — T73: Kelly size for DOWN ==")
    print("Full position is rarely the growth-maximizing")
    print("one; w* = a/sigma^2, half-Kelly keeps 75%.")
    print("Source: sim_t73_kelly.py /")
    print("results_t73_kelly.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T73_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t73_kelly.csv not found — run sim_t73_kelly.py to generate it.")
        return
    wanted = [
        ("T73-A1", "mu=0 sigma=2% f=+3bps: w* (extra=g bps/day)"),
        ("T73-A3", "mu=0 sigma=3% f=+3bps: w* (extra=g bps/day)"),
        ("T73-A2", "mu=0 sigma=2% f=+1.5bps: w* (extra=g bps/day)"),
        ("T73-A4", "mu=0 sigma=3% f=+1.5bps: w* (extra=g bps/day)"),
        ("T73-B2", "sigma=3% f=+3: NAV 365d at w* US$ (extra=ret)"),
        ("T73-B2b", "sigma=3% f=+3: NAV 365d at w=1 US$ (extra=ret)"),
        ("T73-D1", "sigma=2%: 1bp/day mu error moves w* by"),
        ("T73-F3", "w=1 sigma=3% 365d: P(profit) (extra=median)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t73_kelly.csv: {', '.join(missing)} — re-run sim_t73_kelly.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: publish implied w* next to NAV; DOWN is")
    print("a tactical size, not a full allocation.")
    print("Decide with T39, T70, T72, section-10 package.")


def print_t74_comparison():
    """Scenario 87 — T74 DOWN as anti-liquidation reserve.

    Numbers come from ``sim_t74_reserva_antiliquidacao.py``
    (borrower with 1 BTC collateral at US$ 90,000, US$ 45,000
    debt, 75% liquidation threshold; emergency reserve C held
    as cash, extra BTC collateral or DOWN sold in the stress
    to repay: at C = US$ 22,500 = half the debt, the DOWN
    reserve is worth the whole debt if BTC goes to zero in a
    day, so the liquidation price goes to US$ 0, against
    US$ 30,000 for cash and US$ 48,000 for extra BTC; the
    premium is rally drag and sideways decay, and a reserve
    outside the protocol does not enter the LTV) and are read
    back from ``results_t74_reserva_antiliquidacao.csv``. Full
    analysis in ``teses-radicais/T74_reserva-antiliquidacao.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 74).
    """
    print("\n== Scenario 87 — T74: anti-liquidation reserve ==")
    print("Reserve of half the debt in DOWN erases the")
    print("liquidation price; cash only halves the fall.")
    print("Source: sim_t74_reserva_antiliquidacao.py /")
    print("results_t74_reserva_antiliquidacao.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T74_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t74_reserva_antiliquidacao.csv not found — run sim_t74_reserva_antiliquidacao.py to generate it.")
        return
    wanted = [
        ("T74-A3c", "C=22,500 DOWN: liquidation price US$ (extra=fall)"),
        ("T74-A3", "C=22,500 cash: liquidation price US$ (extra=fall)"),
        ("T74-A3b", "C=22,500 +BTC: liquidation price US$ (extra=fall)"),
        ("T74-A2c", "C=18,000 DOWN: liquidation price US$ (extra=fall)"),
        ("T74-B3", "crash -10%/d x10: equity DOWN reserve US$ (extra=factor)"),
        ("T74-B3b", "crash -10%/d x10: equity cash reserve US$ (extra=BTC)"),
        ("T74-C1b", "sideways 30d + -50%: debt after repay US$ (extra=LTV)"),
        ("T74-E3", "BTC -40%: equity liquidated first US$ (extra=race cost)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t74_reserva_antiliquidacao.csv: {', '.join(missing)} — re-run sim_t74_reserva_antiliquidacao.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: size the reserve at L/2 with top-ups;")
    print("escrow/keeper deploy or the race is lost.")
    print("Decide with T15, T39, T68, section-10 package.")



def print_t75_comparison():
    """Scenario 88 — T75 DOWN as CDP collateral.

    Numbers come from ``sim_t75_down_cdp.py`` (US$ 90,000 of DOWN
    collateral, US$ 45,000 dollar debt, 75% liquidation threshold:
    one-day liquidation mirrors a BTC CDP exactly, BTC +33.33%
    vs -33.33%, but the path breaks the mirror -- sideways decay
    liquidates with BTC going nowhere, and liquidations buy BTC,
    a positive feedback in the rally) and are read back from
    ``results_t75_down_cdp.csv``. Full analysis in
    ``teses-radicais/T75_down-cdp.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 75).
    """
    print("\n== Scenario 88 — T75: DOWN as CDP collateral ==")
    print("One-day mirror is exact; sideways decay and")
    print("the flipped cascade break it.")
    print("Source: sim_t75_down_cdp.py /")
    print("results_t75_down_cdp.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T75_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t75_down_cdp.csv not found — run sim_t75_down_cdp.py to generate it.")
        return
    wanted = [
        ("T75-A1", "CDP DOWN: liquidation BTC 1d US$ (extra=rise)"),
        ("T75-A2", "CDP BTC: liquidation BTC 1d US$ (extra=fall)"),
        ("T75-B1", "rally +10%/d: days to liquidate (extra=BTC cum)"),
        ("T75-B3", "crash -10%/d x10: collateral US$ (extra=LTV)"),
        ("T75-C1", "sideways +-10%: days to liquidate (extra=cycle)"),
        ("T75-C2b", "sideways +-5% 30d: collateral US$ (extra=LTV)"),
        ("T75-D2", "interest 8% + sideways +-2%: days (extra=coll)"),
        ("T75-F2", "survive 90d +-10%: max debt US$ (extra=max LTV)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t75_down_cdp.csv: {', '.join(missing)} — re-run sim_t75_down_cdp.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: haircut by horizon/decay budget, not")
    print("by the one-day LT; cascade buys BTC in rally.")
    print("Decide with T40, T62, T66, T68, T70, section-10 package.")


def print_t76_comparison():
    """Scenario 89 — T76 shorting DOWN (synthetic leveraged long).

    Numbers come from ``sim_t76_short_down.py`` (US$ 90,000 capital,
    borrow US$ 45,000 of DOWN, hold US$ 135,000 of BTC: +2x static;
    the short collects the decay the long pays, self-deleverages in
    a rally and has a hard liquidation boundary in a crash) and are
    read back from ``results_t76_short_down.csv``. Full analysis in
    ``teses-radicais/T76_short-down.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 76).
    """
    print("\n== Scenario 89 — T76: short DOWN, leveraged long ==")
    print("Static +2x collects the decay sideways;")
    print("reset +2x bleeds it. Boundary is hard.")
    print("Source: sim_t76_short_down.py /")
    print("results_t76_short_down.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T76_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t76_short_down.csv not found — run sim_t76_short_down.py to generate it.")
        return
    wanted = [
        ("T76-A1", "+2x static: equity BTC +50% 1d US$ (extra=ret)"),
        ("T76-A1b", "+2x static: 1d fall to zero (extra=BTC US$)"),
        ("T76-B1", "rally +10%/d x10: static equity US$ (extra=ret)"),
        ("T76-B2", "rally +10%/d x10: reset +2x US$ (extra=ret)"),
        ("T76-C1", "crash -10%/d: days to LT 75% (extra=BTC cum)"),
        ("T76-D1", "sideways +-10% 30d: static US$ (extra=ret)"),
        ("T76-D1b", "sideways +-10% 30d: reset +2x US$ (extra=ret)"),
        ("T76-E3", "borrow breakeven sig2 f3: /yr (extra=bps/day)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t76_short_down.csv: {', '.join(missing)} — re-run sim_t76_short_down.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: publish borrow breakeven sigma^2-2f;")
    print("static 2x is not reset 2x. Decide with")
    print("T40, T62, T68, T72, T75, section-10 package.")


def print_t77_comparison():
    """Scenario 90 — T77 DCA into DOWN vs lump sum.

    Numbers come from ``sim_t77_dca_down.py`` (US$ 90,000 budget over
    30 days: lump sum day 0, 3 deposits, or 30 daily deposits; DCA is
    half the average exposure, the shock timing decides the hedge,
    and sideways the deposit calendar phase can flip the sign) and
    are read back from ``results_t77_dca_down.csv``. Full analysis in
    ``teses-radicais/T77_dca-down.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 77).
    """
    print("\n== Scenario 90 — T77: DCA into DOWN ==")
    print("DCA is half the clock, not an antidote")
    print("to decay; shock timing and phase decide.")
    print("Source: sim_t77_dca_down.py /")
    print("results_t77_dca_down.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T77_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t77_dca_down.csv not found — run sim_t77_dca_down.py to generate it.")
        return
    wanted = [
        ("T77-A1", "fall -2%/d lump US$ (extra=ret)"),
        ("T77-A3", "fall -2%/d DCA30 US$ (extra=ret)"),
        ("T77-B3", "rise +2%/d DCA30 US$ (extra=ret)"),
        ("T77-C3", "sideways +-10% DCA30 US$ (extra=ret)"),
        ("T77-M1", "sideways +-10% flip DCA US$ (extra=ret)"),
        ("T77-E1", "crash day1 DCA US$ (extra=lump US$)"),
        ("T77-E2", "crash day30 DCA US$ (extra=lump US$)"),
        ("T77-L2", "avg budget exposed (extra=day1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t77_dca_down.csv: {', '.join(missing)} — re-run sim_t77_dca_down.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: publish the honest DCA table; a hedge")
    print("is sized by notional, not deposit calendar.")
    print("Decide with T53, T61, T63, T69, T72, T73,")
    print("section-10 package.")


def print_t78_comparison():
    """Scenario 91 — T78 holder exit rules (stop/TP/trailing).

    Numbers come from ``sim_t78_regras_saida.py`` (US$ 90,000 DOWN
    position over 30 days, rules checked at the daily close: the
    stop exits below its label, a one-day +50% gap crosses every
    stop, sideways the stop is a decay timer, and in a V it locks
    the loss holding would recover) and are read back from
    ``results_t78_regras_saida.csv``. Full analysis in
    ``teses-radicais/T78_regras-de-saida.md``; decision summary in
    ``DECISOES_TESES_1_4_7.md`` (Tese 78).
    """
    print("\n== Scenario 91 — T78: holder exit rules ==")
    print("A stop is a trend bet, not insurance:")
    print("overshoot daily, useless in the gap.")
    print("Source: sim_t78_regras_saida.py /")
    print("results_t78_regras_saida.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T78_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t78_regras_saida.csv not found — run sim_t78_regras_saida.py to generate it.")
        return
    wanted = [
        ("T78-A1", "rise +2%/d hold US$ (extra=exit day)"),
        ("T78-A3", "rise +2%/d stop20 US$ (extra=exit day)"),
        ("T78-E3", "gap +50% stop20 US$ (extra=exit day)"),
        ("T78-C3", "sideways +-10% stop20 US$ (extra=day)"),
        ("T78-F3", "V rise-fall stop20 US$ (extra=exit day)"),
        ("T78-F1", "V rise-fall hold US$ (extra=exit day)"),
        ("T78-H6", "crash-recovery trail20 US$ (extra=day)"),
        ("T78-K1", "hedge stopped, then crash US$ (extra=BTC)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t78_regras_saida.csv: {', '.join(missing)} — re-run sim_t78_regras_saida.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: publish the honest exit-rule table;")
    print("size (T73) caps the loss, not the stop.")
    print("Decide with T15, T61, T69, T72, T73,")
    print("section-10 package.")


def print_t79_comparison():
    """Scenario 92 — T79 LP in an AMM (DOWN/USDC vs DOWN/BTC).

    Numbers come from ``sim_t79_lp_amm.py`` (US$ 90,000 constant-
    product pool, 50/50, vs holding both legs: DOWN/USDC LP is
    half-DOWN plus short volatility and goes to zero on the +100%
    day; DOWN/BTC LP destroys the T70 hedge in both directions)
    and are read back from ``results_t79_lp_amm.csv``. Full
    analysis in ``teses-radicais/T79_lp-amm.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 79).
    """
    print("\n== Scenario 92 — T79: LP in an AMM ==")
    print("Providing DOWN liquidity is selling")
    print("volatility -- and, vs BTC, the hedge.")
    print("Source: sim_t79_lp_amm.py /")
    print("results_t79_lp_amm.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T79_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t79_lp_amm.csv not found — run sim_t79_lp_amm.py to generate it.")
        return
    wanted = [
        ("T79-A1", "LP DOWN/USDC BTC -50% US$ (extra=hold)"),
        ("T79-A4", "LP DOWN/USDC BTC +50% US$ (extra=hold)"),
        ("T79-A6", "LP DOWN/USDC BTC +100% US$ (extra=hold)"),
        ("T79-C1", "LP DOWN/BTC BTC -50% US$ (extra=hold)"),
        ("T79-C4", "LP DOWN/BTC BTC +50% US$ (extra=hold)"),
        ("T79-D3", "sideways +-10% 30d LP US$ (extra=hold)"),
        ("T79-E2", "sigma 5%/d LVR/yr (extra=turnover/day)"),
        ("T79-F3", "volume to pay DOWN/BTC IL US$ (extra=x)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t79_lp_amm.csv: {', '.join(missing)} — re-run sim_t79_lp_amm.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: incentivise DOWN/USDC if anything,")
    print("never DOWN/BTC; show the +100% zero.")
    print("Decide with T40, T62, T70, T72,")
    print("section-10 package.")


def print_t80_comparison():
    """Scenario 93 — T80 staking the mint/redeem fees.

    Numbers come from ``sim_t80_staking_taxas.py`` (fee x
    turnover / staked fraction: paying the T72 variance drag
    from flow fees needs 40%-250% of NAV in daily turnover,
    and a high staking APY is just a small staked denominator)
    and are read back from ``results_t80_staking_taxas.csv``.
    Full analysis in ``teses-radicais/T80_staking-taxas.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 80).
    """
    print("\n== Scenario 93 — T80: staking the fees ==")
    print("Fee staking recycles the flow's fee")
    print("to the staked stock; APY is turnover")
    print("divided by the staked fraction.")
    print("Source: sim_t80_staking_taxas.py /")
    print("results_t80_staking_taxas.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T80_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t80_staking_taxas.csv not found — run sim_t80_staking_taxas.py to generate it.")
        return
    wanted = [
        ("T80-A2", "yield/yr 10bps turnover 5%/d (extra=/day)"),
        ("T80-B1", "breakeven turnover sigma2% 10bps (extra=US$/d)"),
        ("T80-B4", "breakeven turnover sigma5% 10bps (extra=US$/d)"),
        ("T80-C3", "yield/yr 10% staked (extra=yield/day)"),
        ("T80-D1", "days to recover round-trip (extra=cost)"),
        ("T80-D3", "annual volume at breakeven US$ (extra=x NAV)"),
        ("T80-E1", "days yield to pay +50% day locked (extra=loss)"),
        ("T80-F1", "daily fee revenue US$ (extra=% NAV/day)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t80_staking_taxas.csv: {', '.join(missing)} — re-run sim_t80_staking_taxas.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: no staking APY without turnover")
    print("and staked fraction beside it.")
    print("Decide with T22, T30, T53, T65, T72,")
    print("section-10 package.")


def print_t81_comparison():
    """Scenario 94 — T81 DOWN vs a bought put.

    Numbers come from ``sim_t81_down_vs_put.py`` (a 30-day ATM
    put caps the hedge loss at the premium; DOWN pays the full
    intrinsic in a one-day crash and compounds in a downtrend,
    but charges the whole rally and the realised decay) and
    are read back from ``results_t81_down_vs_put.csv``.
    Full analysis in ``teses-radicais/T81_down-vs-put.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 81).
    """
    print("\n== Scenario 94 — T81: DOWN vs bought put ==")
    print("The put is insurance (loss capped at")
    print("the premium); DOWN is symmetric and")
    print("compounds with the path.")
    print("Source: sim_t81_down_vs_put.py /")
    print("results_t81_down_vs_put.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T81_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t81_down_vs_put.csv not found — run sim_t81_down_vs_put.py to generate it.")
        return
    wanted = [
        ("T81-A2", "put premium 30d sigma3% US$ (extra=% notional)"),
        ("T81-B1", "crash -50% put receives US$ (extra=net gain)"),
        ("T81-B2", "crash -50% DOWN US$ (extra=hedge gain)"),
        ("T81-C2", "rally +50% DOWN US$ (extra=loss US$)"),
        ("T81-D1", "fall -2%/d 30d DOWN US$ (extra=BTC end US$)"),
        ("T81-D2", "fall -2%/d 30d put US$ (extra=net gain)"),
        ("T81-E1", "sideways +-10% DOWN US$ (extra=loss US$)"),
        ("T81-F3", "days of decay = 1 premium (extra=premium US$)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t81_down_vs_put.csv: {', '.join(missing)} — re-run sim_t81_down_vs_put.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: show the put beside DOWN in")
    print("hedge material; capped loss is a")
    print("different customer.")
    print("Decide with T15, T39, T69, T72, T73,")
    print("section-10 package.")


def print_t82_comparison():
    """Scenario 95 — T82 DOWN vs a direct perp short.

    Numbers come from ``sim_t82_down_vs_perp.py`` (one-day
    payoffs identical; the reset compounds in trends and
    bleeds decay sideways, the perp is linear with funding,
    taker fees and a margin liquidation frontier) and are
    read back from ``results_t82_down_vs_perp.csv``.
    Full analysis in ``teses-radicais/T82_down-vs-perp.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 82).
    """
    print("\n== Scenario 95 — T82: DOWN vs direct perp short ==")
    print("Same -1x for one day; the reset is")
    print("convexity in trends, decay sideways.")
    print("Source: sim_t82_down_vs_perp.py /")
    print("results_t82_down_vs_perp.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T82_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t82_down_vs_perp.csv not found — run sim_t82_down_vs_perp.py to generate it.")
        return
    wanted = [
        ("T82-B3", "round-trip perp taker US$ (extra=DOWN fee US$)"),
        ("T82-C1", "fall -2%/d 30d DOWN US$ (extra=perp US$)"),
        ("T82-C2", "rise +2%/d 30d DOWN US$ (extra=perp US$)"),
        ("T82-D1", "sideways +-10% DOWN US$ (extra=perp US$)"),
        ("T82-E1", "flat 30d funding +3bps perp US$ (extra=funding)"),
        ("T82-E4", "breakeven funding sigma3% bps/d (extra=drag/yr)"),
        ("T82-F1", "margin 20% freed capital US$ (extra=% capital)"),
        ("T82-F3", "rise +10%/d 10d DOWN US$ (extra=BTC end US$)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t82_down_vs_perp.csv: {', '.join(missing)} — re-run sim_t82_down_vs_perp.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: show the direct perp beside DOWN;")
    print("sell convexity and no margin, not -1x.")
    print("Decide with T39, T69, T72, T73, T81,")
    print("section-10 package.")


def print_t83_comparison():
    """Scenario 96 — T83 DOWN + bought call (synthetic put).

    Numbers come from ``sim_t83_down_call.py`` (one-day payoff
    identical to the bought put by parity; over 30 days the
    reset makes the combo long trend both ways and charges
    premium plus decay sideways, at 106.55% of notional in
    committed capital) and are read back from
    ``results_t83_down_call.csv``. Full analysis in
    ``teses-radicais/T83_down-mais-call.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 83).
    """
    print("\n== Scenario 96 — T83: DOWN + bought call ==")
    print("Synthetic put for one day; the reset")
    print("makes it long trend, short sideways.")
    print("Source: sim_t83_down_call.py /")
    print("results_t83_down_call.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T83_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t83_down_call.csv not found — run sim_t83_down_call.py to generate it.")
        return
    wanted = [
        ("T83-A2", "committed capital combo US$ (extra=% notional)"),
        ("T83-B1", "1d crash -50% combo P&L US$ (extra=put P&L)"),
        ("T83-B2", "1d rally +50% combo P&L US$ (extra=put P&L)"),
        ("T83-B4", "1d rally +200% combo P&L US$ (extra=put P&L)"),
        ("T83-C1", "fall -2%/d 30d combo P&L US$ (extra=put P&L)"),
        ("T83-C2", "rise +2%/d 30d combo P&L US$ (extra=put P&L)"),
        ("T83-D1", "sideways +-10% combo P&L US$ (extra=put P&L)"),
        ("T83-E2", "roll call 12x/yr US$ (extra=% notional)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t83_down_call.csv: {', '.join(missing)} — re-run sim_t83_down_call.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: long realized trend both ways,")
    print("not cheap insurance; show the capital.")
    print("Decide with T15, T39, T69, T72, T73,")
    print("T81, T82, section-10 package.")


def print_t84_comparison():
    """Scenario 97 — T84 collar on DOWN (sell a put to fund
    the T83 call).

    Numbers come from ``sim_t84_collar.py`` (the -10% put
    funds only 37.46% of the call premium on the grade;
    zero cost requires selling the ATM put, which makes the
    one-day payoff identically zero and leaves only reset
    convexity over 30 days; cash-secured margin takes capital
    to 194.09% of notional) and are read back from
    ``results_t84_collar.csv``. Full analysis in
    ``teses-radicais/T84_collar-down.md``; decision summary
    in ``DECISOES_TESES_1_4_7.md`` (Tese 84).
    """
    print("\n== Scenario 97 — T84: collar on DOWN ==")
    print("The free cap sells the crash:")
    print("zero cost means zero one-day payoff.")
    print("Source: sim_t84_collar.py /")
    print("results_t84_collar.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T84_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t84_collar.csv not found — run sim_t84_collar.py to generate it.")
        return
    wanted = [
        ("T84-A2", "put sold strike 81k premium US$ (extra=fraction funded)"),
        ("T84-A3", "put sold strike 72k premium US$ (extra=fraction funded)"),
        ("T84-B2", "collar 81k 1d crash -50% P&L US$ (extra=T83 combo P&L)"),
        ("T84-B3", "collar 81k 1d rally +50% P&L US$ (extra=T83 combo P&L)"),
        ("T84-C1", "zero-cost 1d crash -50% P&L US$ (extra=1d rally P&L)"),
        ("T84-C2", "zero-cost fall -2%/d 30d P&L US$ (extra=rise P&L)"),
        ("T84-C3", "zero-cost sideways +-10% P&L US$ (extra=pure decay)"),
        ("T84-E1", "cash-secured capital 81k US$ (extra=% notional)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t84_collar.csv: {', '.join(missing)} — re-run sim_t84_collar.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: the cap does not self-fund;")
    print("selling the put sells the crash.")
    print("Decide with T15, T39, T69, T72, T73,")
    print("T81, T82, T83, section-10 package.")


def print_t85_comparison():
    """Scenario 98 — T85 DOWN + bought straddle (long
    volatility that turns out one-sided).

    Numbers come from ``sim_t85_down_straddle.py`` (one day,
    DOWN + ATM straddle is exactly two puts by parity --
    crash -50% P&L US$ 78,213.74 both, rally +50%
    -US$ 11,786.26 both -- the DOWN kills the straddle's
    upside and doubles the downside; over 30 days the reset
    adds the same US$ 32,116.13 convexity as T84 in trend
    and subtracts the US$ 21,654.71 decay sideways; capital
    113.10% of notional) and are read back from
    ``results_t85_down_straddle.csv``. Full analysis in
    ``teses-radicais/T85_down-mais-straddle.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 85).
    """
    print("\n== Scenario 98 — T85: DOWN + bought straddle ==")
    print("One day it is exactly two puts:")
    print("the DOWN kills the straddle's upside.")
    print("Source: sim_t85_down_straddle.py /")
    print("results_t85_down_straddle.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T85_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t85_down_straddle.csv not found — run sim_t85_down_straddle.py to generate it.")
        return
    wanted = [
        ("T85-A1", "straddle premium US$ (extra=% notional)"),
        ("T85-A2", "committed capital combo US$ (extra=% notional)"),
        ("T85-B1", "combo 1d crash -50% P&L US$ (extra=2 puts P&L)"),
        ("T85-B2", "combo 1d rally +50% P&L US$ (extra=2 puts P&L)"),
        ("T85-B3", "combo 1d rally +200% P&L US$ (extra=2 puts P&L)"),
        ("T85-D1", "combo fall -2%/d 30d P&L US$ (extra=2 puts P&L)"),
        ("T85-D2", "combo rise +2%/d 30d P&L US$ (extra=2 puts P&L)"),
        ("T85-D3", "combo sideways +-10% P&L US$ (extra=2 puts P&L)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t85_down_straddle.csv: {', '.join(missing)} — re-run sim_t85_down_straddle.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: no symmetric volatility with")
    print("DOWN inside; it is two puts plus reset.")
    print("Decide with T15, T39, T69, T72, T73,")
    print("T81, T82, T83, T84, section-10 package.")


def print_t86_comparison():
    """Scenario 99 — T86 DOWN + bought strangle (the discount
    becomes a dead zone).

    Numbers come from ``sim_t86_down_strangle.py`` (strangle
    strikes +-10%, premium US$ 4,904.97, 58.38% cheaper than
    T85's straddle -- but between +10% and +100% in a day the
    combo loses a constant US$ 13,904.97, more than T85's
    US$ 11,786.26, breakevens -7.72% / +115.45%; sideways the
    US$ 6,881.30 premium saving shows up whole, in trend the
    combo trails T85 by US$ 2,118.70 both ways; capital
    105.45% of notional) and are read back from
    ``results_t86_down_strangle.csv``. Full analysis in
    ``teses-radicais/T86_down-mais-strangle.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 86).
    """
    print("\n== Scenario 99 — T86: DOWN + bought strangle ==")
    print("Cheaper premium, dead zone:")
    print("+10% to +100% loses more than T85.")
    print("Source: sim_t86_down_strangle.py /")
    print("results_t86_down_strangle.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T86_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t86_down_strangle.csv not found — run sim_t86_down_strangle.py to generate it.")
        return
    wanted = [
        ("T86-A1", "strangle premium US$ (extra=% notional)"),
        ("T86-A2", "committed capital combo US$ (extra=% notional)"),
        ("T86-B1", "combo 1d crash -50% P&L US$ (extra=T85 combo P&L)"),
        ("T86-B2", "combo 1d rally +50% P&L US$ (extra=T85 combo P&L)"),
        ("T86-B3", "combo 1d flat P&L US$ (extra=T85 combo P&L)"),
        ("T86-D1", "combo fall -2%/d 30d P&L US$ (extra=T85 combo P&L)"),
        ("T86-D2", "combo rise +2%/d 30d P&L US$ (extra=T85 combo P&L)"),
        ("T86-D3", "combo sideways +-10% P&L US$ (extra=T85 combo P&L)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t86_down_strangle.csv: {', '.join(missing)} — re-run sim_t86_down_strangle.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: the discount is a sideways bet,")
    print("not cheaper volatility.")
    print("Decide with T15, T39, T69, T72, T73,")
    print("T81, T82, T83, T84, T85, section-10 package.")

def print_t87_comparison():
    """Scenario 100 — T87 DOWN + sold strangle (financing the
    decay sells the crash).

    Numbers come from ``sim_t87_down_strangle_vendido.py``
    (selling T86's strangle, premium received US$ 4,904.97:
    any one-day fall beyond -10% pays the same capped
    US$ 13,904.97 vs +US$ 45,000 for DOWN alone in the -50%
    crash, while the upside loses its floor -- +50% in a
    day is -US$ 76,095.03, equity zero at +55%, +100% is
    -US$ 166,095.03; the premium covers 4.66x the +-2%/day
    sideways decay but only 22.65% of the +-10%/day decay;
    net capital 94.55% of notional) and are read back from
    ``results_t87_down_strangle_vendido.csv``. Full analysis
    in ``teses-radicais/T87_down-mais-strangle-vendido.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 87).
    """
    print("\n== Scenario 100 — T87: DOWN + sold strangle ==")
    print("Premium finances calm decay,")
    print("caps the crash, uncaps the rally.")
    print("Source: sim_t87_down_strangle_vendido.py /")
    print("results_t87_down_strangle_vendido.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T87_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t87_down_strangle_vendido.csv not found — run sim_t87_down_strangle_vendido.py to generate it.")
        return
    wanted = [
        ("T87-A1", "premium received US$ (extra=% notional)"),
        ("T87-A2", "net capital combo US$ (extra=% notional)"),
        ("T87-B1", "combo 1d crash -50% P&L US$ (extra=DOWN alone)"),
        ("T87-B2", "combo 1d rally +50% P&L US$ (extra=DOWN alone)"),
        ("T87-B4", "combo 1d rally +100% P&L US$ (extra=DOWN alone)"),
        ("T87-D1", "combo fall -2%/d 30d P&L US$ (extra=DOWN alone)"),
        ("T87-D2", "combo rise +2%/d 30d P&L US$ (extra=DOWN alone)"),
        ("T87-D3", "combo sideways +-10% P&L US$ (extra=DOWN alone)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t87_down_strangle_vendido.csv: {', '.join(missing)} — re-run sim_t87_down_strangle_vendido.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: selling volatility on DOWN")
    print("sells the crash itself.")
    print("Decide with T15, T39, T69, T72, T73,")
    print("T81, T82, T83, T84, T85, T86, section-10 package.")


def print_t88_comparison():
    """Scenario 101 — T88 DOWN + iron condor (defined risk
    returns the crash, not the floor).

    Numbers come from ``sim_t88_iron_condor.py`` (T87's sold
    +-10% strangle plus bought +-20% wings: wings cost
    US$ 1,618.74, 33.00% of the premium sold, net premium
    US$ 3,286.23; beyond the wings the combo is DOWN alone
    minus US$ 5,713.77 -- crash -50% pays US$ 39,286.23 vs
    +US$ 45,000 alone and US$ 13,904.97 for T87 -- while a
    +100% day loses a capped US$ 95,713.77, more than the
    US$ 86,713.77 net capital, leaving equity of
    -US$ 9,000; sideways cover falls to 15.18% of the
    +-10%/day decay) and are read back from
    ``results_t88_iron_condor.csv``. Full analysis in
    ``teses-radicais/T88_iron-condor-down.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 88).
    """
    print("\n== Scenario 101 — T88: DOWN + iron condor ==")
    print("Defined risk returns the crash,")
    print("not the zero floor.")
    print("Source: sim_t88_iron_condor.py /")
    print("results_t88_iron_condor.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T88_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t88_iron_condor.csv not found — run sim_t88_iron_condor.py to generate it.")
        return
    wanted = [
        ("T88-A1", "net premium US$ (extra=% notional)"),
        ("T88-A2", "net capital combo US$ (extra=% notional)"),
        ("T88-B1", "combo 1d crash -50% P&L US$ (extra=DOWN alone)"),
        ("T88-B2", "combo 1d rally +50% P&L US$ (extra=DOWN alone)"),
        ("T88-B4", "combo 1d rally +100% P&L US$ (extra=DOWN alone)"),
        ("T88-D1", "combo fall -2%/d 30d P&L US$ (extra=DOWN alone)"),
        ("T88-D2", "combo rise +2%/d 30d P&L US$ (extra=DOWN alone)"),
        ("T88-D3", "combo sideways +-10% P&L US$ (extra=DOWN alone)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t88_iron_condor.csv: {', '.join(missing)} — re-run sim_t88_iron_condor.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: wings restore the crash")
    print("at a fixed US$ 5,713.77 discount.")
    print("Decide with T15, T39, T69, T72, T73,")
    print("T81, T82, T83, T84, T85, T86, T87, section-10 package.")

def print_t89_comparison():
    """Scenario 102 — T89 DOWN + asymmetric wings (the cheap
    put wing returns the crash; the dear call wing does not
    return the floor).

    Numbers come from ``sim_t89_asas_assimetricas.py`` (only
    the put wing over T87's sold strangle: net premium
    US$ 4,374.57, crash -50% pays US$ 40,374.57, better than
    T88's US$ 39,286.23, sideways cover back to 20.20% of
    the +-10%/day decay -- at the price of a naked sold
    call, equity zero at +55% in a day; only the call wing
    keeps the crash capped at US$ 12,816.62 and still
    leaves equity of -US$ 9,000) and are read back from
    ``results_t89_asas_assimetricas.csv``. Full analysis in
    ``teses-radicais/T89_asas-assimetricas.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 89).
    """
    print("\n== Scenario 102 — T89: DOWN + asymmetric wings ==")
    print("Cheap put wing returns the crash;")
    print("dear call wing does not return the floor.")
    print("Source: sim_t89_asas_assimetricas.py /")
    print("results_t89_asas_assimetricas.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T89_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t89_asas_assimetricas.csv not found — run sim_t89_asas_assimetricas.py to generate it.")
        return
    wanted = [
        ("T89-A1", "net premium put wing only US$ (extra=% notional)"),
        ("T89-A2", "net premium call wing only US$ (extra=% notional)"),
        ("T89-B1", "put wing 1d crash -50% P&L US$ (extra=T88)"),
        ("T89-B2", "put wing 1d rally +50% P&L US$ (extra=T88)"),
        ("T89-B4", "call wing 1d crash -50% P&L US$ (extra=T88)"),
        ("T89-C1", "put wing fall -2%/d 30d P&L US$ (extra=DOWN alone)"),
        ("T89-C3", "put wing sideways +-10% P&L US$ (extra=T88)"),
        ("T89-E2", "put wing 75k crash -50% P&L US$ (extra=72k wing)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t89_asas_assimetricas.csv: {', '.join(missing)} — re-run sim_t89_asas_assimetricas.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: insure the crash cheap,")
    print("or pay double for a cap, not a floor.")
    print("Decide with T15, T39, T69, T72, T73,")
    print("T81, T82, T83, T84, T85, T86, T87, T88, section-10 package.")


def print_t90_comparison():
    """Scenario 103 — T90 reset frequency (hourly vs daily vs
    weekly on the same price path).

    Numbers come from ``sim_t90_frequencia_reset.py`` (intraday
    +10% round trip daily for 30 days: daily reset sees nothing,
    NAV 90,000, 12h reset ends at 51,900.87; smooth trend
    -2%/day: 12h 163,994.00 vs daily 163,022.54 vs weekly
    153,568.39, and +2%/day: 49,392.07 vs 49,093.59 vs
    45,362.04 -- weekly worst both ways, continuous limit is
    the pure price inverse; smooth +60% day: hourly 55,724.37
    where daily liquidates at the +50% C1 boundary, smooth
    +100% day: hourly 44,081.79 vs daily zero -- but a single
    +50% gap liquidates every frequency; execution cost grows
    with sqrt(frequency), hourly 4.90x daily) and are read back
    from ``results_t90_frequencia_reset.csv``. Full analysis in
    ``teses-radicais/T90_frequencia-reset.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 90).
    """
    print("\n== Scenario 103 — T90: reset frequency ==")
    print("The clock decides the product: frequent reset")
    print("charges intraday variance, compounds trend,")
    print("crosses smooth rallies -- never gaps.")
    print("Source: sim_t90_frequencia_reset.py /")
    print("results_t90_frequencia_reset.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T90_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t90_frequencia_reset.csv not found — run sim_t90_frequencia_reset.py to generate it.")
        return
    wanted = [
        ("T90-A1", "round trip +10% 30d NAV 12h US$ (extra=daily)"),
        ("T90-A2", "round trip +2% 30d NAV 12h US$ (extra=daily)"),
        ("T90-B1", "trend -2%/d NAV 12h US$ (extra=daily)"),
        ("T90-B1W", "trend -2%/d NAV weekly US$ (extra=ratio)"),
        ("T90-B2", "trend +2%/d NAV 12h US$ (extra=daily)"),
        ("T90-C1", "smooth +60% 1d NAV hourly US$ (extra=daily gross)"),
        ("T90-C2", "smooth +100% 1d NAV hourly US$ (extra=daily gross)"),
        ("T90-E1", "exec cost hourly maker %NAV/d (extra=%/yr)"),
        ("T90-E4", "cost ratio hourly/daily (extra=taker %NAV/d)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t90_frequencia_reset.csv: {', '.join(missing)} — re-run sim_t90_frequencia_reset.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: no dominant frequency; declare intraday")
    print("variance, compounding and per-interval frontier.")
    print("Decide with T17, T26, T35, T61, section-10 package.")

def print_t91_comparison():
    """Scenario 104 — T91 partial reset (lambda fraction of the
    delta gap per reset).

    Numbers come from ``sim_t91_reset_parcial.py`` (sideways
    round trip 30 days: lambda=1 NAV 68,345.29, lambda=0.5
    81,807.09, lambda=0 flat 90,000 -- the decay is the reset;
    trend -2%/day lambda=0.5 159,722.92 vs lambda=1
    163,022.54 and +2%/day 47,891.89 vs 49,093.59, with beta
    1.1111 after a +10% day at lambda=0.5 -- a mean-reversion
    bet, not -1x; crash -50% + recovery +100% zeroes lambda=1
    but leaves lambda=0.5 at 45,000, while smooth +10%/day
    kills lambda=0.25 on day 12; turnover at lambda=0.5 is
    91.43%/100.39% of lambda=1 in trend vs 36.79% sideways)
    and are read back from ``results_t91_reset_parcial.csv``.
    Full analysis in ``teses-radicais/T91_reset-parcial.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md`` (Tese 91).
    """
    print("\n== Scenario 104 — T91: partial reset (lambda) ==")
    print("Smoothing the reset cuts sideways decay but")
    print("trades the -1x for a lagged, mean-reverting beta.")
    print("Source: sim_t91_reset_parcial.py /")
    print("results_t91_reset_parcial.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T91_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t91_reset_parcial.csv not found — run sim_t91_reset_parcial.py to generate it.")
        return
    wanted = [
        ("T91-A2", "sideways 30d NAV lambda=0.5 US$ (extra=return)"),
        ("T91-A3", "sideways 30d NAV lambda=1 US$ (extra=return)"),
        ("T91-B1", "trend -2%/d NAV lambda=0.5 US$ (extra=lambda=1)"),
        ("T91-B2", "trend +2%/d NAV lambda=0.5 US$ (extra=lambda=1)"),
        ("T91-C1", "beta after +10% day lambda=0.5 (extra=return)"),
        ("T91-C2", "beta after -10% day lambda=0.5 (extra=return)"),
        ("T91-D1", "crash+recovery NAV lambda=0.5 US$ (extra=lambda)"),
        ("T91-D2", "crash+recovery NAV lambda=1 US$ (extra=lambda)"),
        ("T91-D4", "smooth +10%/d death day lambda=0.25 (extra=lambda)"),
        ("T91-E2", "turnover ratio lambda=0.5/1 down-trend (extra=cost US$)"),
        ("T91-E3", "turnover ratio lambda=0.5/1 up-trend (extra=cost US$)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t91_reset_parcial.csv: {', '.join(missing)} — re-run sim_t91_reset_parcial.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: lambda is a product parameter, not an")
    print("execution discount; declare the lagged beta.")
    print("Decide with T26, T36, T90, section-10 package.")

def print_t92_comparison():
    """Scenario 105 — T92 asymmetric / state-dependent lambda.

    Numbers come from ``sim_t92_lambda_assimetrico.py`` (the
    safety ratchet lambda=1 after up days, 0.5 after down
    days keeps both good frontiers: smooth +10%/day ends at
    3,815.20 exactly like lambda=1, crash+recovery at
    45,000 like lambda=0.5, sideways 77,758.34 in between;
    the price is crash compounding, -10%/day 1,074,988.28
    vs 1,570,446.20; the inverse ratchet zeroes on
    crash+recovery; a beta>=1.25 trigger never fires
    sideways, 81,807.09, and nearly matches lambda=1 in
    the smooth rally, 3,166.59) and are read back from
    ``results_t92_lambda_assimetrico.csv``. Full analysis in
    ``teses-radicais/T92_lambda-assimetrico.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 92).
    """
    print("\n== Scenario 105 — T92: asymmetric lambda ==")
    print("The safety ratchet keeps both good frontiers")
    print("and sells sustained-crash compounding.")
    print("Source: sim_t92_lambda_assimetrico.py /")
    print("results_t92_lambda_assimetrico.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T92_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t92_lambda_assimetrico.csv not found — run sim_t92_lambda_assimetrico.py to generate it.")
        return
    wanted = [
        ("T92-A1", "sideways 30d NAV ratchet US$ (extra=return)"),
        ("T92-A2", "sideways 30d NAV beta-trigger US$ (extra=return)"),
        ("T92-B1", "smooth +10%/d NAV ratchet US$ (extra=lambda=1)"),
        ("T92-B3", "crash+recovery NAV ratchet US$ (extra=lambda=1)"),
        ("T92-B4", "crash+recovery NAV inverse US$ (extra=ratchet)"),
        ("T92-B5", "smooth +10%/d NAV beta-trigger US$ (extra=lambda=1)"),
        ("T92-C2", "-10%/d 30d NAV ratchet US$ (extra=lambda=1)"),
        ("T92-D1", "beta after +10% day ratchet (extra=return)"),
        ("T92-D2", "beta after -10% day ratchet (extra=return)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t92_lambda_assimetrico.csv: {', '.join(missing)} — re-run sim_t92_lambda_assimetrico.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: state-dependent lambda chooses which")
    print("payoff to sell; the inverse ratchet is dominated.")
    print("Decide with T26, T36, T90, T91, section-10 package.")

def print_t93_comparison():
    """Scenario 106 — T93 asymmetric lambda, mixed returns.

    Numbers come from ``sim_t93_lambda_misto.py`` (2,000
    seeded synthetic 90-day paths per regime: under mixed
    returns the hand-path drama mostly evaporates — median
    NAVs differ by under ~1.3% across rules; the ratchet
    beats lambda=1 in 63.40% of neutral paths and 79.10%
    in the up regime but only 41.85% in the down regime;
    a beta>=1.25 trigger fires on 0.42% of neutral days
    and sits on top of lambda=0.5, while 1.10 fires on
    8.45%; what remains is turnover, 57.16% of full at
    lambda=0.5 and 74.63% for the ratchet, worth US$ 28.24
    and US$ 16.73 per 90 days at maker grade) and are read
    back from ``results_t93_lambda_misto.csv``. Full
    analysis in ``teses-radicais/T93_lambda-misto.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 93).
    """
    print("\n== Scenario 106 — T93: lambda, mixed returns ==")
    print("Under mixed returns the NAV effect nearly")
    print("vanishes; turnover is what remains.")
    print("Source: sim_t93_lambda_misto.py /")
    print("results_t93_lambda_misto.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T93_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t93_lambda_misto.csv not found — run sim_t93_lambda_misto.py to generate it.")
        return
    wanted = [
        ("T93-NEUTRO-FULL", "neutral median NAV lambda=1 US$ (extra=beat rate)"),
        ("T93-NEUTRO-HALF", "neutral median NAV lambda=0.5 US$ (extra=beat rate)"),
        ("T93-NEUTRO-CATRACA", "neutral median NAV ratchet US$ (extra=beat rate)"),
        ("T93-ALTA-CATRACA", "up median NAV ratchet US$ (extra=beat rate)"),
        ("T93-QUEDA-CATRACA", "down median NAV ratchet US$ (extra=beat rate)"),
        ("T93-VOLALTA-CATRACA", "high-vol median NAV ratchet US$ (extra=beat rate)"),
        ("T93-NEUTRO-BETA125F", "neutral beta>=1.25 fires (extra=share of days)"),
        ("T93-NEUTRO-BETA110F", "neutral beta>=1.10 fires (extra=share of days)"),
        ("T93-NEUTRO-HALFT", "neutral median turnover lambda=0.5 US$ (extra=share)"),
        ("T93-NEUTRO-CATRACAC", "neutral maker saving ratchet US$ (extra=share NAV)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t93_lambda_misto.csv: {', '.join(missing)} — re-run sim_t93_lambda_misto.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: partial lambda is a regime bet plus a")
    print("modest turnover discount, not a NAV gain.")
    print("Decide with T26, T36, T90, T91, T92, section-10.")


def print_t94_comparison():
    """Scenario 107 — T94 lambda under autocorrelation.

    Numbers come from ``sim_t94_lambda_autocorrelacao.py``
    (2,000 seeded synthetic 90-day AR(1) paths per regime:
    at phi=0 the medians nearly coincide, replicating T93;
    at phi=-0.4 the median falls monotonically with lambda
    and the ratchet beats lambda=1 in 99.85% of paths; at
    phi=+0.4 the sign flips, lambda=1 is best and the
    ratchet beats it in only 2.95% — no interior optimum,
    the corner swaps with the sign of phi) and are read
    back from ``results_t94_lambda_autocorrelacao.csv``.
    Full analysis in ``teses-radicais/T94_lambda-autocorrelacao.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 94).
    """
    print("\n== Scenario 107 — T94: lambda, autocorrelation ==")
    print("Lambda is an autocorrelation bet: the")
    print("optimal corner swaps with the sign of phi.")
    print("Source: sim_t94_lambda_autocorrelacao.py /")
    print("results_t94_lambda_autocorrelacao.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T94_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t94_lambda_autocorrelacao.csv not found — run sim_t94_lambda_autocorrelacao.py to generate it.")
        return
    wanted = [
        ("T94-PHI0-L1", "phi=0 median NAV lambda=1 US$ (extra=beat rate)"),
        ("T94-PHI0-CATRACA", "phi=0 median NAV ratchet US$ (extra=beat rate)"),
        ("T94-PHIm04-L025", "phi=-0.4 median NAV lambda=0.25 US$ (extra=beat)"),
        ("T94-PHIm04-L1", "phi=-0.4 median NAV lambda=1 US$ (extra=beat)"),
        ("T94-PHIm04-CATRACA", "phi=-0.4 median NAV ratchet US$ (extra=beat)"),
        ("T94-PHIp04-L05", "phi=+0.4 median NAV lambda=0.5 US$ (extra=beat)"),
        ("T94-PHIp04-L1", "phi=+0.4 median NAV lambda=1 US$ (extra=beat)"),
        ("T94-PHIp04-CATRACA", "phi=+0.4 median NAV ratchet US$ (extra=beat)"),
        ("T94-PHIm04V-L025", "phi=-0.4 vol7 median lambda=0.25 US$ (extra=beat)"),
        ("T94-PHIp04V-L05", "phi=+0.4 vol7 median lambda=0.5 US$ (extra=beat)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t94_lambda_autocorrelacao.csv: {', '.join(missing)} — re-run sim_t94_lambda_autocorrelacao.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: partial lambda only pays with measured")
    print("negative phi (M9); otherwise full reset stands.")
    print("Decide with T26, T36, T90-T93, section-10.")


def print_t95_comparison():
    """Scenario 108 — T95 adaptive lambda (estimating phi).

    Numbers come from ``sim_t95_lambda_adaptativo.py``
    (2,000 seeded synthetic 90-day AR(1) paths per regime,
    sigma 3.5%/day, 90-day warm-up history: with phi fixed
    at -0.4/+0.4 a 60-day trailing autocorrelation sign
    rule matches the oracle median; at phi=0 the sign
    rule sits at lambda=0.25 on 58.89% of days from
    estimator bias; on a day-45 sign flip the 30-day
    window captures 65.4%/70.6% of the oracle gain while
    60/90-day windows give it back on the flip to
    momentum) and are read back from
    ``results_t95_lambda_adaptativo.csv``.
    Full analysis in ``teses-radicais/T95_lambda-adaptativo.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 95).
    """
    print("\n== Scenario 108 — T95: adaptive lambda ==")
    print("Estimating phi works; the regime flip")
    print("charges for the window lag.")
    print("Source: sim_t95_lambda_adaptativo.py /")
    print("results_t95_lambda_adaptativo.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T95_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t95_lambda_adaptativo.csv not found — run sim_t95_lambda_adaptativo.py to generate it.")
        return
    wanted = [
        ("T95-PHIm04-L1", "phi=-0.4 median NAV lambda=1 US$ (extra=beat)"),
        ("T95-PHIm04-ADAPT60", "phi=-0.4 median NAV adapt60 US$ (extra=beat)"),
        ("T95-PHIp04-ADAPT60", "phi=+0.4 median NAV adapt60 US$ (extra=beat)"),
        ("T95-PHI0-ADAPT60ON", "phi=0 share days lambda=0.25 adapt60 (extra=hit)"),
        ("T95-PHI0-ADAPT60TON", "phi=0 share days lambda=0.25 thr-0.15 (extra=hit)"),
        ("T95-TROCAmp-ORACULO", "flip - to + median NAV oracle US$ (extra=beat)"),
        ("T95-TROCAmp-ADAPT30", "flip - to + median NAV adapt30 US$ (extra=beat)"),
        ("T95-TROCAmp-ADAPT60", "flip - to + median NAV adapt60 US$ (extra=beat)"),
        ("T95-TROCApm-ORACULO", "flip + to - median NAV oracle US$ (extra=beat)"),
        ("T95-TROCApm-ADAPT30", "flip + to - median NAV adapt30 US$ (extra=beat)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t95_lambda_adaptativo.csv: {', '.join(missing)} — re-run sim_t95_lambda_adaptativo.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: adaptive lambda needs a short window,")
    print("a negative threshold, and M9 flip-rate data.")
    print("Decide with T26, T36, T90-T94, section-10.")


def print_t96_comparison():
    """Scenario 109 — T96 continuous lambda.

    Numbers come from ``sim_t96_lambda_continuo.py``
    (2,000 seeded synthetic 90-day AR(1) paths per regime,
    sigma 3.5%/day, 90-day warm-up history: lambda =
    clip(1 + k*phi-hat, 0.25, 1) never reaches the corner
    when phi is negative -- at phi=-0.4 it captures 86.3%
    of the oracle gain against the binary rule's 99.5%,
    and at phi=-0.1 only 33.9% against 76.5% -- but it
    fixes the dose when phi >= 0, erring at mean lambda
    0.85-0.93 instead of sitting in the 0.25 corner from
    estimator bias; EWMA-smoothing lambda is pure lag)
    and are read back from
    ``results_t96_lambda_continuo.csv``.
    Full analysis in ``teses-radicais/T96_lambda-continuo.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 96).
    """
    print("\n== Scenario 109 — T96: continuous lambda ==")
    print("Honest dose, diluted capture:")
    print("continuous lambda never reaches the corner.")
    print("Source: sim_t96_lambda_continuo.py /")
    print("results_t96_lambda_continuo.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T96_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t96_lambda_continuo.csv not found — run sim_t96_lambda_continuo.py to generate it.")
        return
    wanted = [
        ("T96-PHIm04-BIN30", "phi=-0.4 median NAV binary30 US$ (extra=beat)"),
        ("T96-PHIm04-CONT30", "phi=-0.4 median NAV cont30 US$ (extra=beat)"),
        ("T96-PHIm01-BIN30", "phi=-0.1 median NAV binary30 US$ (extra=beat)"),
        ("T96-PHIm01-CONT30", "phi=-0.1 median NAV cont30 US$ (extra=beat)"),
        ("T96-PHI0-BIN30L", "phi=0 mean lambda binary30 (extra=low share)"),
        ("T96-PHI0-CONT30L", "phi=0 mean lambda cont30 (extra=low share)"),
        ("T96-PHIp01-BIN30", "phi=+0.1 median NAV binary30 US$ (extra=beat)"),
        ("T96-PHIp01-CONT30", "phi=+0.1 median NAV cont30 US$ (extra=beat)"),
        ("T96-TROCAmp-CONT30T", "flip - to + turnover cont30 US$ (extra=capture)"),
        ("T96-TROCApm-BIN30T", "flip + to - turnover binary30 US$ (extra=capture)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t96_lambda_continuo.csv: {', '.join(missing)} — re-run sim_t96_lambda_continuo.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: binary vs continuous is which error")
    print("the product declares; M9 either way.")
    print("Decide with T26, T36, T90-T95, section-10.")


def print_t97_comparison():
    """Scenario 110 — T97 short-ramp lambda.

    Numbers come from ``sim_t97_lambda_rampa.py``
    (2,000 seeded synthetic 90-day AR(1) paths per regime,
    sigma 3.5%/day, 90-day warm-up history: a short ramp
    -- lambda=0.25 already at phi-hat <= -width, 1 at
    phi-hat >= 0 -- recovers the capture the T96 linear
    rule diluted: width 0.10 captures 97.5% of the oracle
    gain at phi=-0.4 and 63.7% at phi=-0.1, against the
    binary rule's 99.1%/69.8% and the linear rule's
    78.7%/33.4%, with intermediate dose when phi >= 0
    and the most balanced regime flips; the pure -0.15
    step has the cleanest dose but captures only 32.1%
    at phi=-0.1) and are read back from
    ``results_t97_lambda_rampa.csv``.
    Full analysis in ``teses-radicais/T97_lambda-rampa.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 97).
    """
    print("\n== Scenario 110 — T97: short-ramp lambda ==")
    print("Capture back, dose in the middle:")
    print("width 0.10 walks the T96 frontier.")
    print("Source: sim_t97_lambda_rampa.py /")
    print("results_t97_lambda_rampa.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T97_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t97_lambda_rampa.csv not found — run sim_t97_lambda_rampa.py to generate it.")
        return
    wanted = [
        ("T97-PHIm04-BIN30", "phi=-0.4 median NAV binary30 US$ (extra=beat)"),
        ("T97-PHIm04-RAMPA10", "phi=-0.4 median NAV ramp10 US$ (extra=beat)"),
        ("T97-PHIm01-RAMPA10", "phi=-0.1 median NAV ramp10 US$ (extra=beat)"),
        ("T97-PHIm01-DEGRAU15", "phi=-0.1 median NAV step15 US$ (extra=beat)"),
        ("T97-PHI0-RAMPA10L", "phi=0 mean lambda ramp10 (extra=low share)"),
        ("T97-PHI0-DEGRAU15L", "phi=0 mean lambda step15 (extra=low share)"),
        ("T97-PHIp01-RAMPA10", "phi=+0.1 median NAV ramp10 US$ (extra=beat)"),
        ("T97-PHIp01-CONT30", "phi=+0.1 median NAV cont30 US$ (extra=beat)"),
        ("T97-TROCAmp-RAMPA10T", "flip - to + turnover ramp10 US$ (extra=capture)"),
        ("T97-TROCApm-RAMPA10T", "flip + to - turnover ramp10 US$ (extra=capture)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t97_lambda_rampa.csv: {', '.join(missing)} — re-run sim_t97_lambda_rampa.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: ramp 0.10 is the family compromise;")
    print("M9 either way.")
    print("Decide with T26, T36, T90-T96, section-10.")


def print_t98_comparison():
    """Scenario 111 — T98 fine ramp and window 60.

    Numbers come from ``sim_t98_rampa_janela.py``
    (2,000 seeded synthetic 90-day AR(1) paths per regime,
    sigma 3.5%/day, 90-day warm-up history: fine ramp
    widths 0.05/0.075 buy ~1 point of capture at phi=-0.4
    (96.1% vs 94.9% at width 0.10, binary 97.2%) and
    nothing clear at phi=-0.1, at a dose cost when
    phi >= 0; window 60 dominates with stable phi
    (ramp 0.10 W60 captures 100.0% at phi=-0.4, mean
    lambda 0.94 at phi=+0.1) but collapses on day-45
    regime flips (-2.3%/32.6% capture vs 46.5%/68.7%
    for window 30) -- window length is a bet on the
    regime flip rate, which M9 must measure) and are
    read back from ``results_t98_rampa_janela.csv``.
    Full analysis in ``teses-radicais/T98_rampa-fina-janela60.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 98).
    """
    print("\n== Scenario 111 — T98: fine ramp, window 60 ==")
    print("Width is settled; window is a flip-rate bet:")
    print("W60 wins stable, collapses on flips.")
    print("Source: sim_t98_rampa_janela.py /")
    print("results_t98_rampa_janela.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T98_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t98_rampa_janela.csv not found — run sim_t98_rampa_janela.py to generate it.")
        return
    wanted = [
        ("T98-PHIm04-RAMPA05", "phi=-0.4 median NAV ramp05 US$ (extra=beat)"),
        ("T98-PHIm04-RAMPA10W60", "phi=-0.4 median NAV ramp10W60 US$ (extra=beat)"),
        ("T98-PHIm01-BIN60", "phi=-0.1 median NAV binary60 US$ (extra=beat)"),
        ("T98-PHIm01-RAMPA10W60", "phi=-0.1 median NAV ramp10W60 US$ (extra=beat)"),
        ("T98-PHI0-RAMPA05L", "phi=0 median lambda ramp05 (extra=low share)"),
        ("T98-PHIp01-RAMPA10W60L", "phi=+0.1 median lambda ramp10W60 (extra=low share)"),
        ("T98-TROCAmp-RAMPA10T", "flip - to + turnover ramp10 US$ (extra=capture)"),
        ("T98-TROCAmp-RAMPA10W60T", "flip - to + turnover ramp10W60 US$ (extra=capture)"),
        ("T98-TROCApm-RAMPA10T", "flip + to - turnover ramp10 US$ (extra=capture)"),
        ("T98-TROCApm-RAMPA10W60T", "flip + to - turnover ramp10W60 US$ (extra=capture)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t98_rampa_janela.csv: {', '.join(missing)} — re-run sim_t98_rampa_janela.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: width 0.10 stands; window 30 is the")
    print("prudent default until M9 measures flip rate.")
    print("Decide with T26, T36, T90-T97, section-10.")





def print_t99_comparison():
    """Scenario 112 — T99 dual window, frequent flips.

    Numbers come from ``sim_t99_janela_dupla.py``
    (2,000 seeded synthetic 90-day AR(1) paths per regime,
    sigma 3.5%/day, 90-day warm-up: dual window = ramp
    0.10 on phi-hat60, switching to phi-hat30 when the
    two signs disagree; flips every 30/15 days added.
    Dual recovers most of window 60's flip loss
    (54.3%/54.3% capture on day-45 flips vs 61.5%/56.4%
    window 30 and 11.9%/34.7% window 60), is best at
    30-day flips (44.8%), and everything collapses at
    15-day flips (dual 8.1%, W30 9.8%, W60 -0.6%) --
    faster than the short window, no estimator works)
    and are read back from
    ``results_t99_janela_dupla.csv``. Full analysis in
    ``teses-radicais/T99_janela-dupla.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 99).
    """
    print("\n== Scenario 112 — T99: dual window ==")
    print("Sign disagreement as flip alarm:")
    print("near-best everywhere except 15-day flips.")
    print("Source: sim_t99_janela_dupla.py /")
    print("results_t99_janela_dupla.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T99_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t99_janela_dupla.csv not found — run sim_t99_janela_dupla.py to generate it.")
        return
    wanted = [
        ("T99-PHIm04-DUPLAT", "phi=-0.4 turnover dual US$ (extra=capture)"),
        ("T99-PHIp01-DUPLA", "phi=+0.1 median NAV dual US$ (extra=beat)"),
        ("T99-TROCAmp-DUPLAT", "flip - to + turnover dual US$ (extra=capture)"),
        ("T99-TROCAmp-RAMPA60T", "flip - to + turnover ramp60 US$ (extra=capture)"),
        ("T99-TROCApm-DUPLAT", "flip + to - turnover dual US$ (extra=capture)"),
        ("T99-TROCA30-DUPLAT", "flip/30d turnover dual US$ (extra=capture)"),
        ("T99-TROCA15-DUPLAT", "flip/15d turnover dual US$ (extra=capture)"),
        ("T99-TROCA15-RAMPA30T", "flip/15d turnover ramp30 US$ (extra=capture)"),
        ("T99-TROCA15-RAMPA60T", "flip/15d turnover ramp60 US$ (extra=capture)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t99_janela_dupla.csv: {', '.join(missing)} — re-run sim_t99_janela_dupla.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: dual window is the family reference")
    print("if flips are 30d+; at 15d, lambda=1.")
    print("Decide with T26, T36, T90-T98, section-10.")


def print_t100_comparison():
    """Scenario 113 — T100 random (Markov) regime switching.

    Numbers come from ``sim_t100_troca_markov.py``
    (2,000 seeded synthetic 90-day AR(1) paths per mean
    duration D in {15, 30, 60, 120} days, sigma 3.5%/day,
    90-day warm-up from the same process: phi in
    {-0.4, +0.4} flips with daily probability 1/D.
    The 15-day collapse of T99 was the clock, not the
    rate: at D=15 random, ramp-30 captures 32.9% and
    dual 26.8% of the oracle gain vs 9.8%/8.1%
    deterministic; dual never beats plain ramp-30 and
    window 60 loses everywhere) and are read back from
    ``results_t100_troca_markov.csv``. Full analysis in
    ``teses-radicais/T100_troca-markov.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 100).
    """
    print("\n== Scenario 113 — T100: Markov switching ==")
    print("Random regime durations: the 15-day")
    print("collapse was the clock, not the rate.")
    print("Source: sim_t100_troca_markov.py /")
    print("results_t100_troca_markov.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T100_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t100_troca_markov.csv not found — run sim_t100_troca_markov.py to generate it.")
        return
    wanted = [
        ("T100-D15-RAMPA30T", "D=15 turnover ramp30 US$ (extra=capture)"),
        ("T100-D15-DUPLAT", "D=15 turnover dual US$ (extra=capture)"),
        ("T100-D30-RAMPA30T", "D=30 turnover ramp30 US$ (extra=capture)"),
        ("T100-D30-DUPLAT", "D=30 turnover dual US$ (extra=capture)"),
        ("T100-D60-RAMPA30T", "D=60 turnover ramp30 US$ (extra=capture)"),
        ("T100-D60-DUPLAT", "D=60 turnover dual US$ (extra=capture)"),
        ("T100-D120-RAMPA30T", "D=120 turnover ramp30 US$ (extra=capture)"),
        ("T100-D120-DUPLAT", "D=120 turnover dual US$ (extra=capture)"),
        ("T100-D15-RAMPA60T", "D=15 turnover ramp60 US$ (extra=capture)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t100_troca_markov.csv: {', '.join(missing)} — re-run sim_t100_troca_markov.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<38} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 112)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<38} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: ramp 0.10 window 30 is the reference")
    print("again; M9 measures duration distribution.")
    print("Decide with T26, T36, T90-T99, section-10.")

def print_t101_comparison():
    """Scenario 114 — T101 asymmetric regime durations.

    Numbers come from ``sim_t101_duracoes_assimetricas.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration pair (D-, D+) in {(15,15), (15,60),
    (60,15), (30,90), (90,30)} days, sigma 3.5%/day,
    90-day warm-up from the same process: which regime
    is long decides — ramp-30 captures 3.8% of the
    oracle gain at (15,60) vs 85.4% at (60,15), and
    37.0% at (30,90) vs 87.6% at (90,30); the dual
    window revives under asymmetry) and are read back
    from ``results_t101_duracoes_assimetricas.csv``.
    Full analysis in
    ``teses-radicais/T101_duracoes-assimetricas.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 101).
    """
    print("\n== Scenario 114 — T101: asymmetric durations ==")
    print("Which regime is long decides the capture,")
    print("not the mean duration.")
    print("Source: sim_t101_duracoes_assimetricas.py /")
    print("results_t101_duracoes_assimetricas.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T101_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t101_duracoes_assimetricas.csv not found — run sim_t101_duracoes_assimetricas.py to generate it.")
        return
    wanted = [
        ("T101-D15x15-RAMPA30T", "D-=15 D+=15 turnover ramp30 US$ (extra=capture)"),
        ("T101-D15x60-RAMPA30T", "D-=15 D+=60 turnover ramp30 US$ (extra=capture)"),
        ("T101-D15x60-DUPLAT", "D-=15 D+=60 turnover dual US$ (extra=capture)"),
        ("T101-D60x15-RAMPA30T", "D-=60 D+=15 turnover ramp30 US$ (extra=capture)"),
        ("T101-D60x15-DUPLAT", "D-=60 D+=15 turnover dual US$ (extra=capture)"),
        ("T101-D30x90-RAMPA30T", "D-=30 D+=90 turnover ramp30 US$ (extra=capture)"),
        ("T101-D90x30-RAMPA30T", "D-=90 D+=30 turnover ramp30 US$ (extra=capture)"),
        ("T101-D15x60-RAMPA30", "D-=15 D+=60 median NAV ramp30 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t101_duracoes_assimetricas.csv: {', '.join(missing)} — re-run sim_t101_duracoes_assimetricas.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<44} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 118)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<44} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: M9 measures the (D-, D+) pair; short")
    print("rare reversal has almost no prize to capture.")
    print("Decide with T26, T36, T90-T100, section-10.")


def print_t102_comparison():
    """Scenario 115 — T102 duration-distribution shape.

    Numbers come from ``sim_t102_forma_duracao.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean in both
    regimes, sigma 3.5%/day, 90-day warm-up from the
    same process: regular durations blind the
    estimator — ramp-30 captures 45.6% of the oracle
    gain under geometric durations and 50.6% under a
    5/55-day mixture, but 5.1% with a 15-day minimum,
    -3.2% with a 25-day minimum and -17.5% at fixed
    30 days; capture follows the share of days in
    regimes longer than the window) and are read back
    from ``results_t102_forma_duracao.csv``.
    Full analysis in
    ``teses-radicais/T102_forma-duracao.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 102).
    """
    print("\n== Scenario 115 — T102: duration shape ==")
    print("Regular regimes blind the estimator;")
    print("the long tail is what it sees.")
    print("Source: sim_t102_forma_duracao.py /")
    print("results_t102_forma_duracao.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T102_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t102_forma_duracao.csv not found — run sim_t102_forma_duracao.py to generate it.")
        return
    wanted = [
        ("T102-GEOM-RAMPA30T", "GEOM turnover ramp30 US$ (extra=capture)"),
        ("T102-MISTURA-RAMPA30T", "MISTURA 5/55 turnover ramp30 US$ (extra=capture)"),
        ("T102-MIN15-RAMPA30T", "MIN15 turnover ramp30 US$ (extra=capture)"),
        ("T102-MIN25-RAMPA30T", "MIN25 turnover ramp30 US$ (extra=capture)"),
        ("T102-FIXO-RAMPA30T", "FIXO turnover ramp30 US$ (extra=capture)"),
        ("T102-FIXO-DUPLAT", "FIXO turnover dual US$ (extra=capture)"),
        ("T102-FIXO-RAMPA30", "FIXO median NAV ramp30 US$ (extra=beats L1)"),
        ("T102-MISTURA-RAMPA30", "MISTURA median NAV ramp30 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t102_forma_duracao.csv: {', '.join(missing)} — re-run sim_t102_forma_duracao.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: M9 measures the duration distribution,")
    print("not just the mean pair (T101).")
    print("Decide with T26, T36, T90-T101, section-10.")

def print_t103_comparison():
    """Scenario 116 — T103 short window, regular durations.

    Numbers come from ``sim_t103_janela_curta.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: shortening the ramp window rescues
    capture under regular durations — fixed-30
    capture goes from -4.9% at window 30 to 55.2%
    at window 10, minimum-25 from -11.9% to 36.4%,
    geometric from 48.4% to 63.1%; the cost is dose
    (mean lambda 0.57-0.58), not turnover) and are
    read back from ``results_t103_janela_curta.csv``.
    Full analysis in
    ``teses-radicais/T103_janela-curta.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 103).
    """
    print("\n== Scenario 116 — T103: short window ==")
    print("A window a third of the typical duration")
    print("makes even regular regimes readable.")
    print("Source: sim_t103_janela_curta.py /")
    print("results_t103_janela_curta.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T103_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t103_janela_curta.csv not found — run sim_t103_janela_curta.py to generate it.")
        return
    wanted = [
        ("T103-FIXO-RAMPA30T", "FIXO turnover ramp30 US$ (extra=capture)"),
        ("T103-FIXO-RAMPA15T", "FIXO turnover ramp15 US$ (extra=capture)"),
        ("T103-FIXO-RAMPA10T", "FIXO turnover ramp10 US$ (extra=capture)"),
        ("T103-MIN25-RAMPA30T", "MIN25 turnover ramp30 US$ (extra=capture)"),
        ("T103-MIN25-RAMPA10T", "MIN25 turnover ramp10 US$ (extra=capture)"),
        ("T103-GEOM-RAMPA30T", "GEOM turnover ramp30 US$ (extra=capture)"),
        ("T103-GEOM-RAMPA10T", "GEOM turnover ramp10 US$ (extra=capture)"),
        ("T103-FIXO-RAMPA10", "FIXO median NAV ramp10 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t103_janela_curta.csv: {', '.join(missing)} — re-run sim_t103_janela_curta.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: the blindness was the window's, not")
    print("the adaptive lambda's; match window to the")
    print("duration distribution the M9 measures.")
    print("Decide with T26, T36, T90-T102, section-10.")

def print_t104_comparison():
    """Scenario 117 — T104 minimum window, wide ramp.

    Numbers come from ``sim_t104_janela_minima.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: windows 5/7/10 crossed with ramp
    widths 0.10/0.20/0.30 — window 5 loses in all
    shapes, a wider ramp helps it but does not
    rescue it, and the optimum is interior at
    windows 7-10) and are read back from
    ``results_t104_janela_minima.csv``. Full
    analysis in
    ``teses-radicais/T104_janela-minima-rampa-larga.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 104).
    """
    print("\n== Scenario 117 — T104: minimum window, wide ramp ==")
    print("Window 5 loses everywhere; a wider ramp")
    print("helps it but does not rescue it.")
    print("Source: sim_t104_janela_minima.py /")
    print("results_t104_janela_minima.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T104_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t104_janela_minima.csv not found — run sim_t104_janela_minima.py to generate it.")
        return
    wanted = [
        ("T104-FIXO-W5L10T", "FIXO turnover W5L10 US$ (extra=capture)"),
        ("T104-FIXO-W5L30T", "FIXO turnover W5L30 US$ (extra=capture)"),
        ("T104-FIXO-W7L10T", "FIXO turnover W7L10 US$ (extra=capture)"),
        ("T104-FIXO-W10L30T", "FIXO turnover W10L30 US$ (extra=capture)"),
        ("T104-MIN25-W10L10T", "MIN25 turnover W10L10 US$ (extra=capture)"),
        ("T104-GEOM-W7L20T", "GEOM turnover W7L20 US$ (extra=capture)"),
        ("T104-GEOM-W5L10T", "GEOM turnover W5L10 US$ (extra=capture)"),
        ("T104-FIXO-W10L30", "FIXO median NAV W10L30 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t104_janela_minima.csv: {', '.join(missing)} — re-run sim_t104_janela_minima.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: the optimum window is interior")
    print("(7-10 days); ramp width is dose,")
    print("not a window fix.")
    print("Decide with T26, T36, T90-T103, section-10.")

def print_t105_comparison():
    """Scenario 118 — T105 turnover cost priced.

    Numbers come from ``sim_t105_custo_giro.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: cost 0/2.5/5/10 bps on |trade| of
    each daily rebalance — cost is a relative ally
    of adaptive lambda because L1 turns over far
    more, net capture rises with cost, and the
    T104 ranking is unchanged) and are read back
    from ``results_t105_custo_giro.csv``. Full
    analysis in
    ``teses-radicais/T105_custo-do-giro.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 105).
    """
    print("\n== Scenario 118 — T105: turnover cost priced ==")
    print("Linear turnover cost helps adaptive lambda")
    print("relatively: L1 turns over far more.")
    print("Source: sim_t105_custo_giro.py /")
    print("results_t105_custo_giro.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T105_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t105_custo_giro.csv not found — run sim_t105_custo_giro.py to generate it.")
        return
    wanted = [
        ("T105-GEOM-C000-L1T", "GEOM turnover L1 US$ (extra=net capture)"),
        ("T105-GEOM-C000-W10L10T", "GEOM turnover W10L10 US$ (extra=net capture)"),
        ("T105-GEOM-C100-L1D", "GEOM drag 10bps L1 US$ (extra=drag/NAV0)"),
        ("T105-GEOM-C100-W10L10D", "GEOM drag 10bps W10L10 US$ (extra=drag/NAV0)"),
        ("T105-GEOM-C100-W10L10T", "GEOM turnover 10bps W10L10 US$ (extra=net capture)"),
        ("T105-MIN25-C100-W10L10T", "MIN25 turnover 10bps W10L10 US$ (extra=net capture)"),
        ("T105-FIXO-C100-W10L30", "FIXO median NAV 10bps W10L30 US$ (extra=beats L1)"),
        ("T105-FIXO-C100-L1", "FIXO median NAV 10bps L1 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t105_custo_giro.csv: {', '.join(missing)} — re-run sim_t105_custo_giro.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: pricing turnover up to 10 bps does")
    print("not change window 7-10 / width 0.10-0.20;")
    print("every NAV falls in absolute terms.")
    print("Decide with T26, T36, T90-T104, section-10.")


def print_t106_comparison():
    """Scenario 119 — T106 fixed cost per call.

    Numbers come from ``sim_t106_custo_fixo.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: fixed US$ 0/0.5/2/10/50 per rebalance
    call for daily L1, oracle and W10L10 plus band
    variants that only call when |target trade| is
    at least 1% or 3% of NAV — the daily fixed cost
    is a neutral tax because every daily policy pays
    90 calls, and the 3% band cuts W10L10 to 38 calls
    at no median NAV cost) and are read back from
    ``results_t106_custo_fixo.csv``. Full analysis in
    ``teses-radicais/T106_custo-fixo-chamada.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 106).
    """
    print("\n== Scenario 119 — T106: fixed cost per call ==")
    print("Daily fixed cost is a neutral tax (90 calls")
    print("for every daily policy); a 3% band cuts")
    print("W10L10 to 38 calls at no median NAV cost.")
    print("Source: sim_t106_custo_fixo.py /")
    print("results_t106_custo_fixo.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T106_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t106_custo_fixo.csv not found — run sim_t106_custo_fixo.py to generate it.")
        return
    wanted = [
        ("T106-GEOM-F0000-W10L10", "GEOM NAV F=0 W10L10 daily US$ (extra=beats L1)"),
        ("T106-GEOM-F0000-W10L10B3", "GEOM NAV F=0 W10L10B3 US$ (extra=beats L1)"),
        ("T106-GEOM-F0000-W10L10B3C", "GEOM calls/90d W10L10B3 (extra=calls/90)"),
        ("T106-GEOM-F0100-W10L10B3T", "GEOM turnover F=10 W10L10B3 US$ (extra=capture)"),
        ("T106-GEOM-F0500-W10L10B3D", "GEOM drag F=50 W10L10B3 US$ (extra=drag/NAV0)"),
        ("T106-MIN25-F0500-W10L10B3", "MIN25 NAV F=50 W10L10B3 US$ (extra=beats L1)"),
        ("T106-FIXO-F0500-L1", "FIXO NAV F=50 L1 daily US$ (extra=beats L1)"),
        ("T106-FIXO-F0500-W10L10B3", "FIXO NAV F=50 W10L10B3 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t106_custo_fixo.csv: {', '.join(missing)} — re-run sim_t106_custo_fixo.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: fixed cost does not invert the sign")
    print("against adaptive lambda; band ~3% of NAV")
    print("is the call policy. Capture >100% at F=50")
    print("measures the daily oracle ruler, not the rule.")
    print("Decide with T26, T36, T90-T105, section-10.")


def print_t107_comparison():
    """Scenario 120 — T107 combined fixed+linear cost, banded oracle.

    Numbers come from ``sim_t107_custo_combinado.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: fixed US$ 0/10/50 per call crossed with
    linear 0/5/10 bps on |trade| for daily L1, L1B3,
    daily W10L10, W10L10B3 and a banded oracle ORAB3
    as the new ruler — the two costs simply add
    (interaction under US$ 10.52) and capture against
    ORAB3 stays below 100% across the grid) and are
    read back from ``results_t107_custo_combinado.csv``.
    Full analysis in
    ``teses-radicais/T107_custo-combinado-oraculo-banda.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 107).
    """
    print("\n== Scenario 120 — T107: combined cost, banded oracle ==")
    print("Fixed + linear costs simply add; with the")
    print("oracle on the same 3% band, W10L10B3 capture")
    print("stays below 100% and rises with cost.")
    print("Source: sim_t107_custo_combinado.py /")
    print("results_t107_custo_combinado.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T107_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t107_custo_combinado.csv not found — run sim_t107_custo_combinado.py to generate it.")
        return
    wanted = [
        ("T107-GEOM-F00C00-W10L10B3", "GEOM NAV F=0 c=0 W10L10B3 US$ (extra=beats L1)"),
        ("T107-GEOM-F10C10-W10L10B3T", "GEOM turnover F=10 c=10 W10L10B3 US$ (extra=capture)"),
        ("T107-GEOM-F50C10-L1D", "GEOM drag F=50 c=10 L1 daily US$ (extra=drag/NAV0)"),
        ("T107-GEOM-F50C10-W10L10B3D", "GEOM drag F=50 c=10 W10L10B3 US$ (extra=drag/NAV0)"),
        ("T107-GEOM-F50C10-W10L10B3I", "GEOM interaction F=50 c=10 W10L10B3 US$ (extra=/NAV0)"),
        ("T107-MIN25-F50C10-W10L10B3", "MIN25 NAV F=50 c=10 W10L10B3 US$ (extra=beats L1)"),
        ("T107-MIN25-F50C10-ORAB3", "MIN25 NAV F=50 c=10 ORAB3 US$ (extra=beats L1)"),
        ("T107-FIXO-F50C10-W10L10B3T", "FIXO turnover F=50 c=10 W10L10B3 US$ (extra=capture)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t107_custo_combinado.csv: {', '.join(missing)} — re-run sim_t107_custo_combinado.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: pricing one cost at a time (T105/T106)")
    print("distorted nothing; the band, not lambda, is")
    print("what protects NAV when calls are expensive.")
    print("Decide with T26, T36, T90-T106, section-10.")


def print_t108_comparison():
    """Scenario 121 — T108 band on delta deviation vs on trade.

    Numbers come from ``sim_t108_banda_delta.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: W10L10 and the oracle under a 3% band
    on |target trade| (BT3, the T107 definition)
    versus 3%/6%/12% bands on the pre-call delta
    deviation |delta_pre + NAV| / NAV (BD3/BD6/BD12),
    at combined cost F US$ 0/10/50 per call crossed
    with c 0/10 bps on |trade| — BD3 calls 63 times
    against BT3's 38 for ~1 point less mean carried
    deviation and lower NAV once calls cost anything,
    BD6 matches the call count without gaining, and
    BD12 (20 calls) wins on NAV at high F at the
    price of 5.7% mean carried deviation) and are
    read back from ``results_t108_banda_delta.csv``.
    Full analysis in
    ``teses-radicais/T108_banda-delta.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 108).
    """
    print("\n== Scenario 121 — T108: band on delta deviation ==")
    print("The T107 band on |target trade| survives:")
    print("a 3% delta band calls 63x vs 38x, carries")
    print("~1 point less deviation and loses NAV;")
    print("no daily band caps the peak deviation.")
    print("Source: sim_t108_banda_delta.py /")
    print("results_t108_banda_delta.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T108_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t108_banda_delta.csv not found — run sim_t108_banda_delta.py to generate it.")
        return
    wanted = [
        ("T108-GEOM-F00C00-W10L10BT3", "GEOM NAV F=0 c=0 W10L10BT3 US$ (extra=beats L1)"),
        ("T108-GEOM-F00C00-W10L10BD3C", "GEOM calls F=0 c=0 W10L10BD3 (extra=calls/90)"),
        ("T108-GEOM-F00C00-W10L10BT3V", "GEOM mean carried deviation BT3 (extra=max pre-call)"),
        ("T108-GEOM-F50C10-W10L10BD3D", "GEOM drag F=50 c=10 W10L10BD3 US$ (extra=drag/NAV0)"),
        ("T108-MIN25-F50C10-W10L10BD12", "MIN25 NAV F=50 c=10 W10L10BD12 US$ (extra=beats L1)"),
        ("T108-FIXO-F50C10-W10L10BT3T", "FIXO turnover F=50 c=10 W10L10BT3 US$ (extra=capture vs ORABD3)"),
        ("T108-FIXO-F50C10-ORABT3", "FIXO NAV F=50 c=10 ORABT3 US$ (extra=beats L1)"),
        ("T108-FIXO-F50C10-ORABD3", "FIXO NAV F=50 c=10 ORABD3 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t108_banda_delta.csv: {', '.join(missing)} — re-run sim_t108_banda_delta.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: keep the band on |target trade| ~3%;")
    print("band width trades delta fidelity against")
    print("call cost, priced by the real F from M4.")
    print("Decide with T26, T36, T90-T107, section-10.")


def print_t109_comparison():
    """Scenario 122 — T109 volatility-correlated gas.

    Numbers come from ``sim_t109_gas_correlacionado.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: same mean call cost Fbar allocated as
    CONST, LIN (F proportional to |r|) or QUAD
    (F proportional to r^2), for L1/W10L10 daily,
    W10L10 under BT3/BD3/BD12 and the BT3 oracle, at
    Fbar US$ 10/50 crossed with c 0/10 bps — the band
    pays 1.34-1.51x Fbar per call under BT3 and up to
    ~2x under BD12/QUAD while daily policies pay
    ~1x, the BT3 drag rises ~US$ 640 (LIN) to ~US$ 920
    (QUAD) at Fbar=50, c=10 bps, and the T108 ranking
    never inverts) and are read back from
    ``results_t109_gas_correlacionado.csv``.
    Full analysis in
    ``teses-radicais/T109_gas-correlacionado.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 109).
    """
    print("\n== Scenario 122 — T109: correlated gas ==")
    print("Same mean F, allocated to volatile days:")
    print("the band pays 1.34-1.51x Fbar per call")
    print("(BT3; BD12 up to ~2x), daily pays ~1x;")
    print("the T108 ranking never inverts.")
    print("Source: sim_t109_gas_correlacionado.py /")
    print("results_t109_gas_correlacionado.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T109_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t109_gas_correlacionado.csv not found — run sim_t109_gas_correlacionado.py to generate it.")
        return
    wanted = [
        ("T109-GEOM-CONST-F50C10-W10L10BT3D", "GEOM drag CONST Fbar=50 c=10 BT3 US$ (extra=drag/NAV0)"),
        ("T109-GEOM-LIN-F50C10-W10L10BT3D", "GEOM drag LIN Fbar=50 c=10 BT3 US$ (extra=drag/NAV0)"),
        ("T109-GEOM-QUAD-F50C10-W10L10BT3D", "GEOM drag QUAD Fbar=50 c=10 BT3 US$ (extra=drag/NAV0)"),
        ("T109-GEOM-QUAD-F50C10-W10L10BT3G", "GEOM avg F/call QUAD BT3 US$ (extra=xFbar)"),
        ("T109-GEOM-QUAD-F50C10-L1G", "GEOM avg F/call QUAD L1 daily US$ (extra=xFbar)"),
        ("T109-MIN25-QUAD-F50C10-W10L10BD12", "MIN25 NAV QUAD Fbar=50 c=10 BD12 US$ (extra=beats L1)"),
        ("T109-FIXO-QUAD-F50C10-W10L10BT3", "FIXO NAV QUAD Fbar=50 c=10 BT3 US$ (extra=beats L1)"),
        ("T109-FIXO-QUAD-F50C10-W10L10BD12G", "FIXO avg F/call QUAD BD12 US$ (extra=xFbar)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t109_gas_correlacionado.csv: {', '.join(missing)} — re-run sim_t109_gas_correlacionado.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: quote F conditional on call days")
    print("(1.3-2.0x the calendar mean) at M4;")
    print("band ~3% and the T108 ranking survive.")
    print("Decide with T26, T36, T90-T108, section-10.")

def print_t110_comparison():
    """Scenario 123 — T110 waiting for gas to fall.

    Numbers come from ``sim_t110_espera_gas.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: BT3/BD12 bands with a patient keeper
    that defers a triggered call up to 1-2 days when
    the day's F exceeds 1.5x Fbar, hard cap at 20%
    NAV deviation, under LIN/QUAD correlated gas at
    Fbar US$ 10/50 crossed with c 0/10 bps — waiting
    erases the T109 selection premium (BT3 mean F per
    call 1.34-1.51x Fbar down to 0.89-1.01x) and
    pays at Fbar=50 (BT3E1 median NAV +US$ 323-941
    over BT3 at c=10 bps) but loses at Fbar=10 in
    every cell; the second waiting day never pays)
    and are read back from
    ``results_t110_espera_gas.csv``.
    Full analysis in
    ``teses-radicais/T110_espera-gas.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 110).
    """
    print("\n== Scenario 123 — T110: waiting for gas ==")
    print("Patient keeper (defer 1 day if F > 1.5x Fbar,")
    print("20% deviation cap) erases the T109 premium;")
    print("pays at Fbar=50, loses at Fbar=10.")
    print("Source: sim_t110_espera_gas.py /")
    print("results_t110_espera_gas.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T110_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t110_espera_gas.csv not found — run sim_t110_espera_gas.py to generate it.")
        return
    wanted = [
        ("T110-GEOM-QUAD-F50C10-W10L10BT3", "GEOM NAV QUAD Fbar=50 c=10 BT3 US$ (extra=beats L1)"),
        ("T110-GEOM-QUAD-F50C10-W10L10BT3E1", "GEOM NAV QUAD Fbar=50 c=10 BT3E1 US$ (extra=beats L1)"),
        ("T110-GEOM-QUAD-F50C10-W10L10BT3E1G", "GEOM avg F/call QUAD BT3E1 US$ (extra=xFbar)"),
        ("T110-GEOM-QUAD-F50C10-W10L10BT3E1W", "GEOM deferrals QUAD BT3E1 (extra=expensive-call share)"),
        ("T110-MIN25-LIN-F10C10-W10L10BT3E1", "MIN25 NAV LIN Fbar=10 c=10 BT3E1 US$ (extra=beats L1)"),
        ("T110-MIN25-LIN-F10C10-W10L10BT3", "MIN25 NAV LIN Fbar=10 c=10 BT3 US$ (extra=beats L1)"),
        ("T110-FIXO-QUAD-F50C10-W10L10BD12E1", "FIXO NAV QUAD Fbar=50 c=10 BD12E1 US$ (extra=beats L1)"),
        ("T110-FIXO-QUAD-F50C10-W10L10BD12", "FIXO NAV QUAD Fbar=50 c=10 BD12 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t110_espera_gas.csv: {', '.join(missing)} — re-run sim_t110_espera_gas.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: patient keeper only above the breakeven")
    print("Fbar (~US$ 14-32 at this NAV scale, M4 quotes);")
    print("one waiting day, not two.")
    print("Decide with T26, T36, T90-T109, section-10.")


def print_t111_comparison():
    """Scenario 124 — T111 waiting threshold/cap grid.

    Numbers come from ``sim_t111_limiar_teto_espera.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: BT3E1 patient keeper swept over
    deferral threshold {1.0, 1.25, 1.5, 2.0, 3.0}x
    Fbar and deviation cap {10%, 20%, 30%} of NAV,
    under LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps — the optimum sits at threshold 1.0x
    in all six mode x shape combinations at
    Fbar=50, a 10% cap switches waiting off, and
    no pair rescues Fbar=10, where only 3 of 90
    cells beat BT3) and are read back from
    ``results_t111_limiar_teto_espera.csv``.
    Full analysis in
    ``teses-radicais/T111_limiar-teto-espera.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 111).
    """
    print("\n== Scenario 124 — T111: threshold/cap grid ==")
    print("Patient-keeper optimum at threshold 1.0x Fbar;")
    print("10% deviation cap switches waiting off;")
    print("no pair rescues low Fbar.")
    print("Source: sim_t111_limiar_teto_espera.py /")
    print("results_t111_limiar_teto_espera.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T111_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t111_limiar_teto_espera.csv not found — run sim_t111_limiar_teto_espera.py to generate it.")
        return
    wanted = [
        ("T111-GEOM-QUAD-F50C10-W10L10BT3", "GEOM NAV QUAD Fbar=50 BT3 US$ (extra=beats L1)"),
        ("T111-GEOM-QUAD-F50C10-W10L10BT3E1L100T30", "GEOM NAV QUAD Fbar=50 L1.0/T30 US$ (extra=beats)"),
        ("T111-GEOM-QUAD-F50C10-W10L10BT3E1L150T20", "GEOM NAV QUAD Fbar=50 L1.5/T20 US$ (extra=beats)"),
        ("T111-GEOM-QUAD-F50C10-W10L10BT3E1L150T10", "GEOM NAV QUAD Fbar=50 L1.5/T10 US$ (extra=beats)"),
        ("T111-GEOM-QUAD-F50C10-W10L10BT3E1L100T30G", "GEOM avg F/call QUAD L1.0/T30 US$ (extra=xFbar)"),
        ("T111-FIXO-LIN-F50C10-W10L10BT3E1L100T20", "FIXO NAV LIN Fbar=50 L1.0/T20 US$ (extra=beats)"),
        ("T111-MIN25-LIN-F10C10-W10L10BT3E1L100T20", "MIN25 NAV LIN Fbar=10 L1.0/T20 US$ (extra=beats)"),
        ("T111-MIN25-LIN-F10C10-W10L10BT3", "MIN25 NAV LIN Fbar=10 BT3 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t111_limiar_teto_espera.csv: {', '.join(missing)} — re-run sim_t111_limiar_teto_espera.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: if waiting is adopted (M4 F decides),")
    print("threshold 1.0-1.25x Fbar, cap 20% of NAV;")
    print("cap 10% means do not wait.")
    print("Decide with T26, T36, T90-T110, section-10.")

def print_t112_comparison():
    """Scenario 125 — T112 threshold below 1.0x.

    Numbers come from ``sim_t112_limiar_baixo_espera.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: BT3E1 patient keeper swept over
    deferral threshold {0, 0.5, 0.75, 1.0, 1.25}x
    Fbar and deviation cap {20%, 30%, 40%} of NAV,
    under LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps — the optimum keeps sliding to
    threshold 0 (always defer one day), where waiting
    stops being gas timing and becomes a slower reset
    cadence: 19-20 calls vs 38-39 for BT3, higher
    average F per call than threshold 1.0x, carried
    deviation 6.1-6.6% of NAV; at Fbar=10 zero of 90
    cells beat BT3) and are read back from
    ``results_t112_limiar_baixo_espera.csv``.
    Full analysis in
    ``teses-radicais/T112_limiar-baixo-espera.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 112).
    """
    print("\n== Scenario 125 — T112: threshold below 1.0x ==")
    print("Optimum slides to threshold 0 (always defer);")
    print("waiting becomes slower reset cadence,")
    print("not gas timing; Fbar=10 loses in 90/90 cells.")
    print("Source: sim_t112_limiar_baixo_espera.py /")
    print("results_t112_limiar_baixo_espera.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T112_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t112_limiar_baixo_espera.csv not found — run sim_t112_limiar_baixo_espera.py to generate it.")
        return
    wanted = [
        ("T112-GEOM-LIN-F50C10-W10L10BT3", "GEOM NAV LIN Fbar=50 BT3 US$ (extra=beats L1)"),
        ("T112-GEOM-LIN-F50C10-W10L10BT3E1L000T40", "GEOM NAV LIN Fbar=50 L0/T40 US$ (extra=beats)"),
        ("T112-GEOM-LIN-F50C10-W10L10BT3E1L100T20", "GEOM NAV LIN Fbar=50 L1.0/T20 US$ (extra=beats)"),
        ("T112-GEOM-LIN-F50C10-W10L10BT3E1L000T40C", "GEOM calls LIN L0/T40 (extra=carried deviation)"),
        ("T112-GEOM-LIN-F50C10-W10L10BT3E1L000T40G", "GEOM avg F/call LIN L0/T40 US$ (extra=xFbar)"),
        ("T112-FIXO-QUAD-F50C10-W10L10BT3E1L000T30", "FIXO NAV QUAD Fbar=50 L0/T30 US$ (extra=beats)"),
        ("T112-GEOM-QUAD-F10C10-W10L10BT3E1L050T30", "GEOM NAV QUAD Fbar=10 L0.5/T30 US$ (extra=beats)"),
        ("T112-GEOM-QUAD-F10C10-W10L10BT3", "GEOM NAV QUAD Fbar=10 BT3 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t112_limiar_baixo_espera.csv: {', '.join(missing)} — re-run sim_t112_limiar_baixo_espera.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: threshold has no interior optimum;")
    print("compare L0/T30 vs wide band, matched calls,")
    print("before adopting the patient keeper.")
    print("Decide with T26, T36, T90-T111, section-10.")


def print_t113_comparison():
    """Scenario 126 — T113 wide band, matched calls.

    Numbers come from ``sim_t113_banda_larga_casada.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: threshold-0/cap-30% patient keeper
    (20 calls) against no-wait rules at matched call
    count — wide trade bands BT4.5/BT6/BT9, wide
    delta bands BD9/BD12/BD18 and fixed calendar
    cadences CAD2/CAD3/CAD2LIVRE — under LIN/QUAD
    correlated gas at Fbar US$ 10/50, c = 10 bps.
    BT6 (21 calls) ties threshold 0 at Fbar=50
    (3 of 6 mode x shape wins, -US$ 463.37 to
    +US$ 455.78) with lower carried deviation and a
    higher fraction beating L1, and no real-time gas
    quote; BT9 (14 calls) beats it in 5 of 6; BD12
    at exactly 20 calls loses in 5 of 6; at Fbar=10
    the wide bands beat BT3 in all 6 combinations
    while waiting loses in all 6) and are read back
    from ``results_t113_banda_larga_casada.csv``.
    Full analysis in
    ``teses-radicais/T113_banda-larga-casada.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 113).
    """
    print("\n== Scenario 126 — T113: wide band, matched calls ==")
    print("BT6 ties threshold-0 waiting at matched calls,")
    print("with lower deviation and no gas quote;")
    print("BT9 beats it calling 14x; BD12/CAD2 lose.")
    print("Source: sim_t113_banda_larga_casada.py /")
    print("results_t113_banda_larga_casada.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T113_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t113_banda_larga_casada.csv not found — run sim_t113_banda_larga_casada.py to generate it.")
        return
    wanted = [
        ("T113-GEOM-LIN-F50C10-W10L10BT3E1L000T30", "GEOM NAV LIN Fbar=50 L0/T30 US$ (extra=beats L1)"),
        ("T113-GEOM-LIN-F50C10-W10L10BT6", "GEOM NAV LIN Fbar=50 BT6 US$ (extra=beats L1)"),
        ("T113-GEOM-LIN-F50C10-W10L10BT9", "GEOM NAV LIN Fbar=50 BT9 US$ (extra=beats L1)"),
        ("T113-GEOM-LIN-F50C10-W10L10BT6C", "GEOM calls LIN BT6 (extra=carried deviation)"),
        ("T113-MIN25-QUAD-F50C10-W10L10BT3E1L000T30", "MIN25 NAV QUAD Fbar=50 L0/T30 US$ (extra=beats)"),
        ("T113-MIN25-QUAD-F50C10-W10L10BD12", "MIN25 NAV QUAD Fbar=50 BD12 US$ (extra=beats L1)"),
        ("T113-GEOM-LIN-F10C10-W10L10BT6", "GEOM NAV LIN Fbar=10 BT6 US$ (extra=beats L1)"),
        ("T113-GEOM-LIN-F10C10-W10L10BT3", "GEOM NAV LIN Fbar=10 BT3 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t113_banda_larga_casada.csv: {', '.join(missing)} — re-run sim_t113_banda_larga_casada.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: band width is the main axis (BT6-BT9);")
    print("waiting becomes an optional refinement.")
    print("Decide with T26, T36, T90-T112, section-10.")


def print_t114_comparison():
    """Scenario 127 — T114 extreme width + waiting.

    Numbers come from
    ``sim_t114_largura_extrema_espera.py`` (2,000
    seeded synthetic 90-day AR(1) paths per duration
    shape at the same 30-day mean, sigma 3.5%/day:
    BT3/BT6/BT9/BT12/BT15/BT18 without waiting and
    BT6/BT9/BT12 with 1-day waiting at 1.0x/20% and
    0/30%, plus each width's maximum carried
    deviation, under LIN/QUAD correlated gas at
    Fbar US$ 10/50, c = 10 bps. Gross NAV peaks at
    BT9-BT12 and net NAV at Fbar=10 peaks there too,
    but at Fbar=50 net NAV still rises to the BT18
    edge (6 calls, +US$ 1,853.50 to +US$ 2,586.36
    over BT3) — only the promise limits width:
    median maximum carried deviation 16.0-16.4% of
    NAV for BT3, 30.5-31.3% for BT9, 34.4-35.4%
    for BT18 (p90 61.7-64.3%). Waiting on a wide
    band loses to the same band without waiting in
    all 30 cells at Fbar=10 and wins only 5 of 18
    at Fbar=50 with the 1.0x threshold) and are read
    back from
    ``results_t114_largura_extrema_espera.csv``.
    Full analysis in
    ``teses-radicais/T114_largura-extrema-espera.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 114).
    """
    print("\n== Scenario 127 — T114: extreme width, wide band + waiting ==")
    print("Net NAV at Fbar=50 rises to BT18 (6 calls),")
    print("but median max deviation reaches ~35% of NAV;")
    print("waiting on a wide band does not pay.")
    print("Source: sim_t114_largura_extrema_espera.py /")
    print("results_t114_largura_extrema_espera.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T114_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t114_largura_extrema_espera.csv not found — run sim_t114_largura_extrema_espera.py to generate it.")
        return
    wanted = [
        ("T114-GEOM-LIN-F50C10-W10L10BT9", "GEOM NAV LIN Fbar=50 BT9 US$ (extra=beats L1)"),
        ("T114-GEOM-LIN-F50C10-W10L10BT18", "GEOM NAV LIN Fbar=50 BT18 US$ (extra=beats L1)"),
        ("T114-GEOM-LIN-F50C10-W10L10BT18M", "GEOM max deviation LIN Fbar=50 BT18 (extra=p90)"),
        ("T114-GEOM-CONST-F00C00-W10L10BT3M", "GEOM max deviation gross BT3 (extra=p90)"),
        ("T114-GEOM-LIN-F10C10-W10L10BT9", "GEOM NAV LIN Fbar=10 BT9 US$ (extra=beats L1)"),
        ("T114-GEOM-LIN-F10C10-W10L10BT9E1L100T20", "GEOM NAV LIN Fbar=10 BT9+wait US$ (extra=beats)"),
        ("T114-MIN25-QUAD-F50C10-W10L10BT12", "MIN25 NAV QUAD Fbar=50 BT12 US$ (extra=beats L1)"),
        ("T114-MIN25-QUAD-F50C10-W10L10BT12E1L100T20", "MIN25 NAV QUAD Fbar=50 BT12+wait (extra=beats)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t114_largura_extrema_espera.csv: {', '.join(missing)} — re-run sim_t114_largura_extrema_espera.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: candidate stays BT6-BT9 matched to M4 F;")
    print("waiting leaves the candidate design.")
    print("Decide with T26, T36, T90-T113, section-10.")


def print_t115_comparison():
    """Scenario 128 — T115 wide band + deviation cap.

    Numbers come from
    ``sim_t115_banda_teto_desvio.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration shape
    at the same 30-day mean, sigma 3.5%/day:
    BT6/BT9/BT12 with a pre-call deviation cap of
    15/20/25/30% of NAV as an OR trigger, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps. The cap buys the promise back:
    BT9 median maximum carried deviation falls from
    30.6-31.0% of NAV to 19.9% with a 20% cap
    (16-17 calls vs 14), costing US$ 84.33 to
    US$ 252.20 of median NAV at Fbar=10 and
    US$ 214.34 to US$ 521.16 at Fbar=50; BT12D20
    (13 calls, 19.9%) dominates BT6 (21 calls,
    23.2%) on NAV, calls and deviation in all 6
    mode x shape cells at Fbar=50, and caps at or
    above band/0.25 never bind — BT6D25/BT6D30 are
    identical to BT6) and are read back from
    ``results_t115_banda_teto_desvio.csv``.
    Full analysis in
    ``teses-radicais/T115_banda-teto-desvio.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 115).
    """
    print("\n== Scenario 128 — T115: wide band + deviation cap (OR) ==")
    print("A 20% deviation cap cuts BT9 max deviation")
    print("from ~31% to ~20% of NAV for a modest NAV cost;")
    print("BT12D20 dominates BT6 at Fbar=50.")
    print("Source: sim_t115_banda_teto_desvio.py /")
    print("results_t115_banda_teto_desvio.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T115_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t115_banda_teto_desvio.csv not found — run sim_t115_banda_teto_desvio.py to generate it.")
        return
    wanted = [
        ("T115-GEOM-LIN-F50C10-W10L10BT9", "GEOM NAV LIN Fbar=50 BT9 US$ (extra=beats L1)"),
        ("T115-GEOM-LIN-F50C10-W10L10BT9D20", "GEOM NAV LIN Fbar=50 BT9D20 US$ (extra=beats)"),
        ("T115-GEOM-LIN-F50C10-W10L10BT9M", "GEOM max deviation LIN Fbar=50 BT9 (extra=p90)"),
        ("T115-GEOM-LIN-F50C10-W10L10BT9D20M", "GEOM max deviation LIN Fbar=50 BT9D20 (extra=p90)"),
        ("T115-GEOM-LIN-F50C10-W10L10BT12D20", "GEOM NAV LIN Fbar=50 BT12D20 US$ (extra=beats)"),
        ("T115-GEOM-LIN-F50C10-W10L10BT6", "GEOM NAV LIN Fbar=50 BT6 US$ (extra=beats L1)"),
        ("T115-MIN25-QUAD-F10C10-W10L10BT9D20", "MIN25 NAV QUAD Fbar=10 BT9D20 US$ (extra=beats)"),
        ("T115-MIN25-QUAD-F10C10-W10L10BT9", "MIN25 NAV QUAD Fbar=10 BT9 US$ (extra=beats L1)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t115_banda_teto_desvio.csv: {', '.join(missing)} — re-run sim_t115_banda_teto_desvio.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: candidate becomes a (band, cap) pair")
    print("matched to M4 F and the promised deviation.")
    print("Decide with T26, T36, T90-T114, section-10.")

def print_t116_comparison():
    """Scenario 129 — T116 full reset on the cap trigger.

    Numbers come from
    ``sim_t116_reset_teto.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration shape
    at the same 30-day mean, sigma 3.5%/day: the
    T115 (band, cap) pairs with a full reset
    (lambda = 1) only when the deviation cap
    triggers, band-only calls staying partial,
    under LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps. The reset delivers the cap at p90,
    not at the median: maximum carried deviation
    p90 falls to just under the nominal cap in
    every pair (D15 24.8-25.8% -> 14.9% of NAV,
    D20 27.3-28.1% -> 19.8%, D25 30.0-30.9% ->
    24.7%) while the median barely moves at
    D20/D25; calls fall 1-3, turnover rises
    US$ 12.6k-38.0k, median NAV is ambiguous
    (-US$ 859.43 to +US$ 370.67 vs the partial
    pair) and the fraction beating L1 rises in
    all 72 pair x mode x shape x Fbar cells.
    BT12D20R loses to plain BT6 at Fbar=10 in all
    6 cells — the T115 dominance was the partial
    pair's) and are read back from
    ``results_t116_reset_teto.csv``.
    Full analysis in
    ``teses-radicais/T116_reset-total-teto.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 116).
    """
    print("\n== Scenario 129 — T116: full reset on cap trigger ==")
    print("Reset delivers the deviation cap at p90")
    print("(D20: 27.3-28.1% -> 19.8% of NAV), not at")
    print("the median; calls fall, turnover rises,")
    print("fraction beating L1 rises in 72/72 cells.")
    print("Source: sim_t116_reset_teto.py /")
    print("results_t116_reset_teto.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T116_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t116_reset_teto.csv not found — run sim_t116_reset_teto.py to generate it.")
        return
    wanted = [
        ("T116-GEOM-LIN-F50C10-W10L10BT9D20", "GEOM NAV LIN Fbar=50 BT9D20 US$ (extra=beats L1)"),
        ("T116-GEOM-LIN-F50C10-W10L10BT9D20R", "GEOM NAV LIN Fbar=50 BT9D20R US$ (extra=beats)"),
        ("T116-GEOM-LIN-F50C10-W10L10BT9D20M", "GEOM max deviation LIN Fbar=50 BT9D20 (extra=p90)"),
        ("T116-GEOM-LIN-F50C10-W10L10BT9D20RM", "GEOM max deviation LIN Fbar=50 BT9D20R (extra=p90)"),
        ("T116-GEOM-LIN-F50C10-W10L10BT12D20R", "GEOM NAV LIN Fbar=50 BT12D20R US$ (extra=beats)"),
        ("T116-GEOM-LIN-F50C10-W10L10BT12D20", "GEOM NAV LIN Fbar=50 BT12D20 US$ (extra=beats)"),
        ("T116-MIN25-QUAD-F10C10-W10L10BT9D20R", "MIN25 NAV QUAD Fbar=10 BT9D20R US$ (extra=beats)"),
        ("T116-MIN25-QUAD-F10C10-W10L10BT9D20", "MIN25 NAV QUAD Fbar=10 BT9D20 US$ (extra=beats)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t116_reset_teto.csv: {', '.join(missing)} — re-run sim_t116_reset_teto.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: candidate gains a third axis")
    print("(band, cap, reset?) — reset if the promise")
    print("is p90 deviation, partial if median.")
    print("Decide with T26, T36, T90-T115, section-10.")


def print_t117_comparison():
    """Scenario 130 — T117 reinforced partial reset.

    Numbers come from
    ``sim_t117_reset_parcial_teto.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration shape
    at the same 30-day mean, sigma 3.5%/day: lambda
    floors {0.50; 0.75; 0.90} on the deviation-cap
    trigger in the BT9D15/BT9D20/BT12D20 pairs,
    against the partial pair and the full reset,
    under LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps. The 0.50 floor already delivers the
    cap at p90 (D15 24.2-25.6% -> 15.0-15.2% of NAV
    vs 14.9% for the full reset; D20 26.2-28.1% ->
    19.9% vs 19.8%) with US$ 16.5k-29.5k less
    turnover than the reset; the 0.75 floor ties
    the reset on fraction beating L1 (36/36 cells
    per floor vs the partial pair) with
    US$ 9.5k-21.1k less turnover; median NAV is
    ambiguous for every variant) and are read back
    from ``results_t117_reset_parcial_teto.csv``.
    Full analysis in
    ``teses-radicais/T117_reset-parcial-teto.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 117).
    """
    print("\n== Scenario 130 — T117: reinforced partial reset on cap ==")
    print("Lambda floor 0.50 on the cap already delivers")
    print("the p90 cap (D20: 26.2-28.1% -> 19.9% of NAV,")
    print("reset 19.8%) with far less turnover; floor")
    print("0.75 ties the reset on beating L1 (36/36).")
    print("Source: sim_t117_reset_parcial_teto.py /")
    print("results_t117_reset_parcial_teto.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T117_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t117_reset_parcial_teto.csv not found — run sim_t117_reset_parcial_teto.py to generate it.")
        return
    wanted = [
        ("T117-GEOM-LIN-F50C10-W10L10BT9D20", "GEOM NAV LIN Fbar=50 BT9D20 US$ (extra=beats L1)"),
        ("T117-GEOM-LIN-F50C10-W10L10BT9D20Q50", "GEOM NAV LIN Fbar=50 BT9D20Q50 US$ (extra=beats)"),
        ("T117-GEOM-LIN-F50C10-W10L10BT9D20Q75", "GEOM NAV LIN Fbar=50 BT9D20Q75 US$ (extra=beats)"),
        ("T117-GEOM-LIN-F50C10-W10L10BT9D20R", "GEOM NAV LIN Fbar=50 BT9D20R US$ (extra=beats)"),
        ("T117-GEOM-LIN-F50C10-W10L10BT9D20M", "GEOM max deviation LIN Fbar=50 BT9D20 (extra=p90)"),
        ("T117-GEOM-LIN-F50C10-W10L10BT9D20Q50M", "GEOM max deviation LIN Fbar=50 BT9D20Q50 (extra=p90)"),
        ("T117-GEOM-LIN-F50C10-W10L10BT9D20RM", "GEOM max deviation LIN Fbar=50 BT9D20R (extra=p90)"),
        ("T117-MIN25-QUAD-F10C10-W10L10BT9D20Q75", "MIN25 NAV QUAD Fbar=10 BT9D20Q75 US$ (extra=beats)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t117_reset_parcial_teto.csv: {', '.join(missing)} — re-run sim_t117_reset_parcial_teto.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: third axis is dose (band, cap, lambda")
    print("floor) — Q50 for p90 at least turnover,")
    print("Q75 as compromise, reset only for zero")
    print("post-decision deviation. Decide with T26,")
    print("T36, T90-T116, section-10.")


def print_t118_comparison():
    """Scenario 131 — T118 low/adaptive lambda floor.

    Numbers come from
    ``sim_t118_piso_baixo_adaptativo.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration shape
    at the same 30-day mean, sigma 3.5%/day: fixed
    floors Q25/Q35 against the Q50 anchor and
    adaptive floors A50/A75 sized to leave the
    post-decision deviation at 50%/75% of the
    nominal cap, in the BT9D15/BT9D20/BT12D20 pairs,
    under LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps. Q25 is exactly the partial pair (the
    ramp minimum is already 0.25); Q35 does not
    deliver the p90 cap (D20 21.9-22.9% of NAV vs
    19.9% for Q50); adaptive A75 delivers the same
    p90 as Q50 with US$ 2.3k-4.4k less turnover at
    ~1 point of fraction beating L1, and A50 beats
    Q50 on that fraction in 34 of 36 cells; median
    NAV is ambiguous) and are read back from
    ``results_t118_piso_baixo_adaptativo.csv``.
    Full analysis in
    ``teses-radicais/T118_piso-baixo-adaptativo.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 118).
    """
    print("\n== Scenario 131 — T118: low and adaptive lambda floor on cap ==")
    print("Q25 never binds (ramp minimum is 0.25);")
    print("Q35 misses the p90 cap, adaptive A75")
    print("delivers it with less turnover than Q50.")
    print("Source: sim_t118_piso_baixo_adaptativo.py /")
    print("results_t118_piso_baixo_adaptativo.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T118_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t118_piso_baixo_adaptativo.csv not found — run sim_t118_piso_baixo_adaptativo.py to generate it.")
        return
    wanted = [
        ("T118-GEOM-LIN-F50C10-W10L10BT9D20", "GEOM NAV LIN Fbar=50 BT9D20 US$ (extra=beats L1)"),
        ("T118-GEOM-LIN-F50C10-W10L10BT9D20Q35", "GEOM NAV LIN Fbar=50 BT9D20Q35 US$ (extra=beats)"),
        ("T118-GEOM-LIN-F50C10-W10L10BT9D20Q50", "GEOM NAV LIN Fbar=50 BT9D20Q50 US$ (extra=beats)"),
        ("T118-GEOM-LIN-F50C10-W10L10BT9D20A75", "GEOM NAV LIN Fbar=50 BT9D20A75 US$ (extra=beats)"),
        ("T118-GEOM-LIN-F50C10-W10L10BT9D20A50", "GEOM NAV LIN Fbar=50 BT9D20A50 US$ (extra=beats)"),
        ("T118-GEOM-LIN-F50C10-W10L10BT9D20M", "GEOM max deviation LIN Fbar=50 BT9D20 (extra=p90)"),
        ("T118-GEOM-LIN-F50C10-W10L10BT9D20Q35M", "GEOM max deviation LIN Fbar=50 BT9D20Q35 (extra=p90)"),
        ("T118-GEOM-LIN-F50C10-W10L10BT9D20A75M", "GEOM max deviation LIN Fbar=50 BT9D20A75 (extra=p90)"),
        ("T118-MIN25-QUAD-F10C10-W10L10BT9D20A50", "MIN25 NAV QUAD Fbar=10 BT9D20A50 US$ (extra=beats)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t118_piso_baixo_adaptativo.csv: {', '.join(missing)} — re-run sim_t118_piso_baixo_adaptativo.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: dose form matters — fixed floor")
    print("near 0.50, or adaptive A75 for the p90")
    print("promise at least turnover, A50 for")
    print("reliability/tail. Decide with T26, T36,")
    print("T90-T117, section-10.")



def print_t119_comparison():
    """Scenario 132 — T119 fine adaptive residual.

    Numbers come from
    ``sim_t119_residuo_adaptativo_fino.py`` (2,000
    seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: adaptive residuals A60/A85/A90/A100
    against the A50/A75 anchors, the Q50 fixed
    floor and the partial pair, in the
    BT9D15/BT9D20/BT12D20 pairs, under LIN/QUAD
    correlated gas at Fbar US$ 10/50, c = 10 bps.
    A85/A90 still deliver the p90 cap (D15 14.9%,
    D20 19.9% of NAV, same as Q50) with
    US$ 0.7k-3.3k less turnover than A75 at 0-1
    extra call and ~1 point of fraction beating
    L1; A100 leaks the cap (p90 D20 20.1-20.5%)
    because the day's fixed cost pushes the
    residual above it; A60 beats A75 on fraction
    beating L1 in 35 of 36 cells; median NAV is
    ambiguous) and are read back from
    ``results_t119_residuo_adaptativo_fino.csv``.
    Full analysis in
    ``teses-radicais/T119_residuo-adaptativo-fino.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 119).
    """
    print("\n== Scenario 132 — T119: fine adaptive residual on cap ==")
    print("A85/A90 still deliver the p90 cap with")
    print("less turnover than A75; A100 leaks it.")
    print("Source: sim_t119_residuo_adaptativo_fino.py /")
    print("results_t119_residuo_adaptativo_fino.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T119_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t119_residuo_adaptativo_fino.csv not found — run sim_t119_residuo_adaptativo_fino.py to generate it.")
        return
    wanted = [
        ("T119-GEOM-LIN-F50C10-W10L10BT9D20", "GEOM NAV LIN Fbar=50 BT9D20 US$ (extra=beats L1)"),
        ("T119-GEOM-LIN-F50C10-W10L10BT9D20Q50", "GEOM NAV LIN Fbar=50 BT9D20Q50 US$ (extra=beats)"),
        ("T119-GEOM-LIN-F50C10-W10L10BT9D20A60", "GEOM NAV LIN Fbar=50 BT9D20A60 US$ (extra=beats)"),
        ("T119-GEOM-LIN-F50C10-W10L10BT9D20A75", "GEOM NAV LIN Fbar=50 BT9D20A75 US$ (extra=beats)"),
        ("T119-GEOM-LIN-F50C10-W10L10BT9D20A90", "GEOM NAV LIN Fbar=50 BT9D20A90 US$ (extra=beats)"),
        ("T119-GEOM-LIN-F50C10-W10L10BT9D20A100", "GEOM NAV LIN Fbar=50 BT9D20A100 US$ (extra=beats)"),
        ("T119-GEOM-LIN-F50C10-W10L10BT9D20A90M", "GEOM max deviation LIN Fbar=50 BT9D20A90 (extra=p90)"),
        ("T119-GEOM-LIN-F50C10-W10L10BT9D20A100M", "GEOM max deviation LIN Fbar=50 BT9D20A100 (extra=p90)"),
        ("T119-MIN25-QUAD-F10C10-W10L10BT9D20A90", "MIN25 NAV QUAD Fbar=10 BT9D20A90 US$ (extra=beats)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t119_residuo_adaptativo_fino.csv: {', '.join(missing)} — re-run sim_t119_residuo_adaptativo_fino.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: residual 50-90% of cap delivers the")
    print("same p90 — A85/A90 for least turnover,")
    print("A60/A50 for reliability, A100 leaks.")
    print("Decide with T26, T36, T90-T118, section-10.")


def print_t120_comparison():
    """Scenario 133 — T120 reinforcement also on band.

    Numbers come from
    ``sim_t120_reforco_banda.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration
    shape at the same 30-day mean, sigma 3.5%/day:
    fixed lambda floors Q50B/Q75B/Q90B applied on
    every call, band or cap, against the Q50
    cap-only floor, the A75/A90 cap-only adaptive
    anchors and the partial pair, in the
    BT9D15/BT9D20/BT12D20 pairs, under LIN/QUAD
    correlated gas at Fbar US$ 10/50, c = 10 bps.
    Q50B is near-redundant (fraction beating L1
    and median turnover identical to Q50 in all
    36 cells, median NAV -US$ 47 to US$ 0: a band
    floor q only bites outside the cap when
    band/q < cap); Q75B/Q90B buy fraction beating
    L1 in 36 of 36 cells against A75 and lower
    mean deviation, at US$ 8.2k-25.6k more
    turnover, with ambiguous median NAV; the p90
    cap does not move) and are read back from
    ``results_t120_reforco_banda.csv``.
    Full analysis in
    ``teses-radicais/T120_reforco-na-banda.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 120).
    """
    print("\n== Scenario 133 — T120: reinforcement also on band ==")
    print("Q50B is near-redundant vs Q50; Q75B/Q90B")
    print("buy reliability with turnover, p90 unmoved.")
    print("Source: sim_t120_reforco_banda.py /")
    print("results_t120_reforco_banda.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T120_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t120_reforco_banda.csv not found — run sim_t120_reforco_banda.py to generate it.")
        return
    wanted = [
        ("T120-GEOM-LIN-F50C10-W10L10BT9D20", "GEOM NAV LIN Fbar=50 BT9D20 US$ (extra=beats L1)"),
        ("T120-GEOM-LIN-F50C10-W10L10BT9D20Q50", "GEOM NAV LIN Fbar=50 BT9D20Q50 US$ (extra=beats)"),
        ("T120-GEOM-LIN-F50C10-W10L10BT9D20Q50B", "GEOM NAV LIN Fbar=50 BT9D20Q50B US$ (extra=beats)"),
        ("T120-GEOM-LIN-F50C10-W10L10BT9D20Q75B", "GEOM NAV LIN Fbar=50 BT9D20Q75B US$ (extra=beats)"),
        ("T120-GEOM-LIN-F50C10-W10L10BT9D20Q90B", "GEOM NAV LIN Fbar=50 BT9D20Q90B US$ (extra=beats)"),
        ("T120-GEOM-LIN-F50C10-W10L10BT9D20A75", "GEOM NAV LIN Fbar=50 BT9D20A75 US$ (extra=beats)"),
        ("T120-GEOM-LIN-F50C10-W10L10BT9D20Q75BT", "GEOM turnover LIN Fbar=50 BT9D20Q75B US$ (extra=capture)"),
        ("T120-GEOM-LIN-F50C10-W10L10BT9D20A75T", "GEOM turnover LIN Fbar=50 BT9D20A75 US$ (extra=capture)"),
        ("T120-MIN25-QUAD-F10C10-W10L10BT9D20Q75B", "MIN25 NAV QUAD Fbar=10 BT9D20Q75B US$ (extra=beats)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t120_reforco_banda.csv: {', '.join(missing)} — re-run sim_t120_reforco_banda.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: band floor only exists above")
    print("q = band/cap — Q50B ~ Q50, Q75B buys")
    print("reliability, not the p90 promise.")
    print("Decide with T26, T36, T90-T119, section-10.")


def print_t121_comparison():
    """Scenario 134 — T121 band width with reinforcement.

    Numbers come from
    ``sim_t121_largura_reforco.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration
    shape at the same 30-day mean, sigma 3.5%/day:
    pairs BT6D20, BT9D20, BT15D20 and BT18D20,
    each partial, Q50/A75 cap-only and Q75B/Q90B
    every-call floors, under LIN/QUAD correlated
    gas at Fbar US$ 10/50, c = 10 bps. The p90
    cap holds at 19.8-19.9% of NAV at every width
    with cap reinforcement; width trades calls
    and turnover against mean deviation and
    fraction beating L1, and the NAV-median
    ranking inverts with Fbar -- BT15D20A75 loses
    to BT9D20A75 at Fbar=10 in 6 of 6 cells and
    wins at Fbar=50 in 6 of 6. Q75B beats A75 on
    fraction beating L1 in 48 of 48 cells but
    does not rescue wide-band reliability) and
    are read back from
    ``results_t121_largura_reforco.csv``.
    Full analysis in
    ``teses-radicais/T121_largura-com-reforco.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 121).
    """
    print("\n== Scenario 134 — T121: band width with reinforcement ==")
    print("p90 cap holds at every width; width trades")
    print("calls/turnover vs mean deviation, Fbar picks.")
    print("Source: sim_t121_largura_reforco.py /")
    print("results_t121_largura_reforco.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T121_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t121_largura_reforco.csv not found — run sim_t121_largura_reforco.py to generate it.")
        return
    wanted = [
        ("T121-GEOM-LIN-F50C10-W10L10BT6D20A75", "GEOM NAV LIN Fbar=50 BT6D20A75 US$ (extra=beats L1)"),
        ("T121-GEOM-LIN-F50C10-W10L10BT9D20A75", "GEOM NAV LIN Fbar=50 BT9D20A75 US$ (extra=beats)"),
        ("T121-GEOM-LIN-F50C10-W10L10BT15D20A75", "GEOM NAV LIN Fbar=50 BT15D20A75 US$ (extra=beats)"),
        ("T121-GEOM-LIN-F50C10-W10L10BT15D20Q75B", "GEOM NAV LIN Fbar=50 BT15D20Q75B US$ (extra=beats)"),
        ("T121-GEOM-LIN-F50C10-W10L10BT18D20Q75B", "GEOM NAV LIN Fbar=50 BT18D20Q75B US$ (extra=beats)"),
        ("T121-GEOM-LIN-F50C10-W10L10BT6D20Q75B", "GEOM NAV LIN Fbar=50 BT6D20Q75B US$ (extra=beats)"),
        ("T121-GEOM-LIN-F50C10-W10L10BT15D20A75T", "GEOM turnover LIN Fbar=50 BT15D20A75 US$ (extra=capture)"),
        ("T121-GEOM-LIN-F50C10-W10L10BT9D20A75T", "GEOM turnover LIN Fbar=50 BT9D20A75 US$ (extra=capture)"),
        ("T121-MIN25-QUAD-F10C10-W10L10BT15D20Q75B", "MIN25 NAV QUAD Fbar=10 BT15D20Q75B US$ (extra=beats)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t121_largura_reforco.csv: {', '.join(missing)} — re-run sim_t121_largura_reforco.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: reinforcement delivers the p90 at")
    print("any width, not wide-band reliability —")
    print("the real keeper F (M4) picks the width.")
    print("Decide with T26, T36, T90-T120, section-10.")

def print_t122_comparison():
    """Scenario 135 — T122 cap != 20% at extreme widths.

    Numbers come from
    ``sim_t122_teto_extremos.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration
    shape at the same 30-day mean, sigma 3.5%/day:
    pairs BT6D15, BT6D25, BT9D20, BT15D15,
    BT15D25 and BT18D25, each partial, A75
    cap-only and Q75B every-call floor, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps. The p90 maximum deviation follows
    the cap (14.9-15.0% of NAV at D15, 19.8-19.9%
    at BT9D20, 23.7-24.8% at D25 with A75); a
    tight cap does not rescue the wide band
    (BT15D15A75 loses to BT9D20A75 on median NAV
    in 11 of 12 cells and on fraction beating L1
    in all) and a loose cap on a wide band only
    wins median NAV at Fbar=50, paying a weaker
    promise) and are read back from
    ``results_t122_teto_extremos.csv``.
    Full analysis in
    ``teses-radicais/T122_teto-extremos.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 122).
    """
    print("\n== Scenario 135 — T122: cap != 20% at extreme widths ==")
    print("p90 follows the cap; tight cap does not")
    print("rescue the wide band, loose cap pays promise.")
    print("Source: sim_t122_teto_extremos.py /")
    print("results_t122_teto_extremos.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T122_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t122_teto_extremos.csv not found — run sim_t122_teto_extremos.py to generate it.")
        return
    wanted = [
        ("T122-GEOM-LIN-F50C10-W10L10BT9D20A75", "GEOM NAV LIN Fbar=50 BT9D20A75 US$ (extra=beats L1)"),
        ("T122-GEOM-LIN-F50C10-W10L10BT15D15A75", "GEOM NAV LIN Fbar=50 BT15D15A75 US$ (extra=beats)"),
        ("T122-GEOM-LIN-F50C10-W10L10BT15D25A75", "GEOM NAV LIN Fbar=50 BT15D25A75 US$ (extra=beats)"),
        ("T122-GEOM-LIN-F50C10-W10L10BT18D25A75", "GEOM NAV LIN Fbar=50 BT18D25A75 US$ (extra=beats)"),
        ("T122-GEOM-LIN-F50C10-W10L10BT6D15A75", "GEOM NAV LIN Fbar=50 BT6D15A75 US$ (extra=beats)"),
        ("T122-GEOM-LIN-F50C10-W10L10BT6D25A75", "GEOM NAV LIN Fbar=50 BT6D25A75 US$ (extra=beats)"),
        ("T122-GEOM-LIN-F50C10-W10L10BT15D15A75M", "GEOM maxdev LIN Fbar=50 BT15D15A75 (extra=p90)"),
        ("T122-GEOM-LIN-F50C10-W10L10BT18D25A75M", "GEOM maxdev LIN Fbar=50 BT18D25A75 (extra=p90)"),
        ("T122-MIN25-QUAD-F10C10-W10L10BT6D15Q75B", "MIN25 NAV QUAD Fbar=10 BT6D15Q75B US$ (extra=beats)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t122_teto_extremos.csv: {', '.join(missing)} — re-run sim_t122_teto_extremos.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: cap sets the p90 promise, width sets")
    print("calls/mean deviation, dose buys reliability")
    print("— no extreme pair dominates BT9D20A75.")
    print("Decide with T26, T36, T90-T121, section-10.")

def print_t123_comparison():
    """Scenario 136 — T123 adaptive residual on band.

    Numbers come from
    ``sim_t123_residuo_banda.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration
    shape at the same 30-day mean, sigma 3.5%/day:
    pairs BT6D20, BT9D20 and BT15D20, each
    partial, A75 cap-only, Q75B every-call floor
    and A50B/A75B/A100B adaptive residual target
    of 50%/75%/100% of the band on every call,
    under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps. At BT9 the A75B ties
    the Q75B on median NAV (-US$ 132 to +US$ 121,
    wins 7 of 12 cells) with US$ 0.4-1.6k less
    turnover and slightly worse fraction beating
    L1; A50B buys reliability and loses median
    NAV in all 12 cells; BT15D20A100B is exactly
    the A75) and are read back from
    ``results_t123_residuo_banda.csv``.
    Full analysis in
    ``teses-radicais/T123_residuo-na-banda.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 123).
    """
    print("\n== Scenario 136 — T123: adaptive residual also on band ==")
    print("A75B ties Q75B at BT9 with less turnover;")
    print("dose form matters less than dose size.")
    print("Source: sim_t123_residuo_banda.py /")
    print("results_t123_residuo_banda.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T123_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t123_residuo_banda.csv not found — run sim_t123_residuo_banda.py to generate it.")
        return
    wanted = [
        ("T123-GEOM-LIN-F50C10-W10L10BT9D20A75", "GEOM NAV LIN Fbar=50 BT9D20A75 US$ (extra=beats L1)"),
        ("T123-GEOM-LIN-F50C10-W10L10BT9D20Q75B", "GEOM NAV LIN Fbar=50 BT9D20Q75B US$ (extra=beats)"),
        ("T123-GEOM-LIN-F50C10-W10L10BT9D20A75B", "GEOM NAV LIN Fbar=50 BT9D20A75B US$ (extra=beats)"),
        ("T123-GEOM-LIN-F50C10-W10L10BT9D20A50B", "GEOM NAV LIN Fbar=50 BT9D20A50B US$ (extra=beats)"),
        ("T123-GEOM-LIN-F50C10-W10L10BT9D20A100B", "GEOM NAV LIN Fbar=50 BT9D20A100B US$ (extra=beats)"),
        ("T123-GEOM-LIN-F50C10-W10L10BT15D20A75B", "GEOM NAV LIN Fbar=50 BT15D20A75B US$ (extra=beats)"),
        ("T123-GEOM-LIN-F50C10-W10L10BT9D20A75BM", "GEOM maxdev LIN Fbar=50 BT9D20A75B (extra=p90)"),
        ("T123-MIN25-QUAD-F10C10-W10L10BT6D20A75B", "MIN25 NAV QUAD Fbar=10 BT6D20A75B US$ (extra=beats)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t123_residuo_banda.csv: {', '.join(missing)} — re-run sim_t123_residuo_banda.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: fixed floor and adaptive residual")
    print("tie at BT9 — pick by declared promise")
    print("(residual <= 6.75% of NAV vs lambda).")
    print("Decide with T26, T36, T90-T122, section-10.")


def print_t124_comparison():
    """Scenario 137 — T124 absolute residual target.

    Numbers come from
    ``sim_t124_residuo_absoluto.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration
    shape at the same 30-day mean, sigma 3.5%/day:
    pairs BT6D20, BT9D20 and BT15D20, each
    partial, A75 cap-only, Q75B every-call floor,
    A75B band-fraction residual and U45/U675/U90
    absolute residual target of 4.5%/6.75%/9.0% of
    NAV on every call, under LIN/QUAD correlated
    gas at Fbar US$ 10/50, c = 10 bps. Identities
    exact: BT6D20U45 = BT6D20A75B and BT9D20U675
    = BT9D20A75B. At BT15 the U675 rescues the
    dose (beats A75B on fraction beating L1 in
    11 of 12 cells) but not the band (still loses
    to BT9D20U675 in all 12); at BT6 the U675
    cheapens the overdose (median NAV wins 11 of
    12 vs A75B, US$ 2.1-3.0k less turnover) and
    are read back from
    ``results_t124_residuo_absoluto.csv``.
    Full analysis in
    ``teses-radicais/T124_residuo-absoluto.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 124).
    """
    print("\n== Scenario 137 — T124: absolute residual target ==")
    print("Absolute target rescues the BT15 dose and")
    print("cheapens BT6; trigger frequency still rules.")
    print("Source: sim_t124_residuo_absoluto.py /")
    print("results_t124_residuo_absoluto.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T124_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t124_residuo_absoluto.csv not found — run sim_t124_residuo_absoluto.py to generate it.")
        return
    wanted = [
        ("T124-GEOM-LIN-F50C10-W10L10BT9D20A75B", "GEOM NAV LIN Fbar=50 BT9D20A75B US$ (extra=beats L1)"),
        ("T124-GEOM-LIN-F50C10-W10L10BT9D20U675", "GEOM NAV LIN Fbar=50 BT9D20U675 US$ (extra=beats)"),
        ("T124-GEOM-LIN-F50C10-W10L10BT15D20A75B", "GEOM NAV LIN Fbar=50 BT15D20A75B US$ (extra=beats)"),
        ("T124-GEOM-LIN-F50C10-W10L10BT15D20U675", "GEOM NAV LIN Fbar=50 BT15D20U675 US$ (extra=beats)"),
        ("T124-GEOM-LIN-F50C10-W10L10BT6D20A75B", "GEOM NAV LIN Fbar=50 BT6D20A75B US$ (extra=beats)"),
        ("T124-GEOM-LIN-F50C10-W10L10BT6D20U675", "GEOM NAV LIN Fbar=50 BT6D20U675 US$ (extra=beats)"),
        ("T124-GEOM-LIN-F50C10-W10L10BT15D20U675M", "GEOM maxdev LIN Fbar=50 BT15D20U675 (extra=p90)"),
        ("T124-MIN25-QUAD-F10C10-W10L10BT15D20U45", "MIN25 NAV QUAD Fbar=10 BT15D20U45 US$ (extra=beats)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t124_residuo_absoluto.csv: {', '.join(missing)} — re-run sim_t124_residuo_absoluto.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: declare the promise in % of NAV")
    print("(residual <= 6.75%), not % of band.")
    print("Decide with T26, T36, T90-T123, section-10.")


def print_t125_comparison():
    """Scenario 138 — T125 absolute target on cap only.

    Numbers come from
    ``sim_t125_residuo_absoluto_teto.py`` (2,000
    seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT6D20, BT9D20 and BT15D20,
    each partial, A75 cap-only, U675 every-call
    absolute target, UT675/UT45 absolute target of
    6.75%/4.5% of NAV on cap calls only and
    U90T45 tiered 9.0% band / 4.5% cap, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps. The dose only matters on the cap:
    UT675 is exactly U675 at BT15 (all 15 cells)
    and within US$ 16.20 of median NAV at BT9;
    the tiered U90T45 collapses onto UT45 (exact
    at BT9/BT15); UT45 beats U675 on fraction
    beating L1 in 10-11 of 12 cells per width)
    and are read back from
    ``results_t125_residuo_absoluto_teto.csv``.
    Full analysis in
    ``teses-radicais/T125_residuo-absoluto-no-teto.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 125).
    """
    print("\n== Scenario 138 — T125: absolute target on cap only ==")
    print("Dose only matters on the cap: UT675 = U675")
    print("at BT15, tiered U90T45 collapses onto UT45.")
    print("Source: sim_t125_residuo_absoluto_teto.py /")
    print("results_t125_residuo_absoluto_teto.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T125_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t125_residuo_absoluto_teto.csv not found — run sim_t125_residuo_absoluto_teto.py to generate it.")
        return
    wanted = [
        ("T125-GEOM-LIN-F50C10-W10L10BT9D20U675", "GEOM NAV LIN Fbar=50 BT9D20U675 US$ (extra=beats L1)"),
        ("T125-GEOM-LIN-F50C10-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 BT9D20UT675 US$ (extra=beats)"),
        ("T125-GEOM-LIN-F50C10-W10L10BT9D20UT45", "GEOM NAV LIN Fbar=50 BT9D20UT45 US$ (extra=beats)"),
        ("T125-GEOM-LIN-F50C10-W10L10BT15D20U675", "GEOM NAV LIN Fbar=50 BT15D20U675 US$ (extra=beats)"),
        ("T125-GEOM-LIN-F50C10-W10L10BT15D20UT675", "GEOM NAV LIN Fbar=50 BT15D20UT675 US$ (extra=beats)"),
        ("T125-GEOM-LIN-F50C10-W10L10BT15D20U90T45", "GEOM NAV LIN Fbar=50 BT15D20U90T45 US$ (extra=beats)"),
        ("T125-GEOM-LIN-F50C10-W10L10BT6D20UT675", "GEOM NAV LIN Fbar=50 BT6D20UT675 US$ (extra=beats)"),
        ("T125-MIN25-QUAD-F10C10-W10L10BT9D20UT45M", "MIN25 maxdev QUAD Fbar=10 BT9D20UT45 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t125_residuo_absoluto_teto.csv: {', '.join(missing)} — re-run sim_t125_residuo_absoluto_teto.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: declare the promise on the cap only")
    print("(residual <= 6.75% or 4.5% of NAV there).")
    print("Decide with T26, T36, T90-T124, section-10.")


def print_t126_comparison():
    """Scenario 139 — T126 cap != 20% with absolute target.

    Numbers come from
    ``sim_t126_teto_alvo_absoluto.py`` (2,000
    seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor),
    BT9D25, BT6D15 and BT15D25, each partial, A75
    cap-only and UT675/UT45 absolute target of
    6.75%/4.5% of NAV on cap calls only, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps. The cap sets the promise ceiling
    (max-deviation p90 14.9%/19.8%/24.6-24.7% of
    NAV at D15/D20/D25) and the dose sets
    reliability: BT9D15UT675 wins fraction beating
    L1 in all 12 cells vs the anchor but loses
    median NAV in all 12; BT9D25 loses fraction
    in all 12 and UT45 does not rescue it) and are
    read back from
    ``results_t126_teto_alvo_absoluto.csv``.
    Full analysis in
    ``teses-radicais/T126_teto-alvo-absoluto.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 126).
    """
    print("\n== Scenario 139 — T126: cap != 20% with absolute target ==")
    print("Cap sets the ceiling (p90 follows the cap);")
    print("dose sets reliability, it does not rescue D25.")
    print("Source: sim_t126_teto_alvo_absoluto.py /")
    print("results_t126_teto_alvo_absoluto.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T126_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t126_teto_alvo_absoluto.csv not found — run sim_t126_teto_alvo_absoluto.py to generate it.")
        return
    wanted = [
        ("T126-GEOM-LIN-F50C10-W10L10BT9D15UT675", "GEOM NAV LIN Fbar=50 BT9D15UT675 US$ (extra=beats L1)"),
        ("T126-GEOM-LIN-F50C10-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 BT9D20UT675 US$ (extra=beats)"),
        ("T126-GEOM-LIN-F50C10-W10L10BT9D25UT675", "GEOM NAV LIN Fbar=50 BT9D25UT675 US$ (extra=beats)"),
        ("T126-GEOM-LIN-F50C10-W10L10BT9D25UT45", "GEOM NAV LIN Fbar=50 BT9D25UT45 US$ (extra=beats)"),
        ("T126-GEOM-LIN-F50C10-W10L10BT6D15UT675", "GEOM NAV LIN Fbar=50 BT6D15UT675 US$ (extra=beats)"),
        ("T126-GEOM-LIN-F50C10-W10L10BT15D25UT45", "GEOM NAV LIN Fbar=50 BT15D25UT45 US$ (extra=beats)"),
        ("T126-MIN25-QUAD-F10C10-W10L10BT9D15UT675M", "MIN25 maxdev QUAD Fbar=10 BT9D15UT675 (extra=p90)"),
        ("T126-MIN25-QUAD-F10C10-W10L10BT9D25UT675M", "MIN25 maxdev QUAD Fbar=10 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t126_teto_alvo_absoluto.csv: {', '.join(missing)} — re-run sim_t126_teto_alvo_absoluto.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: declare both promise numbers (cap =")
    print("worst deviation; absolute target = reliability).")
    print("Decide with T26, T36, T90-T125, section-10.")


def print_t127_comparison():
    """Scenario 140 — T127 proportional cost c off 10 bps.

    Numbers come from
    ``sim_t127_custo_proporcional.py`` (2,000
    seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor),
    BT9D25, BT6D15 and BT15D25 partial and UT675,
    UT45 on BT9D20/BT9D25 and A75 on BT9D20, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c in {5, 10, 20, 40} bps. No cap/dose ranking
    flips between 5 and 40 bps: D15 wins fraction
    beating L1 and loses median NAV at every c,
    D25 loses fraction at every c even with UT45,
    and the max-deviation p90 is flat in c; c only
    moves band vs daily L1) and are read back from
    ``results_t127_custo_proporcional.csv``.
    Full analysis in
    ``teses-radicais/T127_custo-proporcional.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 127).
    """
    print("\n== Scenario 140 — T127: proportional cost c off 10 bps ==")
    print("No cap/dose ranking flips from 5 to 40 bps;")
    print("c moves band vs daily L1, not cap vs dose.")
    print("Source: sim_t127_custo_proporcional.py /")
    print("results_t127_custo_proporcional.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T127_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t127_custo_proporcional.csv not found — run sim_t127_custo_proporcional.py to generate it.")
        return
    wanted = [
        ("T127-GEOM-LIN-F50C05-W10L10BT9D15UT675", "GEOM NAV LIN Fbar=50 c=5 BT9D15UT675 US$ (extra=beats L1)"),
        ("T127-GEOM-LIN-F50C05-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 c=5 BT9D20UT675 US$ (extra=beats)"),
        ("T127-GEOM-LIN-F50C40-W10L10BT9D15UT675", "GEOM NAV LIN Fbar=50 c=40 BT9D15UT675 US$ (extra=beats)"),
        ("T127-GEOM-LIN-F50C40-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 c=40 BT9D20UT675 US$ (extra=beats)"),
        ("T127-GEOM-LIN-F50C40-W10L10BT9D25UT45", "GEOM NAV LIN Fbar=50 c=40 BT9D25UT45 US$ (extra=beats)"),
        ("T127-GEOM-LIN-F50C40-W10L10BT9D20UT45", "GEOM NAV LIN Fbar=50 c=40 BT9D20UT45 US$ (extra=beats)"),
        ("T127-MIN25-QUAD-F10C40-W10L10BT9D15UT675M", "MIN25 maxdev QUAD Fbar=10 c=40 BT9D15UT675 (extra=p90)"),
        ("T127-MIN25-QUAD-F10C40-W10L10BT9D25UT675M", "MIN25 maxdev QUAD Fbar=10 c=40 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t127_custo_proporcional.csv: {', '.join(missing)} — re-run sim_t127_custo_proporcional.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: pick cap/dose without waiting for the")
    print("venue c quote; c prices band vs daily.")
    print("Decide with T26, T36, T90-T126, section-10.")


def print_t128_comparison():
    """Scenario 141 — T128 superlinear impact in trade size.

    Numbers come from
    ``sim_t128_impacto_superlinear.py`` (2,000
    seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor),
    BT9D25, BT6D15 and BT15D25 partial and UT675,
    UT45 on BT9D20/BT9D25 and A75 on BT9D20, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps linear plus quadratic impact
    gamma*trade^2/NAV, gamma in {0, 0.01, 0.04,
    0.08}. The cap ranking does not flip and the
    tight cap improves with gamma, but strong dose
    erodes: UT45 wins fraction beating L1 in 8/12
    cells at gamma=0 and only 2/12 at gamma=0.08)
    and are read back from
    ``results_t128_impacto_superlinear.csv``.
    Full analysis in
    ``teses-radicais/T128_impacto-superlinear.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 128).
    """
    print("\n== Scenario 141 — T128: superlinear impact in trade size ==")
    print("Cap ranking holds; strong dose (UT45) erodes")
    print("as quadratic impact gamma grows.")
    print("Source: sim_t128_impacto_superlinear.py /")
    print("results_t128_impacto_superlinear.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T128_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t128_impacto_superlinear.csv not found — run sim_t128_impacto_superlinear.py to generate it.")
        return
    wanted = [
        ("T128-GEOM-LIN-F50G00-W10L10BT9D15UT675", "GEOM NAV LIN Fbar=50 g=0 BT9D15UT675 US$ (extra=beats L1)"),
        ("T128-GEOM-LIN-F50G00-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 g=0 BT9D20UT675 US$ (extra=beats)"),
        ("T128-GEOM-LIN-F50G08-W10L10BT9D15UT675", "GEOM NAV LIN Fbar=50 g=.08 BT9D15UT675 US$ (extra=beats)"),
        ("T128-GEOM-LIN-F50G08-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 g=.08 BT9D20UT675 US$ (extra=beats)"),
        ("T128-GEOM-LIN-F50G08-W10L10BT9D25UT45", "GEOM NAV LIN Fbar=50 g=.08 BT9D25UT45 US$ (extra=beats)"),
        ("T128-GEOM-LIN-F50G08-W10L10BT9D20UT45", "GEOM NAV LIN Fbar=50 g=.08 BT9D20UT45 US$ (extra=beats)"),
        ("T128-MIN25-QUAD-F10G08-W10L10BT9D15UT675M", "MIN25 maxdev QUAD Fbar=10 g=.08 BT9D15UT675 (extra=p90)"),
        ("T128-MIN25-QUAD-F10G08-W10L10BT9D25UT675M", "MIN25 maxdev QUAD Fbar=10 g=.08 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t128_impacto_superlinear.csv: {', '.join(missing)} — re-run sim_t128_impacto_superlinear.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: UT45 only under weak impact; UT675")
    print("under strong impact. Cap by declared promise.")
    print("Decide with T26, T36, T90-T127, section-10.")


def print_t129_comparison():
    """Scenario 142 — T129 slicing/TWAP inside the call.

    Numbers come from
    ``sim_t129_fracionamento_twap.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration shape
    at the same 30-day mean, sigma 3.5%/day: pairs
    BT9D15, BT9D20 (anchor) and BT9D25 UT675, UT45
    on BT9D20/BT9D25 and A75 on BT9D20, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps linear plus quadratic impact
    gamma*trade^2/NAV, gamma in {0.01, 0.04, 0.08},
    each call's trade sliced into n in {1, 2, 4, 8}
    equal slices, cutting the quadratic term by n;
    breakeven s* per extra slice derived per cell).
    Slicing rescues strong dose: at gamma=0.08 UT45
    wins fraction beating L1 in 1/12 cells at n=1
    and 10/12 at n=8, and the anchor's breakeven is
    about US$ 36 per extra slice at n=4 versus
    US$ 8.40 for daily L1) and are read back from
    ``results_t129_fracionamento_twap.csv``. Full
    analysis in ``teses-radicais/T129_fracionamento-twap.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 129).
    """
    print("\n== Scenario 142 — T129: slicing/TWAP inside the call ==")
    print("Slicing rescues strong dose (UT45); breakeven")
    print("per extra slice is high on the band, low daily.")
    print("Source: sim_t129_fracionamento_twap.py /")
    print("results_t129_fracionamento_twap.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T129_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t129_fracionamento_twap.csv not found — run sim_t129_fracionamento_twap.py to generate it.")
        return
    wanted = [
        ("T129-GEOM-LIN-F50G08N1-W10L10BT9D20UT45", "GEOM NAV LIN Fbar=50 g=.08 n=1 BT9D20UT45 US$ (extra=beats L1)"),
        ("T129-GEOM-LIN-F50G08N8-W10L10BT9D20UT45", "GEOM NAV LIN Fbar=50 g=.08 n=8 BT9D20UT45 US$ (extra=beats)"),
        ("T129-GEOM-LIN-F50G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 g=.08 n=1 BT9D20UT675 US$ (extra=beats)"),
        ("T129-GEOM-LIN-F50G08N8-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 g=.08 n=8 BT9D20UT675 US$ (extra=beats)"),
        ("T129-GEOM-LIN-F50G08N4-W10L10BT9D20UT45BE", "GEOM breakeven s*/slice LIN Fbar=50 g=.08 n=4 UT45 US$ (extra=NAV saved)"),
        ("T129-GEOM-LIN-F50G08N4-L1BE", "GEOM breakeven s*/slice LIN Fbar=50 g=.08 n=4 L1 US$ (extra=NAV saved)"),
        ("T129-MIN25-QUAD-F10G08N8-W10L10BT9D15UT675M", "MIN25 maxdev QUAD Fbar=10 g=.08 n=8 BT9D15UT675 (extra=p90)"),
        ("T129-MIN25-QUAD-F10G08N8-W10L10BT9D25UT675M", "MIN25 maxdev QUAD Fbar=10 g=.08 n=8 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t129_fracionamento_twap.csv: {', '.join(missing)} — re-run sim_t129_fracionamento_twap.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: UT45 with TWAP n>=4 if the extra order")
    print("costs less than s*; else UT675 (T128).")
    print("Decide with T26, T36, T90-T128, section-10.")

def print_t130_comparison():
    """Scenario 143 — T130 permanent vs temporary impact.

    Numbers come from
    ``sim_t130_impacto_permanente.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration shape
    at the same 30-day mean, sigma 3.5%/day: pairs
    BT9D15, BT9D20 (anchor) and BT9D25 UT675, UT45
    on BT9D20/BT9D25 and A75 on BT9D20, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps linear plus quadratic impact
    gamma=0.08 with permanent share p in
    {0, 0.25, 0.50, 0.75, 1} and n in {1, 4, 8}
    slices, effective gamma*(p + (1-p)/n);
    breakeven s* per extra slice derived per cell).
    Slicing savings scale with (1-p): anchor s* at
    n=4 falls US$ 38.26 (p=0) to US$ 19.41 (p=0.5)
    to zero (p=1); and at p=0 with a fresh seed the
    UT45 dose rescue does not replicate (fraction
    4/12 cells at n=4, 6/12 at n=8, vs 9-10/12 in
    T129) -- slicing pays as cost saving for any
    dose, not as a licence for strong dose) and are
    read back from
    ``results_t130_impacto_permanente.csv``. Full
    analysis in ``teses-radicais/T130_impacto-permanente.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 130).
    """
    print("\n== Scenario 143 — T130: permanent vs temporary impact ==")
    print("Slicing savings scale with (1-p); the UT45")
    print("dose rescue is fragile even at p=0.")
    print("Source: sim_t130_impacto_permanente.py /")
    print("results_t130_impacto_permanente.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T130_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t130_impacto_permanente.csv not found — run sim_t130_impacto_permanente.py to generate it.")
        return
    wanted = [
        ("T130-GEOM-LIN-F50G08N1P000-W10L10BT9D20UT45", "GEOM NAV LIN Fbar=50 g=.08 n=1 p=0 UT45 US$ (extra=beats L1)"),
        ("T130-GEOM-LIN-F50G08N8P000-W10L10BT9D20UT45", "GEOM NAV LIN Fbar=50 g=.08 n=8 p=0 UT45 US$ (extra=beats)"),
        ("T130-GEOM-LIN-F50G08N8P050-W10L10BT9D20UT45", "GEOM NAV LIN Fbar=50 g=.08 n=8 p=.5 UT45 US$ (extra=beats)"),
        ("T130-GEOM-LIN-F50G08N8P100-W10L10BT9D20UT45", "GEOM NAV LIN Fbar=50 g=.08 n=8 p=1 UT45 US$ (extra=beats)"),
        ("T130-GEOM-LIN-F50G08N4P000-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice n=4 p=0 anchor US$ (extra=NAV saved)"),
        ("T130-GEOM-LIN-F50G08N4P050-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice n=4 p=.5 anchor US$ (extra=NAV saved)"),
        ("T130-MIN25-QUAD-F10G08N8P050-W10L10BT9D15UT675M", "MIN25 maxdev QUAD Fbar=10 n=8 p=.5 BT9D15UT675 (extra=p90)"),
        ("T130-MIN25-QUAD-F10G08N8P050-W10L10BT9D25UT675M", "MIN25 maxdev QUAD Fbar=10 n=8 p=.5 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t130_impacto_permanente.csv: {', '.join(missing)} — re-run sim_t130_impacto_permanente.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: TWAP budget is s*.(1-p); UT675 with")
    print("slicing, UT45 only with extra evidence.")
    print("Decide with T26, T36, T90-T129, section-10.")

def print_t131_comparison():
    """Scenario 144 — T131 square-root (Almgren) impact.

    Numbers come from
    ``sim_t131_impacto_raiz.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration shape
    at the same 30-day mean, sigma 3.5%/day: pairs
    BT9D15, BT9D20 (anchor) and BT9D25 UT675, UT45
    on BT9D20/BT9D25 and A75 on BT9D20, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps linear plus impact in QUAD
    (gamma*trade^2/NAV) or RAIZ/Almgren
    (kappa*NAV*(|trade|/NAV)^1.5) form matched at a
    10%-of-NAV trade, gamma-equivalent in
    {0.04, 0.08}, n in {1, 4, 8} slices (slicing
    cuts QUAD by n, RAIZ by sqrt(n)); breakeven s*
    per extra slice derived per cell). The anchor's
    typical trade (~13.3% of NAV) sits above the
    match point and L1's (~5.2%) below, so RAIZ
    cheapens the band and widens its median edge
    over daily (US$ 4,467 vs US$ 3,979 at n=1,
    gamma-eq 0.08), while slicing pays about half
    the quadratic budget (anchor s* at n=4
    US$ 20.13 vs US$ 38.12) and are read back from
    ``results_t131_impacto_raiz.csv``. Full
    analysis in ``teses-radicais/T131_impacto-raiz-quadrada.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 131).
    """
    print("\n== Scenario 144 — T131: square-root (Almgren) impact ==")
    print("RAIZ cheapens the band, widens its edge;")
    print("slicing pays ~half the quadratic s*.")
    print("Source: sim_t131_impacto_raiz.py /")
    print("results_t131_impacto_raiz.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T131_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t131_impacto_raiz.csv not found — run sim_t131_impacto_raiz.py to generate it.")
        return
    wanted = [
        ("T131-GEOM-LIN-F50QG08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 QUAD g=.08 n=1 anchor US$ (extra=beats L1)"),
        ("T131-GEOM-LIN-F50RG08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 RAIZ g=.08 n=1 anchor US$ (extra=beats)"),
        ("T131-GEOM-LIN-F50QG08N1-L1", "GEOM NAV LIN Fbar=50 QUAD g=.08 n=1 L1 US$ (extra=beats)"),
        ("T131-GEOM-LIN-F50RG08N1-L1", "GEOM NAV LIN Fbar=50 RAIZ g=.08 n=1 L1 US$ (extra=beats)"),
        ("T131-GEOM-LIN-F50QG08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice QUAD n=4 anchor US$ (extra=NAV saved)"),
        ("T131-GEOM-LIN-F50RG08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice RAIZ n=4 anchor US$ (extra=NAV saved)"),
        ("T131-MIN25-QUAD-F10RG08N4-W10L10BT9D15UT675M", "MIN25 maxdev RAIZ Fbar=10 n=4 BT9D15UT675 (extra=p90)"),
        ("T131-MIN25-QUAD-F10RG08N4-W10L10BT9D25UT675M", "MIN25 maxdev RAIZ Fbar=10 n=4 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t131_impacto_raiz.csv: {', '.join(missing)} — re-run sim_t131_impacto_raiz.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: quote the whole impact curve (M4);")
    print("TWAP s* ~half under Almgren, UT675 stands.")
    print("Decide with T26, T36, T90-T130, section-10.")


def print_t132_comparison():
    """Scenario 145 — T132 square-root impact match point.

    Numbers come from
    ``sim_t132_casamento_raiz.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration shape
    at the same 30-day mean, sigma 3.5%/day: pairs
    BT9D15, BT9D20 (anchor) and BT9D25 UT675, UT45
    on BT9D20/BT9D25 and A75 on BT9D20, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps linear plus impact in QUAD form or
    RAIZ/Almgren matched to the quadratic at a trade
    of m in {5%, 10%, 20%} of NAV (R05/R10/R20,
    kappa = gamma*sqrt(m)), gamma-equivalent 0.08,
    n in {1, 4, 8} slices; breakeven s* per extra
    slice derived per cell). The anchor's median
    edge over daily grows with m (US$ 3,765 QUAD,
    3,860 R05, 4,237 R10, 4,785 R20 at n=1) and the
    TWAP budget scales with sqrt(m) while staying
    below the quadratic (anchor s* at n=4 US$ 12.86/
    18.61/26.02 vs 35.03), and are read back from
    ``results_t132_casamento_raiz.csv``. Full
    analysis in ``teses-radicais/T132_casamento-raiz.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 132).
    """
    print("\n== Scenario 145 — T132: square-root impact match point ==")
    print("Band edge grows with the match point;")
    print("TWAP s* scales with sqrt(m), below QUAD.")
    print("Source: sim_t132_casamento_raiz.py /")
    print("results_t132_casamento_raiz.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T132_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t132_casamento_raiz.csv not found — run sim_t132_casamento_raiz.py to generate it.")
        return
    wanted = [
        ("T132-GEOM-LIN-F50QUADG08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 QUAD n=1 anchor US$ (extra=beats L1)"),
        ("T132-GEOM-LIN-F50R05G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 R05 n=1 anchor US$ (extra=beats)"),
        ("T132-GEOM-LIN-F50R20G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 R20 n=1 anchor US$ (extra=beats)"),
        ("T132-GEOM-LIN-F50R20G08N1-L1", "GEOM NAV LIN Fbar=50 R20 n=1 L1 US$ (extra=beats)"),
        ("T132-GEOM-LIN-F50R05G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice R05 n=4 anchor US$ (extra=NAV saved)"),
        ("T132-GEOM-LIN-F50R20G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice R20 n=4 anchor US$ (extra=NAV saved)"),
        ("T132-MIN25-QUAD-F10R20G08N4-W10L10BT9D15UT675M", "MIN25 maxdev R20 Fbar=10 n=4 BT9D15UT675 (extra=p90)"),
        ("T132-MIN25-QUAD-F10R20G08N4-W10L10BT9D25UT675M", "MIN25 maxdev R20 Fbar=10 n=4 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t132_casamento_raiz.csv: {', '.join(missing)} — re-run sim_t132_casamento_raiz.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: match point does not rescue daily;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T131, section-10.")

def print_t133_comparison():
    """Scenario 146 — T133 impact exponent 3/2 to 2.

    Numbers come from
    ``sim_t133_expoente_impacto.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration shape
    at the same 30-day mean, sigma 3.5%/day: pairs
    BT9D15, BT9D20 (anchor) and BT9D25 UT675, UT45
    on BT9D20/BT9D25 and A75 on BT9D20, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha with alpha in
    {1.5, 1.75, 2.0} (A150/A175/A200) matched to
    the quadratic at a trade of m = 10% of NAV,
    gamma-equivalent 0.08, n in {1, 4, 8} slices;
    breakeven s* per extra slice derived per cell).
    The anchor's median edge over daily narrows as
    alpha rises (US$ 4,574 A150, 4,262 A175, 4,135
    A200 at n=1) but stays wide, while the TWAP
    budget rises with alpha (anchor s* at n=4
    US$ 19.62/30.04/39.82), and are read back from
    ``results_t133_expoente_impacto.csv``. Full
    analysis in ``teses-radicais/T133_expoente-impacto.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 133).
    """
    print("\n== Scenario 146 — T133: impact exponent between 3/2 and 2 ==")
    print("Band edge narrows as alpha rises, stays wide;")
    print("TWAP s* rises with alpha.")
    print("Source: sim_t133_expoente_impacto.py /")
    print("results_t133_expoente_impacto.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T133_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t133_expoente_impacto.csv not found — run sim_t133_expoente_impacto.py to generate it.")
        return
    wanted = [
        ("T133-GEOM-LIN-F50A150G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 n=1 anchor US$ (extra=beats L1)"),
        ("T133-GEOM-LIN-F50A175G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A175 n=1 anchor US$ (extra=beats)"),
        ("T133-GEOM-LIN-F50A200G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A200 n=1 anchor US$ (extra=beats)"),
        ("T133-GEOM-LIN-F50A150G08N1-L1", "GEOM NAV LIN Fbar=50 A150 n=1 L1 US$ (extra=beats)"),
        ("T133-GEOM-LIN-F50A150G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 n=4 anchor US$ (extra=NAV saved)"),
        ("T133-GEOM-LIN-F50A200G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A200 n=4 anchor US$ (extra=NAV saved)"),
        ("T133-MIN25-QUAD-F10A175G08N4-W10L10BT9D15UT675M", "MIN25 maxdev A175 Fbar=10 n=4 BT9D15UT675 (extra=p90)"),
        ("T133-MIN25-QUAD-F10A175G08N4-W10L10BT9D25UT675M", "MIN25 maxdev A175 Fbar=10 n=4 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t133_expoente_impacto.csv: {', '.join(missing)} — re-run sim_t133_expoente_impacto.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: no exponent in [3/2, 2] rescues daily;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T132, section-10.")


def print_t134_comparison():
    """Scenario 147 — T134 permanent impact, alpha < 2.

    Numbers come from
    ``sim_t134_permanente_expoente.py`` (2,000 seeded
    synthetic 90-day AR(1) paths per duration shape
    at the same 30-day mean, sigma 3.5%/day: pairs
    BT9D15, BT9D20 (anchor) and BT9D25 UT675, UT45
    on BT9D20/BT9D25 and A75 on BT9D20, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175), p in
    {0, 0.5, 1} (P00/P50/P100) matched to the
    quadratic at a trade of m = 10% of NAV,
    gamma-equivalent 0.08, n in {1, 4, 8} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). The (1-p)
    discount composes with alpha: anchor s* at n=4
    falls from US$ 19.86 to 10.71 (A150) and
    US$ 30.67 to 16.51 (A175) at p=0.5, zero at
    p=1, and are read back from
    ``results_t134_permanente_expoente.csv``. Full
    analysis in ``teses-radicais/T134_permanente-expoente.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 134).
    """
    print("\n== Scenario 147 — T134: permanent impact under alpha < 2 ==")
    print("TWAP budget is s*(alpha, n)*(1-p);")
    print("no alpha x p crossing rescues daily or UT45.")
    print("Source: sim_t134_permanente_expoente.py /")
    print("results_t134_permanente_expoente.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T134_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t134_permanente_expoente.csv not found — run sim_t134_permanente_expoente.py to generate it.")
        return
    wanted = [
        ("T134-GEOM-LIN-F50A150P00G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 anchor US$ (extra=beats L1)"),
        ("T134-GEOM-LIN-F50A150P00G08N1-L1", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 L1 US$ (extra=beats)"),
        ("T134-GEOM-LIN-F50A150P00G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=4 anchor US$ (extra=NAV saved)"),
        ("T134-GEOM-LIN-F50A150P50G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=.5 n=4 anchor US$ (extra=saved)"),
        ("T134-GEOM-LIN-F50A175P50G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 n=4 anchor US$ (extra=saved)"),
        ("T134-GEOM-LIN-F50A150P100G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=1 n=4 anchor US$ (extra=saved)"),
        ("T134-MIN25-QUAD-F10A150P50G08N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 n=4 BT9D15UT675 (extra=p90)"),
        ("T134-MIN25-QUAD-F10A150P50G08N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 n=4 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t134_permanente_expoente.csv: {', '.join(missing)} — re-run sim_t134_permanente_expoente.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: s* scales with (1-p) also under alpha < 2;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T133, section-10.")

def print_t135_comparison():
    """Scenario 148 — T135 fine p (0.25/0.75), alpha < 2.

    Numbers come from ``sim_t135_p_fino.py`` (2,000
    seeded synthetic 90-day AR(1) paths per duration
    shape at the same 30-day mean, sigma 3.5%/day:
    pairs BT9D15, BT9D20 (anchor) and BT9D25 UT675,
    UT45 on BT9D20/BT9D25 and A75 on BT9D20, under
    LIN/QUAD correlated gas at Fbar US$ 10/50,
    c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175), p in
    {0, 0.25, 0.5, 0.75} (P00/P25/P50/P75) matched to
    the quadratic at a trade of m = 10% of NAV,
    gamma-equivalent 0.08, n in {1, 4, 8} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). No curvature: the
    s*(p)/s*(0) ratio follows (1-p) at the quarters
    too (anchor n=4 medians 0.72/0.49/0.25 A150 and
    0.72/0.47/0.24 A175 against 0.75/0.50/0.25
    predicted), read back from
    ``results_t135_p_fino.csv``. Full analysis in
    ``teses-radicais/T135_p-fino.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md`` (Tese 135).
    """
    print("\n== Scenario 148 — T135: fine p under alpha < 2 ==")
    print("TWAP budget is s*(alpha, n)*(1-p), linear in p;")
    print("no fine p rescues daily or separates UT45.")
    print("Source: sim_t135_p_fino.py /")
    print("results_t135_p_fino.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T135_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t135_p_fino.csv not found — run sim_t135_p_fino.py to generate it.")
        return
    wanted = [
        ("T135-GEOM-LIN-F50A150P00G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 anchor US$ (extra=beats L1)"),
        ("T135-GEOM-LIN-F50A150P00G08N1-L1", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 L1 US$ (extra=beats)"),
        ("T135-GEOM-LIN-F50A150P00G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=4 anchor US$ (extra=NAV saved)"),
        ("T135-GEOM-LIN-F50A150P25G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=.25 n=4 anchor US$ (extra=saved)"),
        ("T135-GEOM-LIN-F50A150P75G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=.75 n=4 anchor US$ (extra=saved)"),
        ("T135-GEOM-LIN-F50A175P25G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.25 n=4 anchor US$ (extra=saved)"),
        ("T135-GEOM-LIN-F50A175P75G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.75 n=4 anchor US$ (extra=saved)"),
        ("T135-MIN25-QUAD-F10A150P75G08N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.75 Fbar=10 n=4 BT9D15UT675 (extra=p90)"),
        ("T135-MIN25-QUAD-F10A150P75G08N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.75 Fbar=10 n=4 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t135_p_fino.csv: {', '.join(missing)} — re-run sim_t135_p_fino.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: s* scales with (1-p) at the quarters too;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T134, section-10.")


def print_t136_comparison():
    """Scenario 149 — T136 match point m, alpha < 2.

    Numbers come from ``sim_t136_casamento_alfa.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175), match
    point m in {5%, 10%, 20%} of NAV (M05/M10/M20),
    p in {0, 0.5} (P00/P50), gamma-equivalent 0.08,
    n in {1, 4} slices; redundant cells not
    simulated, breakeven s* per extra slice derived
    per cell). The s*(m)/s*(10%) ratio follows
    (m/0.10)^(2-alpha) in both alpha (anchor n=4,
    p=0 medians 0.68/1.44 A150 and 0.81/1.22 A175
    against 0.71/1.41 and 0.84/1.19 predicted), read
    back from ``results_t136_casamento_alfa.csv``.
    Full analysis in ``teses-radicais/T136_casamento-alfa.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 136).
    """
    print("\n== Scenario 149 — T136: match point m under alpha < 2 ==")
    print("TWAP budget scales with (m/0.10)^(2-alpha);")
    print("no m rescues daily or separates UT45.")
    print("Source: sim_t136_casamento_alfa.py /")
    print("results_t136_casamento_alfa.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T136_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t136_casamento_alfa.csv not found — run sim_t136_casamento_alfa.py to generate it.")
        return
    wanted = [
        ("T136-GEOM-LIN-F50A150M10P00G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 m=10% p=0 n=1 anchor US$ (extra=beats L1)"),
        ("T136-GEOM-LIN-F50A150M10P00G08N1-L1", "GEOM NAV LIN Fbar=50 A150 m=10% p=0 n=1 L1 US$ (extra=beats)"),
        ("T136-GEOM-LIN-F50A150M05P00G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 m=5% p=0 n=4 anchor US$ (extra=NAV saved)"),
        ("T136-GEOM-LIN-F50A150M20P00G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 m=20% p=0 n=4 anchor US$ (extra=saved)"),
        ("T136-GEOM-LIN-F50A175M05P50G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 m=5% p=.5 n=4 anchor US$ (extra=saved)"),
        ("T136-GEOM-LIN-F50A175M20P50G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 m=20% p=.5 n=4 anchor US$ (extra=saved)"),
        ("T136-MIN25-QUAD-F10A150M20P50G08N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 m=20% p=.5 Fbar=10 n=4 BT9D15UT675 (extra=p90)"),
        ("T136-MIN25-QUAD-F10A150M20P50G08N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 m=20% p=.5 Fbar=10 n=4 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t136_casamento_alfa.csv: {', '.join(missing)} — re-run sim_t136_casamento_alfa.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: s* scales with (m/0.10)^(2-alpha) too;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T135, section-10.")


def print_t137_comparison():
    """Scenario 150 — T137 gamma level, alpha < 2.

    Numbers come from ``sim_t137_gamma_alfa.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent in {0.04, 0.08, 0.16}
    (G04/G08/G16), m = 10% of NAV, p in {0, 0.5}
    (P00/P50), n in {1, 4} slices; redundant cells
    not simulated, breakeven s* per extra slice
    derived per cell). The s*(gamma)/s*(0.08) ratio
    follows gamma/0.08 in both alpha, slightly
    superlinear (anchor n=4, p=0 medians 0.53/2.18
    A150 and 0.51/2.13 A175 against 0.50/2.00
    predicted), read back from
    ``results_t137_gamma_alfa.csv``. Full analysis
    in ``teses-radicais/T137_gamma-alfa.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 137).
    """
    print("\n== Scenario 150 — T137: gamma level under alpha < 2 ==")
    print("TWAP budget scales with gamma/0.08;")
    print("no gamma rescues daily or separates UT45.")
    print("Source: sim_t137_gamma_alfa.py /")
    print("results_t137_gamma_alfa.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T137_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t137_gamma_alfa.csv not found — run sim_t137_gamma_alfa.py to generate it.")
        return
    wanted = [
        ("T137-GEOM-LIN-F50A150M10P00G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 gamma=.08 p=0 n=1 anchor US$ (extra=beats L1)"),
        ("T137-GEOM-LIN-F50A150M10P00G08N1-L1", "GEOM NAV LIN Fbar=50 A150 gamma=.08 p=0 n=1 L1 US$ (extra=beats)"),
        ("T137-GEOM-LIN-F50A150M10P00G04N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 gamma=.04 p=0 n=4 anchor US$ (extra=NAV saved)"),
        ("T137-GEOM-LIN-F50A150M10P00G16N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 gamma=.16 p=0 n=4 anchor US$ (extra=saved)"),
        ("T137-GEOM-LIN-F50A175M10P50G04N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 gamma=.04 p=.5 n=4 anchor US$ (extra=saved)"),
        ("T137-GEOM-LIN-F50A175M10P50G16N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 gamma=.16 p=.5 n=4 anchor US$ (extra=saved)"),
        ("T137-MIN25-QUAD-F10A150M10P50G16N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 gamma=.16 p=.5 Fbar=10 n=4 BT9D15UT675 (extra=p90)"),
        ("T137-MIN25-QUAD-F10A150M10P50G16N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 gamma=.16 p=.5 Fbar=10 n=4 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t137_gamma_alfa.csv: {', '.join(missing)} — re-run sim_t137_gamma_alfa.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: s* scales with gamma/0.08 too;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T136, section-10.")


def print_t138_comparison():
    """Scenario 151 — T138 n=8 slices, alpha < 2.

    Numbers come from ``sim_t138_n8_alfa.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G08), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4, 8} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). The second
    doubling is worth ~1/5 of the first: marginal
    s* 4->8 medians US$ 4.32/4.71 at p=0 (A150/
    A175) against average s* 1->4 of US$ 18.79/
    27.34, read back from
    ``results_t138_n8_alfa.csv``. Full analysis in
    ``teses-radicais/T138_n8-alfa.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 138).
    """
    print("\n== Scenario 151 — T138: n=8 slices under alpha < 2 ==")
    print("Second doubling worth ~1/5 of the first;")
    print("decide n by the marginal s*, not the average.")
    print("Source: sim_t138_n8_alfa.py /")
    print("results_t138_n8_alfa.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T138_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t138_n8_alfa.csv not found — run sim_t138_n8_alfa.py to generate it.")
        return
    wanted = [
        ("T138-GEOM-LIN-F50A150M10P00G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 anchor US$ (extra=beats L1)"),
        ("T138-GEOM-LIN-F50A150M10P00G08N1-L1", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 L1 US$ (extra=beats)"),
        ("T138-GEOM-LIN-F50A150M10P00G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=4 anchor US$ (extra=NAV saved)"),
        ("T138-GEOM-LIN-F50A150M10P00G08N8-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=8 anchor US$ (extra=saved)"),
        ("T138-GEOM-LIN-F50A175M10P50G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 n=4 anchor US$ (extra=saved)"),
        ("T138-GEOM-LIN-F50A175M10P50G08N8-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 n=8 anchor US$ (extra=saved)"),
        ("T138-MIN25-QUAD-F10A150M10P50G08N8-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 n=8 BT9D15UT675 (extra=p90)"),
        ("T138-MIN25-QUAD-F10A150M10P50G08N8-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 n=8 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t138_n8_alfa.csv: {', '.join(missing)} — re-run sim_t138_n8_alfa.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: marginal s* 4->8 ~US$ 4-5 at p=0;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T137, section-10.")


def print_t139_comparison():
    """Scenario 152 — T139 n=16 slices, alpha < 2.

    Numbers come from ``sim_t139_n16_alfa.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G08), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4, 8, 16}
    slices; redundant cells not simulated, breakeven
    s* per extra slice derived per cell). The third
    doubling is worth ~1/3 of the second: marginal
    s* 8->16 medians US$ 1.52/1.31 at p=0 (A150/
    A175) against marginal s* 4->8 of US$ 4.41/
    5.00, read back from
    ``results_t139_n16_alfa.csv``. Full analysis in
    ``teses-radicais/T139_n16-alfa.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 139).
    """
    print("\n== Scenario 152 — T139: n=16 slices under alpha < 2 ==")
    print("Third doubling worth ~1/3 of the second;")
    print("decide n by the marginal s*, not the average.")
    print("Source: sim_t139_n16_alfa.py /")
    print("results_t139_n16_alfa.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T139_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t139_n16_alfa.csv not found — run sim_t139_n16_alfa.py to generate it.")
        return
    wanted = [
        ("T139-GEOM-LIN-F50A150M10P00G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 anchor US$ (extra=beats L1)"),
        ("T139-GEOM-LIN-F50A150M10P00G08N1-L1", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 L1 US$ (extra=beats)"),
        ("T139-GEOM-LIN-F50A150M10P00G08N8-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=8 anchor US$ (extra=NAV saved)"),
        ("T139-GEOM-LIN-F50A150M10P00G08N16-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=16 anchor US$ (extra=saved)"),
        ("T139-GEOM-LIN-F50A175M10P50G08N8-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 n=8 anchor US$ (extra=saved)"),
        ("T139-GEOM-LIN-F50A175M10P50G08N16-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 n=16 anchor US$ (extra=saved)"),
        ("T139-MIN25-QUAD-F10A150M10P50G08N16-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 n=16 BT9D15UT675 (extra=p90)"),
        ("T139-MIN25-QUAD-F10A150M10P50G08N16-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 n=16 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t139_n16_alfa.csv: {', '.join(missing)} — re-run sim_t139_n16_alfa.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: marginal s* 8->16 ~US$ 1.3-1.5 at p=0;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T138, section-10.")

def print_t140_comparison():
    """Scenario 153 — T140 fine gamma, alpha < 2.

    Numbers come from ``sim_t140_gamma_fino.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent in {0.02, 0.04, 0.08, 0.12}
    (G02/G04/G08/G12), m = 10% of NAV, p in {0, 0.5}
    (P00/P50), n in {1, 4} slices; redundant cells
    not simulated, breakeven s* per extra slice
    derived per cell). The gamma scale interpolates
    at the fine points: s*(gamma)/s*(0.08) medians
    0.28/0.52/1.54 (A150) and 0.27/0.54/1.54 (A175)
    against 0.25/0.50/1.50 predicted, read back from
    ``results_t140_gamma_fino.csv``. Full analysis in
    ``teses-radicais/T140_gamma-fino.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 140).
    """
    print("\n== Scenario 153 — T140: fine gamma under alpha < 2 ==")
    print("Gamma scale interpolates at fine points;")
    print("anchor advantage over L1 stays above ~US$ 3.1k.")
    print("Source: sim_t140_gamma_fino.py /")
    print("results_t140_gamma_fino.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T140_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t140_gamma_fino.csv not found — run sim_t140_gamma_fino.py to generate it.")
        return
    wanted = [
        ("T140-GEOM-LIN-F50A150M10P00G02N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 p=0 G02 n=1 anchor US$ (extra=beats L1)"),
        ("T140-GEOM-LIN-F50A150M10P00G02N1-L1", "GEOM NAV LIN Fbar=50 A150 p=0 G02 n=1 L1 US$ (extra=beats)"),
        ("T140-GEOM-LIN-F50A150M10P00G02N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 G02 n=4 anchor US$ (extra=saved)"),
        ("T140-GEOM-LIN-F50A150M10P00G12N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 G12 n=4 anchor US$ (extra=saved)"),
        ("T140-GEOM-LIN-F50A175M10P50G02N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 G02 n=4 anchor US$ (extra=saved)"),
        ("T140-GEOM-LIN-F50A175M10P50G12N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 G12 n=4 anchor US$ (extra=saved)"),
        ("T140-MIN25-QUAD-F10A150M10P50G12N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 G12 n=4 BT9D15UT675 (extra=p90)"),
        ("T140-MIN25-QUAD-F10A150M10P50G12N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 G12 n=4 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t140_gamma_fino.csv: {', '.join(missing)} — re-run sim_t140_gamma_fino.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: s*(gamma) interpolates (0.28/0.52/1.54);")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T139, section-10.")

def print_t141_comparison():
    """Scenario 154 — T141 n=32 slices, alpha < 2.

    Numbers come from ``sim_t141_n32_alfa.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G08), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4, 8, 16, 32}
    slices; redundant cells not simulated, breakeven
    s* per extra slice derived per cell). The fourth
    doubling is worth ~1/3 of the third per extra
    order and almost nothing in dollars: marginal s*
    16->32 medians US$ 0.52/0.41 at p=0 (A150/A175)
    and US$ 0.27/0.21 at p=0.5, read back from
    ``results_t141_n32_alfa.csv``. Full analysis in
    ``teses-radicais/T141_n32-alfa.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 141).
    """
    print("\n== Scenario 154 — T141: n=32 slices under alpha < 2 ==")
    print("Fourth doubling worth ~1/3 of the third;")
    print("marginal s* 16->32 ~US$ 0.4-0.5 at p=0.")
    print("Source: sim_t141_n32_alfa.py /")
    print("results_t141_n32_alfa.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T141_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t141_n32_alfa.csv not found — run sim_t141_n32_alfa.py to generate it.")
        return
    wanted = [
        ("T141-GEOM-LIN-F50A150M10P00G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 anchor US$ (extra=beats L1)"),
        ("T141-GEOM-LIN-F50A150M10P00G08N1-L1", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 L1 US$ (extra=beats)"),
        ("T141-GEOM-LIN-F50A150M10P00G08N16-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=16 anchor US$ (extra=saved)"),
        ("T141-GEOM-LIN-F50A150M10P00G08N32-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=32 anchor US$ (extra=saved)"),
        ("T141-GEOM-LIN-F50A175M10P50G08N16-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 n=16 anchor US$ (extra=saved)"),
        ("T141-GEOM-LIN-F50A175M10P50G08N32-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 n=32 anchor US$ (extra=saved)"),
        ("T141-MIN25-QUAD-F10A150M10P50G08N32-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 n=32 BT9D15UT675 (extra=p90)"),
        ("T141-MIN25-QUAD-F10A150M10P50G08N32-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 n=32 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t141_n32_alfa.csv: {', '.join(missing)} — re-run sim_t141_n32_alfa.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: marginal s* 16->32 ~US$ 0.4-0.5 at p=0;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T140, section-10.")


def print_t142_comparison():
    """Scenario 155 — T142 m x gamma interaction, alpha < 2.

    Numbers come from ``sim_t142_interacao_m_gamma.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175), (m, gamma)
    at the four corners (5%, 0.04), (5%, 0.16),
    (20%, 0.04), (20%, 0.16) plus the (10%, 0.08)
    base in the same seed, p in {0, 0.5} (P00/P50),
    n in {1, 4} slices; redundant cells not
    simulated, breakeven s* per extra slice derived
    per cell). Multiplicativity holds at the
    corners: s* ratios against the base follow the
    product (gamma/0.08)*(m/0.10)^(2-alpha) within a
    few hundredths, read back from
    ``results_t142_interacao_m_gamma.csv``. Full
    analysis in ``teses-radicais/T142_interacao-m-gamma.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 142).
    """
    print("\n== Scenario 155 — T142: m x gamma interaction under alpha < 2 ==")
    print("Corner s* ratios follow the product of the")
    print("separate m and gamma scales; no interaction.")
    print("Source: sim_t142_interacao_m_gamma.py /")
    print("results_t142_interacao_m_gamma.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T142_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t142_interacao_m_gamma.csv not found — run sim_t142_interacao_m_gamma.py to generate it.")
        return
    wanted = [
        ("T142-GEOM-LIN-F50A150M10P00G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 base n=1 anchor US$ (extra=beats L1)"),
        ("T142-GEOM-LIN-F50A150M10P00G08N1-L1", "GEOM NAV LIN Fbar=50 A150 base n=1 L1 US$ (extra=beats)"),
        ("T142-GEOM-LIN-F50A150M05P00G04N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 cheap corner p=0 US$ (extra=saved)"),
        ("T142-GEOM-LIN-F50A150M20P00G16N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 dear corner p=0 US$ (extra=saved)"),
        ("T142-GEOM-LIN-F50A175M10P50G08N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 base p=.5 US$ (extra=saved)"),
        ("T142-GEOM-LIN-F50A175M20P50G16N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 dear corner p=.5 US$ (extra=saved)"),
        ("T142-MIN25-QUAD-F10A150M20P50G16N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 dear corner p=.5 BT9D15UT675 (extra=p90)"),
        ("T142-MIN25-QUAD-F10A150M20P50G16N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 dear corner p=.5 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t142_interacao_m_gamma.csv: {', '.join(missing)} — re-run sim_t142_interacao_m_gamma.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: TWAP budget stays multiplicative in")
    print("m and gamma; quote the whole curve (M4).")
    print("Decide with T26, T36, T90-T141, section-10.")


def print_t143_comparison():
    """Scenario 156 — T143 fine p under gamma != 0.08.

    Numbers come from ``sim_t143_p_fino_gamma.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent in {0.04, 0.08, 0.16}
    (G04/G08/G16), m = 10% of NAV, p in
    {0, 0.25, 0.5, 0.75} (P00/P25/P50/P75), n in
    {1, 4} slices; redundant cells not simulated,
    breakeven s* per extra slice derived per cell).
    The (1-p) discount does not depend on gamma:
    s*(p)/s*(0) follows 0.75/0.50/0.25 at every
    gamma, read back from
    ``results_t143_p_fino_gamma.csv``. Full analysis
    in ``teses-radicais/T143_p-fino-gamma.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 143).
    """
    print("\n== Scenario 156 — T143: fine p under gamma != 0.08 (p x gamma) ==")
    print("The (1-p) TWAP discount holds at every")
    print("gamma; gamma only scales the s* level.")
    print("Source: sim_t143_p_fino_gamma.py /")
    print("results_t143_p_fino_gamma.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T143_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t143_p_fino_gamma.csv not found — run sim_t143_p_fino_gamma.py to generate it.")
        return
    wanted = [
        ("T143-GEOM-LIN-F50A150M10P00G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 G08 n=1 anchor US$ (extra=beats L1)"),
        ("T143-GEOM-LIN-F50A150M10P00G08N1-L1", "GEOM NAV LIN Fbar=50 A150 G08 n=1 L1 US$ (extra=beats)"),
        ("T143-GEOM-LIN-F50A150M10P00G16N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 G16 p=0 US$ (extra=saved)"),
        ("T143-GEOM-LIN-F50A150M10P75G16N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 G16 p=.75 US$ (extra=saved)"),
        ("T143-GEOM-LIN-F50A175M10P00G04N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 G04 p=0 US$ (extra=saved)"),
        ("T143-GEOM-LIN-F50A175M10P25G04N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 G04 p=.25 US$ (extra=saved)"),
        ("T143-MIN25-QUAD-F10A150M10P75G16N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 G16 p=.75 BT9D15UT675 (extra=p90)"),
        ("T143-MIN25-QUAD-F10A150M10P75G16N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 G16 p=.75 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t143_p_fino_gamma.csv: {', '.join(missing)} — re-run sim_t143_p_fino_gamma.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: TWAP budget stays multiplicative;")
    print("(1-p) discount independent of gamma.")
    print("Decide with T26, T36, T90-T142, section-10.")



def print_t144_comparison():
    """Scenario 157 — T144 n=64 slices, alpha < 2.

    Numbers come from ``sim_t144_n64_alfa.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G08), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4, 8, 16, 32, 64}
    slices; redundant cells not simulated, breakeven
    s* per extra slice derived per cell). The fifth
    doubling is worth ~1/3 of the fourth per extra
    order and only cents in dollars: marginal s*
    32->64 medians US$ 0.17/0.14 at p=0 (A150/A175)
    and US$ 0.11/0.06 at p=0.5, read back from
    ``results_t144_n64_alfa.csv``. Full analysis in
    ``teses-radicais/T144_n64-alfa.md``; decision
    summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 144).
    """
    print("\n== Scenario 157 — T144: n=64 slices under alpha < 2 ==")
    print("Fifth doubling worth ~1/3 of the fourth;")
    print("marginal s* 32->64 ~US$ 0.14-0.17 at p=0.")
    print("Source: sim_t144_n64_alfa.py /")
    print("results_t144_n64_alfa.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T144_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t144_n64_alfa.csv not found — run sim_t144_n64_alfa.py to generate it.")
        return
    wanted = [
        ("T144-GEOM-LIN-F50A150M10P00G08N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 anchor US$ (extra=beats L1)"),
        ("T144-GEOM-LIN-F50A150M10P00G08N1-L1", "GEOM NAV LIN Fbar=50 A150 p=0 n=1 L1 US$ (extra=beats)"),
        ("T144-GEOM-LIN-F50A150M10P00G08N32-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=32 anchor US$ (extra=saved)"),
        ("T144-GEOM-LIN-F50A150M10P00G08N64-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=64 anchor US$ (extra=saved)"),
        ("T144-GEOM-LIN-F50A175M10P50G08N32-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 n=32 anchor US$ (extra=saved)"),
        ("T144-GEOM-LIN-F50A175M10P50G08N64-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 n=64 anchor US$ (extra=saved)"),
        ("T144-MIN25-QUAD-F10A150M10P50G08N64-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 n=64 BT9D15UT675 (extra=p90)"),
        ("T144-MIN25-QUAD-F10A150M10P50G08N64-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 n=64 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t144_n64_alfa.csv: {', '.join(missing)} — re-run sim_t144_n64_alfa.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: marginal s* 32->64 ~US$ 0.14-0.17 at p=0;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T143, section-10.")


def print_t145_comparison():
    """Scenario 158 — T145 gamma below 0.02, alpha < 2.

    Numbers come from ``sim_t145_gamma_baixo.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent in {0.005, 0.01, 0.02, 0.08}
    (G005/G010/G020/G080), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). The gamma scale
    extrapolates below 0.02: s*(gamma)/s*(0.08)
    medians 0.071/0.065 at gamma=0.005 (A150/A175,
    predicted 0.0625) and 0.132/0.128 at gamma=0.01
    (predicted 0.125), read back from
    ``results_t145_gamma_baixo.csv``. Full analysis
    in ``teses-radicais/T145_gamma-baixo.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 145).
    """
    print("\n== Scenario 158 — T145: gamma below 0.02 under alpha < 2 ==")
    print("Gamma scale extrapolates below 0.02;")
    print("s*(0.005)/s*(0.08) ~0.065-0.071 vs 0.0625 predicted.")
    print("Source: sim_t145_gamma_baixo.py /")
    print("results_t145_gamma_baixo.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T145_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t145_gamma_baixo.csv not found — run sim_t145_gamma_baixo.py to generate it.")
        return
    wanted = [
        ("T145-GEOM-LIN-F50A150M10P00G005N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 g=.005 n=1 anchor US$ (extra=beats L1)"),
        ("T145-GEOM-LIN-F50A150M10P00G005N1-L1", "GEOM NAV LIN Fbar=50 A150 g=.005 n=1 L1 US$ (extra=beats)"),
        ("T145-GEOM-LIN-F50A150M10P00G005N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 g=.005 n=4 anchor US$ (extra=saved)"),
        ("T145-GEOM-LIN-F50A150M10P00G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 g=.08 n=4 anchor US$ (extra=saved)"),
        ("T145-GEOM-LIN-F50A175M10P50G010N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 g=.01 n=4 anchor US$ (extra=saved)"),
        ("T145-GEOM-LIN-F50A175M10P50G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 g=.08 n=4 anchor US$ (extra=saved)"),
        ("T145-MIN25-QUAD-F10A150M10P50G005N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 g=.005 BT9D15UT675 (extra=p90)"),
        ("T145-MIN25-QUAD-F10A150M10P50G005N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 Fbar=10 g=.005 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t145_gamma_baixo.csv: {', '.join(missing)} — re-run sim_t145_gamma_baixo.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: gamma scale extrapolates below 0.02;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T144, section-10.")


def print_t146_comparison():
    """Scenario 159 — T146 fine p under m != 10% (p x m).

    Numbers come from ``sim_t146_p_fino_m.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G080), m in {5%, 10%, 20%}
    of NAV (M05/M10/M20), p in {0, 0.25, 0.5, 0.75}
    (P00/P25/P50/P75), n in {1, 4} slices; redundant
    cells not simulated, breakeven s* per extra slice
    derived per cell). The (1-p) discount does not
    depend on m: s*(p)/s*(0) medians 0.742-0.771 /
    0.489-0.514 / 0.229-0.270 for p = 0.25/0.5/0.75
    against 0.75/0.50/0.25 predicted at every m and
    alpha, read back from ``results_t146_p_fino_m.csv``.
    Full analysis in ``teses-radicais/T146_p-fino-m.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 146).
    """
    print("\n== Scenario 159 — T146: fine p under m != 10% (p x m interaction), alpha < 2 ==")
    print("(1-p) discount independent of m;")
    print("s*(p)/s*(0) ~0.75/0.50/0.25 at every m.")
    print("Source: sim_t146_p_fino_m.py /")
    print("results_t146_p_fino_m.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T146_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t146_p_fino_m.csv not found — run sim_t146_p_fino_m.py to generate it.")
        return
    wanted = [
        ("T146-GEOM-LIN-F50A150M05P00G080N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 m=5% n=1 anchor US$ (extra=beats L1)"),
        ("T146-GEOM-LIN-F50A150M05P00G080N1-L1", "GEOM NAV LIN Fbar=50 A150 m=5% n=1 L1 US$ (extra=beats)"),
        ("T146-GEOM-LIN-F50A150M20P75G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 m=20% p=.75 n=4 anchor US$ (extra=saved)"),
        ("T146-GEOM-LIN-F50A150M20P00G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 m=20% p=0 n=4 anchor US$ (extra=saved)"),
        ("T146-GEOM-LIN-F50A175M05P25G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 m=5% p=.25 n=4 anchor US$ (extra=saved)"),
        ("T146-GEOM-LIN-F50A175M05P00G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 m=5% p=0 n=4 anchor US$ (extra=saved)"),
        ("T146-MIN25-QUAD-F10A150M20P75G080N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 m=20% p=.75 BT9D15UT675 (extra=p90)"),
        ("T146-MIN25-QUAD-F10A150M20P75G080N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 m=20% p=.75 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t146_p_fino_m.csv: {', '.join(missing)} — re-run sim_t146_p_fino_m.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: (1-p) discount independent of m;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T145, section-10.")


def print_t147_comparison():
    """Scenario 160 — T147 very low gamma (< 0.005) under alpha < 2.

    Numbers come from ``sim_t147_gamma_muito_baixo.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent in {0.001, 0.002, 0.005, 0.08}
    (G001/G002/G005/G080), m = 10% of NAV (M10),
    p in {0, 0.5} (P00/P50), n in {1, 4} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). The gamma scale
    extrapolates two orders below the base and s*
    falls to cents (anchor p=0 median US$ 0.20/0.38
    at gamma 0.001/0.002 A150), read back from
    ``results_t147_gamma_muito_baixo.csv``.
    Full analysis in ``teses-radicais/T147_gamma-muito-baixo.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 147).
    """
    print("\n== Scenario 160 — T147: very low gamma (below 0.005), alpha < 2 ==")
    print("gamma scale extrapolates to 0.001;")
    print("s* falls to cents, band still beats L1.")
    print("Source: sim_t147_gamma_muito_baixo.py /")
    print("results_t147_gamma_muito_baixo.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T147_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t147_gamma_muito_baixo.csv not found — run sim_t147_gamma_muito_baixo.py to generate it.")
        return
    wanted = [
        ("T147-GEOM-LIN-F50A150M10P00G001N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 gamma=.001 n=1 anchor US$ (extra=beats L1)"),
        ("T147-GEOM-LIN-F50A150M10P00G001N1-L1", "GEOM NAV LIN Fbar=50 A150 gamma=.001 n=1 L1 US$ (extra=beats)"),
        ("T147-GEOM-LIN-F50A150M10P00G001N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 gamma=.001 p=0 n=4 anchor US$ (extra=saved)"),
        ("T147-GEOM-LIN-F50A150M10P00G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 gamma=.08 p=0 n=4 anchor US$ (extra=saved)"),
        ("T147-GEOM-LIN-F50A175M10P50G002N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 gamma=.002 p=.5 n=4 anchor US$ (extra=saved)"),
        ("T147-GEOM-LIN-F50A175M10P50G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 gamma=.08 p=.5 n=4 anchor US$ (extra=saved)"),
        ("T147-MIN25-QUAD-F10A150M10P50G005N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 gamma=.005 p=.5 BT9D15UT675 (extra=p90)"),
        ("T147-MIN25-QUAD-F10A150M10P50G005N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 gamma=.005 p=.5 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t147_gamma_muito_baixo.csv: {', '.join(missing)} — re-run sim_t147_gamma_muito_baixo.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: at gamma <= 0.002 slicing pays cents;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T146, section-10.")


def print_t148_comparison():
    """Scenario 161 — T148 fine m (7.5%/15%), gamma != 0.08, alpha < 2.

    Numbers come from ``sim_t148_m_fino_gamma.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent in {0.01, 0.08} (G010/G080),
    m in {7.5%, 10%, 15%} of NAV (M075/M100/M150),
    p in {0, 0.5} (P00/P50), n in {1, 4} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). The interior m
    scale s*(m)/s*(10%) follows (m/0.10)^(2-alpha)
    at both gamma, read back from
    ``results_t148_m_fino_gamma.csv``.
    Full analysis in ``teses-radicais/T148_m-fino-gamma.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 148).
    """
    print("\n== Scenario 161 — T148: fine m (7.5%/15%) under gamma != 0.08, alpha < 2 ==")
    print("interior m scale holds at gamma 0.01 and 0.08;")
    print("budget stays multiplicative, band beats L1.")
    print("Source: sim_t148_m_fino_gamma.py /")
    print("results_t148_m_fino_gamma.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T148_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t148_m_fino_gamma.csv not found — run sim_t148_m_fino_gamma.py to generate it.")
        return
    wanted = [
        ("T148-GEOM-LIN-F50A150M075P00G010N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 m=7.5% gamma=.01 p=0 n=4 anchor US$ (extra=saved)"),
        ("T148-GEOM-LIN-F50A150M100P00G010N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 m=10% gamma=.01 p=0 n=4 anchor US$ (extra=saved)"),
        ("T148-GEOM-LIN-F50A150M150P00G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 m=15% gamma=.08 p=0 n=4 anchor US$ (extra=saved)"),
        ("T148-GEOM-LIN-F50A175M075P50G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 m=7.5% gamma=.08 p=.5 n=4 anchor US$ (extra=saved)"),
        ("T148-GEOM-LIN-F50A175M150P50G010N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 m=15% gamma=.01 p=.5 n=4 anchor US$ (extra=saved)"),
        ("T148-GEOM-LIN-F50A150M100P00G080N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 m=10% gamma=.08 n=1 anchor US$ (extra=beats L1)"),
        ("T148-MIN25-QUAD-F10A150M100P50G080N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 m=10% gamma=.08 p=.5 BT9D15UT675 (extra=p90)"),
        ("T148-MIN25-QUAD-F10A150M100P50G080N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 m=10% gamma=.08 p=.5 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t148_m_fino_gamma.csv: {', '.join(missing)} — re-run sim_t148_m_fino_gamma.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: fine m moves s* by at most ~25%;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T147, section-10.")


def print_t149_comparison():
    """Scenario 162 — T149 gamma=0 exact, alpha < 2.

    Numbers come from ``sim_t149_gamma_zero.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent in {0, 0.08} (G000/G080),
    m = 10% of NAV (M100), p in {0, 0.5} (P00/P50),
    n in {1, 4} slices; redundant cells not
    simulated, breakeven s* per extra slice derived
    per cell). At gamma=0 the impact is identically
    zero: NAV is invariant to alpha/p/n and s* = 0
    exactly, read back from
    ``results_t149_gamma_zero.csv``.
    Full analysis in ``teses-radicais/T149_gamma-zero.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 149).
    """
    print("\n== Scenario 162 — T149: gamma=0 exact (no impact), alpha < 2 ==")
    print("slicing saves exactly zero at gamma=0 (s*=0);")
    print("band still beats L1 on gas/calls alone.")
    print("Source: sim_t149_gamma_zero.py /")
    print("results_t149_gamma_zero.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T149_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t149_gamma_zero.csv not found — run sim_t149_gamma_zero.py to generate it.")
        return
    wanted = [
        ("T149-GEOM-LIN-F50A150M100P00G000N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 gamma=0 p=0 n=4 anchor US$ (extra=saved)"),
        ("T149-GEOM-LIN-F50A175M100P50G000N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 gamma=0 p=.5 n=4 anchor US$ (extra=saved)"),
        ("T149-GEOM-LIN-F50A150M100P00G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 gamma=.08 p=0 n=4 anchor US$ (extra=saved)"),
        ("T149-GEOM-LIN-F50A175M100P00G080N4-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 gamma=.08 p=0 n=4 anchor US$ (extra=saved)"),
        ("T149-GEOM-LIN-F50A150M100P00G000N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A150 gamma=0 n=1 anchor US$ (extra=beats L1)"),
        ("T149-GEOM-LIN-F50A175M100P00G000N1-W10L10BT9D20UT675", "GEOM NAV LIN Fbar=50 A175 gamma=0 n=1 anchor US$ (extra=beats L1)"),
        ("T149-MIN25-QUAD-F10A150M100P50G000N4-W10L10BT9D15UT675M", "MIN25 maxdev A150 gamma=0 p=.5 BT9D15UT675 (extra=p90)"),
        ("T149-MIN25-QUAD-F10A150M100P50G000N4-W10L10BT9D25UT675M", "MIN25 maxdev A150 gamma=0 p=.5 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t149_gamma_zero.csv: {', '.join(missing)} — re-run sim_t149_gamma_zero.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: at gamma=0 slicing never pays (s*=0);")
    print("quote impact first, s only if impact > 0 (M4).")
    print("Decide with T26, T36, T90-T148, section-10.")


def print_t150_comparison():
    """Scenario 163 — T150 n=128 slices, alpha < 2.

    Numbers come from ``sim_t150_n128_alfa.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c = 10 bps linear plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G08), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4, 8, 16,
    32, 64, 128} slices; redundant cells not
    simulated, breakeven s* per extra slice derived
    per cell). The sixth doubling (64->128) is
    worth ~1/3 of the fifth per extra order and
    only cents, read back from
    ``results_t150_n128_alfa.csv``.
    Full analysis in ``teses-radicais/T150_n128-alfa.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 150).
    """
    print("\n== Scenario 163 — T150: n=128 slices, alpha < 2 ==")
    print("sixth doubling worth cents per extra order;")
    print("decide n in {4, 8, 16} by quoted s (M4).")
    print("Source: sim_t150_n128_alfa.py /")
    print("results_t150_n128_alfa.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T150_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t150_n128_alfa.csv not found — run sim_t150_n128_alfa.py to generate it.")
        return
    wanted = [
        ("T150-GEOM-LIN-F50A150M10P00G08N128-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=128 anchor US$ (extra=saved)"),
        ("T150-GEOM-LIN-F50A175M10P00G08N128-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=0 n=128 anchor US$ (extra=saved)"),
        ("T150-GEOM-LIN-F50A150M10P50G08N128-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=.5 n=128 anchor US$ (extra=saved)"),
        ("T150-GEOM-LIN-F50A175M10P50G08N128-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=.5 n=128 anchor US$ (extra=saved)"),
        ("T150-GEOM-LIN-F50A150M10P00G08N64-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 p=0 n=64 anchor US$ (extra=saved)"),
        ("T150-GEOM-LIN-F50A175M10P00G08N64-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A175 p=0 n=64 anchor US$ (extra=saved)"),
        ("T150-MIN25-QUAD-F10A150M10P50G08N128-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 n=128 BT9D15UT675 (extra=p90)"),
        ("T150-MIN25-QUAD-F10A150M10P50G08N128-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 n=128 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t150_n128_alfa.csv: {', '.join(missing)} — re-run sim_t150_n128_alfa.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: beyond n=16 slicing pays cents;")
    print("quote the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T149, section-10.")


def print_t151_comparison():
    """Scenario 164 — T151 maker rebate (c < 0), alpha < 2.

    Numbers come from ``sim_t151_rebate_maker.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c in {-5, 0, 10} bps linear on
    turnover (c < 0 = maker rebate) plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G08), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). The rebate pays
    whoever turns over more (L1 median turnover
    ~US$ 430k vs anchor ~US$ 182k in 90 days; NAV
    gain from c=+10 to c=-5 is US$ 611 median for
    L1 vs US$ 247 for the anchor), yet the anchor
    advantage over L1 only falls from US$ 3,918 to
    US$ 3,526 median (minimum US$ 1,664 over the 72
    cells at c=-5); implied breakeven rebate is
    -115 to -224 bps. Read back from
    ``results_t151_rebate_maker.csv``.
    Full analysis in ``teses-radicais/T151_rebate-maker.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 151).
    """
    print("\n== Scenario 164 — T151: maker rebate c<0, alpha < 2 ==")
    print("rebate pays turnover, band still wins;")
    print("breakeven rebate -115 to -224 bps (M4).")
    print("Source: sim_t151_rebate_maker.py /")
    print("results_t151_rebate_maker.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T151_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t151_rebate_maker.csv not found — run sim_t151_rebate_maker.py to generate it.")
        return
    wanted = [
        ("T151-GEOM-LIN-F50A150M10P00G08N4C-05-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c=-5bps anchor US$ (extra=beats L1)"),
        ("T151-GEOM-LIN-F50A150M10P00G08N4C+10-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c=+10bps anchor US$ (extra=beats L1)"),
        ("T151-GEOM-LIN-F50A150M10P00G08N4C-05-L1", "GEOM NAV A150 p=0 n=4 c=-5bps L1 US$ (extra=beats L1)"),
        ("T151-GEOM-LIN-F50A175M10P00G08N4C-05-W10L10BT9D20UT675", "GEOM NAV A175 p=0 n=4 c=-5bps anchor US$ (extra=beats L1)"),
        ("T151-GEOM-LIN-F50A150M10P00G08N4C-05-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c=-5bps anchor US$ (extra=saved)"),
        ("T151-GEOM-LIN-F50A150M10P00G08N4C+10-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c=+10bps anchor US$ (extra=saved)"),
        ("T151-MIN25-QUAD-F10A150M10P50G08N4C-05-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 c=-5bps BT9D15UT675 (extra=p90)"),
        ("T151-MIN25-QUAD-F10A150M10P50G08N4C-05-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 c=-5bps BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t151_rebate_maker.csv: {', '.join(missing)} — re-run sim_t151_rebate_maker.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: no plausible rebate inverts the band;")
    print("quote c with the whole impact curve (M4).")
    print("Decide with T26, T36, T90-T150, section-10.")

def print_t152_comparison():
    """Scenario 165 — T152 high taker c (25/50 bps), alpha < 2.

    Numbers come from ``sim_t152_c_taker_alto.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, c in {10, 25, 50} bps linear on
    turnover plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G08), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). High c punishes
    whoever turns over more (L1 median turnover
    ~US$ 426k vs anchor ~US$ 181k in 90 days): the
    anchor advantage over L1 rises from US$ 3,830
    (c=10) to US$ 4,907 (c=50) median, slope
    ~US$ 25/bp with no curvature; anchor NAV loss
    from c=10 to 50 is US$ 639 median vs US$ 1,601
    for L1. Read back from
    ``results_t152_c_taker_alto.csv``.
    Full analysis in ``teses-radicais/T152_c-taker-alto.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 152).
    """
    print("\n== Scenario 165 — T152: high taker c 25/50bps, alpha < 2 ==")
    print("high c widens the band advantage ~US$ 25/bp;")
    print("anchor loses only ~US$ 16/bp of NAV (M4).")
    print("Source: sim_t152_c_taker_alto.py /")
    print("results_t152_c_taker_alto.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T152_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t152_c_taker_alto.csv not found — run sim_t152_c_taker_alto.py to generate it.")
        return
    wanted = [
        ("T152-GEOM-LIN-F50A150M10P00G08N4C+10-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c=+10bps anchor US$ (extra=beats L1)"),
        ("T152-GEOM-LIN-F50A150M10P00G08N4C+50-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c=+50bps anchor US$ (extra=beats L1)"),
        ("T152-GEOM-LIN-F50A150M10P00G08N4C+50-L1", "GEOM NAV A150 p=0 n=4 c=+50bps L1 US$ (extra=beats L1)"),
        ("T152-GEOM-LIN-F50A175M10P00G08N4C+50-W10L10BT9D20UT675", "GEOM NAV A175 p=0 n=4 c=+50bps anchor US$ (extra=beats L1)"),
        ("T152-GEOM-LIN-F50A150M10P00G08N4C+10-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c=+10bps anchor US$ (extra=saved)"),
        ("T152-GEOM-LIN-F50A150M10P00G08N4C+50-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c=+50bps anchor US$ (extra=saved)"),
        ("T152-MIN25-QUAD-F10A150M10P50G08N4C+50-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 c=+50bps BT9D15UT675 (extra=p90)"),
        ("T152-MIN25-QUAD-F10A150M10P50G08N4C+50-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 c=+50bps BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t152_c_taker_alto.csv: {', '.join(missing)} — re-run sim_t152_c_taker_alto.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: expensive venue asks for c negotiation,")
    print("not a wider band; quote c with impact (M4).")
    print("Decide with T26, T36, T90-T151, section-10.")

def print_t153_comparison():
    """Scenario 166 — T153 stress-correlated c, alpha < 2.

    Numbers come from ``sim_t153_c_estresse.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, mean cbar = 10 bps with
    c_t = cbar*((1-w) + w*|r_t|/E|r|) (LIN) or
    cbar*((1-w) + w*r_t^2/E[r^2]) (QUAD), w in
    {0, 1 LIN, 1 QUAD}, plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G08), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). At the same
    unconditional mean, stress-correlated c widens
    the band advantage (US$ 3,957 fixed to 4,113
    LIN and 4,239 QUAD median; paired QUAD gain
    positive in 72/72 cells) because L1 turnover
    also scales with |r|; anchor NAV loss vs fixed
    is US$ 128/235 median vs US$ 247/445 for L1,
    i.e. effective c ~17/23 bps for the anchor.
    Read back from ``results_t153_c_estresse.csv``.
    Full analysis in ``teses-radicais/T153_c-estresse.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 153).
    """
    print("\n== Scenario 166 — T153: stress-correlated c, alpha < 2 ==")
    print("same mean c, spread opens in stress: band")
    print("advantage widens; quote effective c (M4).")
    print("Source: sim_t153_c_estresse.py /")
    print("results_t153_c_estresse.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T153_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t153_c_estresse.csv not found — run sim_t153_c_estresse.py to generate it.")
        return
    wanted = [
        ("T153-GEOM-LIN-F50A150M10P00G08N4C+10F00-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c fixed anchor US$ (extra=capture)"),
        ("T153-GEOM-LIN-F50A150M10P00G08N4C+10L100-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c LIN-stress anchor US$ (extra=capture)"),
        ("T153-GEOM-LIN-F50A150M10P00G08N4C+10Q100-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c QUAD-stress anchor US$ (extra=capture)"),
        ("T153-GEOM-LIN-F50A150M10P00G08N4C+10Q100-L1", "GEOM NAV A150 p=0 n=4 c QUAD-stress L1 US$ (extra=capture)"),
        ("T153-GEOM-LIN-F50A175M10P00G08N4C+10Q100-W10L10BT9D20UT675", "GEOM NAV A175 p=0 n=4 c QUAD-stress anchor US$ (extra=capture)"),
        ("T153-GEOM-LIN-F50A150M10P00G08N4C+10F00-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c fixed anchor US$ (extra=saved)"),
        ("T153-GEOM-LIN-F50A150M10P00G08N4C+10Q100-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c QUAD anchor US$ (extra=saved)"),
        ("T153-MIN25-QUAD-F10A150M10P50G08N4C+10Q100-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 c QUAD BT9D15UT675 (extra=p90)"),
        ("T153-MIN25-QUAD-F10A150M10P50G08N4C+10Q100-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 c QUAD BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t153_c_estresse.csv: {', '.join(missing)} — re-run sim_t153_c_estresse.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: stress spread punishes daily turnover,")
    print("not the band; quote effective c (M4).")
    print("Decide with T26, T36, T90-T152, section-10.")



def print_t154_comparison():
    """Scenario 167 — T154 intermediate stress weight
    w=0.5, alpha < 2.

    Numbers come from ``sim_t154_c_estresse_w50.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, mean cbar = 10 bps with
    c_t = cbar*((1-w) + w*|r_t|/E|r|) (LIN) or
    cbar*((1-w) + w*r_t^2/E[r^2]) (QUAD), w in
    {0, 0.5 LIN, 0.5 QUAD}, plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G08), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). At w=0.5 the band
    advantage already widens (US$ 3,864 fixed to
    3,936 LIN and 3,904 QUAD median; paired gain
    +US$ 44/+64, positive in 64/72 and 55/72 cells);
    anchor NAV loss vs fixed is US$ 64/123 median,
    about half the w=1 loss of T153, i.e. effective
    c ~14/17 bps for the anchor at a 10 bps mean.
    Read back from ``results_t154_c_estresse_w50.csv``.
    Full analysis in ``teses-radicais/T154_c-estresse-w50.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 154).
    """
    print("\n== Scenario 167 — T154: stress c w=0.5, alpha < 2 ==")
    print("half stress weight already widens the band")
    print("advantage; absolute cost interpolates in w.")
    print("Source: sim_t154_c_estresse_w50.py /")
    print("results_t154_c_estresse_w50.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T154_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t154_c_estresse_w50.csv not found — run sim_t154_c_estresse_w50.py to generate it.")
        return
    wanted = [
        ("T154-GEOM-LIN-F50A150M10P00G08N4C+10F00-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c fixed anchor US$ (extra=capture)"),
        ("T154-GEOM-LIN-F50A150M10P00G08N4C+10L50-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c LIN w=.5 anchor US$ (extra=capture)"),
        ("T154-GEOM-LIN-F50A150M10P00G08N4C+10Q50-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c QUAD w=.5 anchor US$ (extra=capture)"),
        ("T154-GEOM-LIN-F50A150M10P00G08N4C+10Q50-L1", "GEOM NAV A150 p=0 n=4 c QUAD w=.5 L1 US$ (extra=capture)"),
        ("T154-GEOM-LIN-F50A175M10P00G08N4C+10Q50-W10L10BT9D20UT675", "GEOM NAV A175 p=0 n=4 c QUAD w=.5 anchor US$ (extra=capture)"),
        ("T154-GEOM-LIN-F50A150M10P00G08N4C+10F00-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c fixed anchor US$ (extra=saved)"),
        ("T154-GEOM-LIN-F50A150M10P00G08N4C+10Q50-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c QUAD w=.5 anchor US$ (extra=saved)"),
        ("T154-MIN25-QUAD-F10A150M10P50G08N4C+10Q50-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 c QUAD w=.5 BT9D15UT675 (extra=p90)"),
        ("T154-MIN25-QUAD-F10A150M10P50G08N4C+10Q50-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 c QUAD w=.5 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t154_c_estresse_w50.csv: {', '.join(missing)} — re-run sim_t154_c_estresse_w50.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: w=0.5 already widens the advantage;")
    print("quote effective c with w (M4).")
    print("Decide with T26, T36, T90-T153, section-10.")


def print_t155_comparison():
    """Scenario 168 — T155 w-curve for stress c on
    one seed, alpha < 2.

    Numbers come from ``sim_t155_c_estresse_curva_w.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, mean cbar = 10 bps with
    c_t = cbar*((1-w) + w*|r_t|/E|r|) (LIN) or
    cbar*((1-w) + w*r_t^2/E[r^2]) (QUAD), w in
    {0, 0.5 LIN, 1 LIN, 0.5 QUAD, 1 QUAD}, plus
    impact gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G08), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). On one seed the
    w-curve is nearly linear (paired gain
    +US$ 51/+84 LIN and +US$ 63/+112 QUAD at
    w=0.5/1, ratio 0.61/0.56 — the ~1/3 across the
    T153/T154 seeds was seed noise); anchor NAV
    loss vs fixed is US$ 58/144 (LIN) and
    US$ 136/288 (QUAD) median, i.e. effective c
    ~13/18 and ~18/26 bps for the anchor at a
    10 bps mean. Read back from
    ``results_t155_c_estresse_curva_w.csv``.
    Full analysis in ``teses-radicais/T155_c-estresse-curva-w.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 155).
    """
    print("\n== Scenario 168 — T155: stress c w-curve, alpha < 2 ==")
    print("same-seed w-curve is nearly linear;")
    print("quote effective c with w (M4).")
    print("Source: sim_t155_c_estresse_curva_w.py /")
    print("results_t155_c_estresse_curva_w.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T155_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t155_c_estresse_curva_w.csv not found — run sim_t155_c_estresse_curva_w.py to generate it.")
        return
    wanted = [
        ("T155-GEOM-LIN-F50A150M10P00G08N4C+10F00-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c fixed anchor US$ (extra=capture)"),
        ("T155-GEOM-LIN-F50A150M10P00G08N4C+10L50-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c LIN w=.5 anchor US$ (extra=capture)"),
        ("T155-GEOM-LIN-F50A150M10P00G08N4C+10L100-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c LIN w=1 anchor US$ (extra=capture)"),
        ("T155-GEOM-LIN-F50A150M10P00G08N4C+10Q50-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c QUAD w=.5 anchor US$ (extra=capture)"),
        ("T155-GEOM-LIN-F50A150M10P00G08N4C+10Q100-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c QUAD w=1 anchor US$ (extra=capture)"),
        ("T155-GEOM-LIN-F50A150M10P00G08N4C+10Q100-L1", "GEOM NAV A150 p=0 n=4 c QUAD w=1 L1 US$ (extra=capture)"),
        ("T155-GEOM-LIN-F50A175M10P00G08N4C+10Q100-W10L10BT9D20UT675", "GEOM NAV A175 p=0 n=4 c QUAD w=1 anchor US$ (extra=capture)"),
        ("T155-GEOM-LIN-F50A150M10P00G08N4C+10F00-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c fixed anchor US$ (extra=saved)"),
        ("T155-GEOM-LIN-F50A150M10P00G08N4C+10Q100-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c QUAD w=1 anchor US$ (extra=saved)"),
        ("T155-MIN25-QUAD-F10A150M10P50G08N4C+10Q100-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 c QUAD w=1 BT9D15UT675 (extra=p90)"),
        ("T155-MIN25-QUAD-F10A150M10P50G08N4C+10Q100-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 c QUAD w=1 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t155_c_estresse_curva_w.csv: {', '.join(missing)} — re-run sim_t155_c_estresse_curva_w.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))
    print("Read: w-curve nearly linear on one seed;")
    print("quote effective c with w (M4).")
    print("Decide with T26, T36, T90-T154, section-10.")


def print_t156_comparison():
    """Scenario 169 — T156 w in quarters for stress c
    on one seed, alpha < 2.

    Numbers come from ``sim_t156_c_estresse_w_quartos.py``
    (2,000 seeded synthetic 90-day AR(1) paths per
    duration shape at the same 30-day mean, sigma
    3.5%/day: pairs BT9D15, BT9D20 (anchor) and
    BT9D25 UT675, UT45 on BT9D20/BT9D25 and A75 on
    BT9D20, under LIN/QUAD correlated gas at Fbar
    US$ 10/50, mean cbar = 10 bps with
    c_t = cbar*((1-w) + w*|r_t|/E|r|) (LIN) or
    cbar*((1-w) + w*r_t^2/E[r^2]) (QUAD), w in
    {0, 0.25, 0.5, 0.75, 1} LIN/QUAD, plus impact
    gamma*m^(2-alpha)*NAV*x^alpha*(p+(1-p)/n^(alpha-1))
    with alpha in {1.5, 1.75} (A150/A175),
    gamma-equivalent 0.08 (G08), m = 10% of NAV,
    p in {0, 0.5} (P00/P50), n in {1, 4} slices;
    redundant cells not simulated, breakeven s* per
    extra slice derived per cell). In the quarters
    the w-curve follows the straight line point by
    point (paired gain +US$ 21/+45/+66/+93 LIN and
    +US$ 38/+78/+126/+158 QUAD at w=0.25/0.5/0.75/1,
    ratios 0.23/0.48/0.71 and 0.24/0.49/0.80 vs the
    linear 0.25/0.50/0.75); anchor NAV loss vs fixed
    is US$ 36/73/111/138 (LIN) and US$ 72/127/187/258
    (QUAD) median, i.e. effective c ~12/14/16/18 and
    ~14/17/20/24 bps for the anchor at a 10 bps mean.
    Read back from
    ``results_t156_c_estresse_w_quartos.csv``.
    Full analysis in ``teses-radicais/T156_c-estresse-w-quartos.md``;
    decision summary in ``DECISOES_TESES_1_4_7.md``
    (Tese 156).
    """
    print("\n== Scenario 169 — T156: stress c w in quarters, alpha < 2 ==")
    print("w-curve follows the straight line in the quarters;")
    print("quote effective c with w (M4).")
    print("Source: sim_t156_c_estresse_w_quartos.py /")
    print("results_t156_c_estresse_w_quartos.csv —")
    print("cross-referenced here, not recomputed.")
    try:
        with open(T156_RESULTS_PATH, newline="", encoding="utf-8") as f:
            rows = {}
            for r in csv.DictReader(f):
                key = (r.get("key") or "").strip()
                if key:
                    rows[key] = r
    except FileNotFoundError:
        print("results_t156_c_estresse_w_quartos.csv not found — run sim_t156_c_estresse_w_quartos.py to generate it.")
        return
    wanted = [
        ("T156-GEOM-LIN-F50A150M10P00G08N4C+10F00-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c fixed anchor US$ (extra=capture)"),
        ("T156-GEOM-LIN-F50A150M10P00G08N4C+10L25-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c LIN w=.25 anchor US$ (extra=capture)"),
        ("T156-GEOM-LIN-F50A150M10P00G08N4C+10L75-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c LIN w=.75 anchor US$ (extra=capture)"),
        ("T156-GEOM-LIN-F50A150M10P00G08N4C+10Q25-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c QUAD w=.25 anchor US$ (extra=capture)"),
        ("T156-GEOM-LIN-F50A150M10P00G08N4C+10Q75-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c QUAD w=.75 anchor US$ (extra=capture)"),
        ("T156-GEOM-LIN-F50A150M10P00G08N4C+10Q100-W10L10BT9D20UT675", "GEOM NAV A150 p=0 n=4 c QUAD w=1 anchor US$ (extra=capture)"),
        ("T156-GEOM-LIN-F50A150M10P00G08N4C+10Q100-L1", "GEOM NAV A150 p=0 n=4 c QUAD w=1 L1 US$ (extra=capture)"),
        ("T156-GEOM-LIN-F50A175M10P00G08N4C+10Q100-W10L10BT9D20UT675", "GEOM NAV A175 p=0 n=4 c QUAD w=1 anchor US$ (extra=capture)"),
        ("T156-GEOM-LIN-F50A150M10P00G08N4C+10F00-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c fixed anchor US$ (extra=saved)"),
        ("T156-GEOM-LIN-F50A150M10P00G08N4C+10Q100-W10L10BT9D20UT675BE", "GEOM breakeven s*/slice A150 c QUAD w=1 anchor US$ (extra=saved)"),
        ("T156-MIN25-QUAD-F10A150M10P50G08N4C+10Q100-W10L10BT9D15UT675M", "MIN25 maxdev A150 p=.5 c QUAD w=1 BT9D15UT675 (extra=p90)"),
        ("T156-MIN25-QUAD-F10A150M10P50G08N4C+10Q100-W10L10BT9D25UT675M", "MIN25 maxdev A150 p=.5 c QUAD w=1 BT9D25UT675 (extra=p90)"),
    ]
    missing = [k for k, _ in wanted if k not in rows]
    if missing:
        print(f"Missing rows in results_t156_c_estresse_w_quartos.csv: {', '.join(missing)} — re-run sim_t156_c_estresse_w_quartos.py.")
        return
    cols = ["valor_usd", "extra"]
    print(f"{'case':<46} | " + " | ".join(f"{c:>22}" for c in cols))
    print("-" * 120)
    for key, label in wanted:
        r = rows[key]
        print(f"{label:<46} | " + " | ".join(
            f"{float(r[c]):>22,.4f}" for c in cols))



USAGE = """Usage: python3 simulation/simulate.py [--summary]

  (no flag)   Run all 169 scenarios, print every table and save
              simulation/results.csv. This is the full evidence run.
  --summary   Print only the five core outcomes in plain language
              (about 20 lines, no file written). Start here.
  --help      Show this text.

Unknown flags are an error: they never silently start the full run.
"""


def print_summary():
    """Five core outcomes for a first-time or hurried reader.

    Computed with the same run_series model as the full run, so the
    numbers cannot drift from scenarios 1-4 and 6. The adopted design
    (USDC collateral, 1x short, weekly batch) has the same NAV path per
    epoch; these paths use daily steps to show the shape quickly.
    """
    sideways = [90_000.0]
    for _ in range(5):
        sideways.append(sideways[-1] * 1.10)
        sideways.append(sideways[-1] / 1.10)
    fall10 = [90_000.0]
    for _ in range(10):
        fall10.append(fall10[-1] * 0.90)
    cases = [
        ("BTC halves (90,000 -> 45,000)", [90_000.0, 45_000.0]),
        ("BTC rises 50% (90,000 -> 135,000)", [90_000.0, 135_000.0]),
        ("BTC doubles (90,000 -> 180,000)", [90_000.0, 180_000.0]),
        ("BTC sideways but volatile, 10 days, ends where it started", sideways),
        ("BTC falls 10% a day for 10 days", fall10),
    ]
    print("BTCDOWN in one screen (starting point: NAV US$ 90,000, DOWN US$ 100)")
    print("DOWN targets the opposite of BTC's move each epoch, before fees/funding.")
    print()
    for label, prices in cases:
        _, rows, *_ = run_series(label, prices)
        last = rows[-1]
        print(f"- {label}:")
        print(f"    DOWN US$ 100 -> US$ {last[3]:,.2f} "
              f"({(last[3] / 100.0 - 1) * 100:+.2f}%), NAV US$ {last[2]:,.2f}")
    print()
    print("Read it plainly: DOWN gains when BTC falls, loses when BTC rises,")
    print("decays in a volatile sideways market, and can go to zero on a")
    print("large rise inside one epoch. It is not savings and not audited;")
    print("no mainnet, no real money. Full evidence: run without --summary")
    print("(169 scenarios).")



def main():
    scenarios = []

    # Scenario 1 — 50% drop in 1 day (reference example)
    scenarios.append(run_series(
        "Scenario 1 — BTC 90,000 -> 45,000 (-50% in 1 day)",
        [90_000.0, 45_000.0],
    ))

    # Scenario 2 — 50% rise in 1 day (reference example)
    scenarios.append(run_series(
        "Scenario 2 — BTC 90,000 -> 135,000 (+50% in 1 day)",
        [90_000.0, 135_000.0],
    ))

    # Scenario 3 — sideways, volatile BTC: alternates +10% / -9.09%, returning to 90,000
    # every 2 days. Over 10 days BTC ends at 90,000, but the NAV falls (decay).
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99,000
        prices.append(prices[-1] / 1.10)        # -9.09% -> 90,000
    scenarios.append(run_series(
        "Scenario 3 — volatile sideways BTC for 10 days (ends at 90,000)",
        prices,
    ))

    # Scenario 4 — prolonged drop: -10% per day for 10 days
    prices = [90_000.0]
    for _ in range(10):
        prices.append(prices[-1] * 0.90)
    scenarios.append(run_series(
        "Scenario 4 — BTC falls 10% per day for 10 days",
        prices,
    ))

    # Scenario 5 — rise that would zero out without rebalancing, but does not zero with it
    # BTC +60% in one day and +60% in the next: without rebalancing, NAV = 2*90,000 - 230,400 < 0.
    # With daily rebalancing: day 1 NAV *0.40; day 2 NAV *0.40 again. That is the
    # GROSS model only: on a real perp the +60% day 1 already crosses the +50%
    # liquidation boundary (C1) and the short is liquidated — see scenario 21,
    # where the same path ends at a LIQ NAV of zero on day 1 instead of 14,400.
    scenarios.append(run_series(
        "Scenario 5 — BTC +60% per day for 2 days (more than doubles past 2x)",
        [90_000.0, 144_000.0, 230_400.0],
    ))

    # Scenario 6 — terminal case: BTC +100% in one day, no rebalance before the move.
    # NAV = 90,000 * (2 - 180,000/90,000) = 0. This is the documented terminal-vault
    # case from docs/RISKS.md §1: once the NAV zeroes, the vault cannot recover,
    # even if BTC falls back afterwards. Note the +100% is the model's floor:
    # on a real perp the short is liquidated at about +50% in one period (C1),
    # so the vault is already terminal long before +100% — see scenario 20.
    scenarios.append(run_series(
        "Scenario 6 — BTC 90,000 -> 180,000 (+100% in 1 day, NAV zero)",
        [90_000.0, 180_000.0],
    ))

    # Scenario 7 — same sideways prices as scenario 3, but the short pays
    # funding of 10 bps/day. Funding is charged on the 2x short notional,
    # so each day it costs 0.20% of the NAV at the start of the day — on top
    # of the volatility decay scenario 3 already shows.
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99,000
        prices.append(prices[-1] / 1.10)        # -9.09% -> 90,000
    scenarios.append(run_series(
        "Scenario 7 — volatile sideways BTC for 10 days, funding -10 bps/day",
        prices,
        funding_bps_per_day=-10.0,
    ))

    # Scenario 8 — same volatile sideways prices as scenario 3, but now the
    # full daily settlement is priced at Hyperliquid taker fees (0.045% per
    # side on the 2x notional = 0.18% of the NAV per day). The gross NAV is
    # unchanged (scenario 3); the NET NAV shows what the holder keeps after
    # paying to realize each day's PnL on a real perp.
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99,000
        prices.append(prices[-1] / 1.10)        # -9.09% -> 90,000
    scenarios.append(run_series(
        "Scenario 8 — volatile sideways BTC for 10 days, NET of full daily "
        "settlement at Hyperliquid taker fees (0.045%/side)",
        prices,
        costs={"position_fee_bps_per_side": 4.5},
    ))

    # Scenario 9 — same prolonged drop as scenario 4, NET of the same full
    # daily settlement. The drop is so large that the trade stays very
    # profitable net — the point is the comparison: the gross +159.37%
    # overstates the holder's return by the settlement cost paid each day.
    prices = [90_000.0]
    for _ in range(10):
        prices.append(prices[-1] * 0.90)
    scenarios.append(run_series(
        "Scenario 9 — BTC falls 10% per day for 10 days, NET of full daily "
        "settlement at Hyperliquid taker fees (0.045%/side)",
        prices,
        costs={"position_fee_bps_per_side": 4.5},
    ))

    # Scenario 10 — same volatile sideways prices as scenarios 3 and 8,
    # but the settlement is weekly (every 7 days) at Hyperliquid maker fees
    # (0.015% per side on the 2x notional = 0.06% of the NAV per settlement).
    # This is the Tese 3 side of the viability report: rebalance by
    # deviation / less often, with limit orders, instead of settling in full
    # every day at taker fees. Over 10 days only day 7 settles, so the drag
    # is one 0.06% charge instead of ten 0.18% charges. Note the 10-day
    # window only contains one weekly settlement — the annualized drag
    # (-3.1%/year) is the extrapolation of the per-settlement cost, checked
    # in the asserts below, not something the 10 days measure directly.
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99,000
        prices.append(prices[-1] / 1.10)        # -9.09% -> 90,000
    scenarios.append(run_series(
        "Scenario 10 — volatile sideways BTC for 10 days, NET of weekly "
        "settlement at Hyperliquid maker fees (0.015%/side)",
        prices,
        costs={"position_fee_bps_per_side": 1.5},
        settle_every_n_days=7,
    ))

    # Scenario 11 — same prices and maker fees as scenario 10, but settled
    # every day. The comparison isolates the frequency effect at the same
    # fee level: daily maker settlement compounds to about -19.7% per year,
    # weekly maker to about -3.1% — the two numbers the viability report
    # (Tese 3) claims. The 10-day drag here is ten 0.06% charges.
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99,000
        prices.append(prices[-1] / 1.10)        # -9.09% -> 90,000
    scenarios.append(run_series(
        "Scenario 11 — volatile sideways BTC for 10 days, NET of daily "
        "settlement at Hyperliquid maker fees (0.015%/side)",
        prices,
        costs={"position_fee_bps_per_side": 1.5},
    ))

    # Scenario 12 — same volatile sideways prices as scenario 3, but the
    # short RECEIVES funding of +3 bps/day on the 2x notional (+0.06% of the
    # NAV per day): the Hyperliquid baseline of the viability report's
    # Tese 5 (+21.9%/year simple). Funding is revenue here, not cost, so
    # the NAV must end ABOVE scenario 3's — the mirror image of scenario 7,
    # where the short paid funding and ended below scenario 3.
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99,000
        prices.append(prices[-1] / 1.10)        # -9.09% -> 90,000
    scenarios.append(run_series(
        "Scenario 12 — volatile sideways BTC for 10 days, funding +3 bps/day "
        "(Hyperliquid baseline, short receives)",
        prices,
        funding_bps_per_day=+3.0,
    ))

    # Scenario 13 — same prices and funding as scenario 12, NET of the
    # weekly maker settlement of scenario 10: the combined account of
    # Teses 3+5 (funding revenue minus the weekly settlement cost). Over
    # these 10 days the funding (+0.06%/day) more than pays the single
    # weekly 0.06% charge, so the NET NAV must end above scenario 3's
    # gross NAV — and above scenario 10's NET NAV, which had the same
    # settlement cost but no funding.
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99,000
        prices.append(prices[-1] / 1.10)        # -9.09% -> 90,000
    scenarios.append(run_series(
        "Scenario 13 — volatile sideways BTC for 10 days, funding +3 bps/day, "
        "NET of weekly settlement at Hyperliquid maker fees (0.015%/side)",
        prices,
        funding_bps_per_day=+3.0,
        costs={"position_fee_bps_per_side": 1.5},
        settle_every_n_days=7,
    ))

    # Scenario 14 — same prices, funding and weekly maker settlement as
    # scenario 13, plus the explicit rebalance fee of the viability
    # report's Tese 9 in its performance-fee form: 20% of the positive
    # funding received is diverted to the reserve instead of the NAV.
    # 20% of the +21.9%/year simple funding baseline is +4.38%/year into
    # the reserve, against a weekly maker cost of -3.1%/year — so the fee
    # more than funds the rebalance, and the holder keeps the other 80%
    # of the funding. The NET NAV must end below scenario 13's (the fee
    # takes a slice of the funding) but above scenario 10's (same
    # settlement cost, no funding at all), and the reserve must end above
    # the single weekly settlement cost of 51.29 — the fee paid for the
    # rebalance and left a surplus.
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99,000
        prices.append(prices[-1] / 1.10)        # -9.09% -> 90,000
    scenarios.append(run_series(
        "Scenario 14 — volatile sideways BTC for 10 days, funding +3 bps/day, "
        "NET of weekly settlement at Hyperliquid maker fees (0.015%/side), "
        "20% performance fee on funding received (Tese 9)",
        prices,
        funding_bps_per_day=+3.0,
        costs={"position_fee_bps_per_side": 1.5},
        settle_every_n_days=7,
        fees={"funding_perf_fee_pct": 20.0},
    ))

    # Scenario 15 — same prices, funding and weekly maker settlement as
    # scenario 13, plus the explicit rebalance fee in its annual-fee form:
    # 1%/year on the NAV, charged daily (1% / 365 per day). Over 10 days
    # that is only about 0.027% of the NAV — the fee is honest but small,
    # and the sizing is the point: over these 10 days the fee collects
    # US$ 22.64, about 44% of the single weekly settlement cost (51.29),
    # and annualized 1%/year funds only about a third of the -3.1%/year
    # weekly maker cost (1.0 / 3.1 = 0.32), so without funding revenue the
    # fee would have to be about 3.1%/year to fully pay for the rebalance.
    # The NET NAV must end just below scenario 13's (the fee's drag) and
    # above scenario 10's, and the reserve must be below the single weekly
    # settlement cost — not enough to pay for it alone.
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99,000
        prices.append(prices[-1] / 1.10)        # -9.09% -> 90,000
    scenarios.append(run_series(
        "Scenario 15 — volatile sideways BTC for 10 days, funding +3 bps/day, "
        "NET of weekly settlement at Hyperliquid maker fees (0.015%/side), "
        "1%/year annual fee on the NAV (Tese 9)",
        prices,
        funding_bps_per_day=+3.0,
        costs={"position_fee_bps_per_side": 1.5},
        settle_every_n_days=7,
        fees={"annual_fee_bps": 100.0},
    ))

    # Scenario 16 — the -50% day of scenario 1, but the short is only 0.8x
    # the NAV: the biggest short a spot loan can fund at an 80% LTV (Aave),
    # the viability report's Tese 6. The net exposure is +0.2x, so the token
    # LOSES 10% on the day BTC falls 50% — it does not invert. The mirror
    # case is checked inline below (a +50% day GAINS 10%, to 99,000):
    # a hedge that pays when BTC rises is a long, not an inverse token.
    scenarios.append(run_series(
        "Scenario 16 — BTC 90,000 -> 45,000 (-50% in 1 day), short only 0.8x "
        "(spot loan at 80% LTV, Tese 6)",
        [90_000.0, 45_000.0],
        short_multiple=0.8,
    ))

    # Scenario 17 — the same volatile sideways prices as scenario 3, with
    # the same 0.8x short. The real DOWN loses 8.77% on this path
    # (volatility decay of a -1x daily); the spot-loan version GAINS
    # 0.73% — each 2-day cycle multiplies the NAV by 1.02 x 0.9818 =
    # 1.00145, the decay of a +0.2x long running in reverse. Same path,
    # opposite sign: the loan hedge behaves like a small long position,
    # not like DOWN. This is the simulation's verdict on Tese 6: the
    # spot loan cannot replace the perp as the hedge, at any LTV below
    # 200% — and no lending venue offers that.
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99,000
        prices.append(prices[-1] / 1.10)        # -9.09% -> 90,000
    scenarios.append(run_series(
        "Scenario 17 — volatile sideways BTC for 10 days, short only 0.8x "
        "(spot loan at 80% LTV, Tese 6)",
        prices,
        short_multiple=0.8,
    ))

    # Scenario 18 — the same sideways idea as scenario 3, but at realistic
    # volatility: BTC alternates +2% / -1.96% for 30 days, returning to
    # 90,000 every 2 days. Scenario 3 swings +-10% every day — a
    # high-volatility regime, not a typical month — so its -8.77% in 10 days
    # (and the report's -24.1% a month extrapolated from it) overstates the
    # decay a holder should expect in ordinary conditions. At +-2% a day
    # (stylized: BTC realized volatility of roughly 40-60% a year is about
    # 2-3% a day) the same 30-day sideways window costs only about -1.17%.
    # The decay is real — it is the model, not the execution — but its size
    # scales with the square of the daily move, so the volatility regime
    # matters more than the horizon. Gross only, like scenario 3.
    prices = [90_000.0]
    for _ in range(15):
        prices.append(prices[-1] * 1.02)        # +2%    -> 91,800
        prices.append(prices[-1] / 1.02)        # -1.96% -> 90,000
    scenarios.append(run_series(
        "Scenario 18 — realistic-volatility sideways BTC for 30 days "
        "(alternates +2% / -1.96%, ends at 90,000)",
        prices,
    ))

    # Scenario 19 — the same realistic-volatility path as scenario 18, NET
    # of the FULL daily settlement cost stack: Hyperliquid taker fees
    # (0.045% per side) PLUS a borrow fee of 2 bps/day PLUS price impact of
    # 2 bps. Scenarios 8-9 priced only the position fee — the borrow and
    # impact parameters existed in the cost model but no scenario ever used
    # them, so the borrow fee was unmodeled in practice (adversarial review
    # finding C3). The 2 bps figures are illustrative sensitivity
    # parameters, not venue quotes — the point is that the model now prices
    # them: together they add 0.12% of the NAV per day on top of the 0.18%
    # taker cost, 0.30% per day in total, which compounds to -66.6% per
    # year if settled in full every day — worse than the -48.2% taker-only
    # figure. The funding baseline (+0.06%/day) does not cover it.
    prices = [90_000.0]
    for _ in range(15):
        prices.append(prices[-1] * 1.02)
        prices.append(prices[-1] / 1.02)
    scenarios.append(run_series(
        "Scenario 19 — realistic-volatility sideways BTC for 30 days, NET "
        "of full daily settlement: taker 0.045%/side + borrow 2 bps/day + "
        "price impact 2 bps",
        prices,
        costs={"position_fee_bps_per_side": 4.5, "borrow_bps_per_day": 2.0,
               "price_impact_bps": 2.0},
    ))

    # Scenario 20 — the +50% day of scenario 2, with the liquidation
    # boundary of a real perp (C1): the short loses 2x the move, so at
    # +50% the loss equals the whole margin and the position is
    # liquidated. The gross model still says NAV 45,000 (DOWN 50,
    # redemption 0.33 BTC) — that is the formula while the short is
    # alive — but the LIQ track is zero: on a real perp the +50% day is
    # terminal, and the reference example's +50% row is the model's
    # number only. The boundary is optimistic: maintenance margin and
    # liquidation fees pull it slightly below +50%.
    scenarios.append(run_series(
        "Scenario 20 — BTC 90,000 -> 135,000 (+50% in 1 day), LIQ of the "
        "short at the +50% liquidation boundary (C1)",
        [90_000.0, 135_000.0],
        liquidation_boundary=0.50,
    ))

    # Scenario 21 — the same path as scenario 5 (+60% a day for 2 days),
    # with the liquidation boundary: day 1 already rises +60%, past the
    # +50% boundary, so the short is liquidated on day 1 and the LIQ NAV
    # is zero from day 1 on — not 36,000 then 14,400. Scenario 5's -84%
    # is the gross model's number; on a real perp the loss is -100% on
    # day 1. This is the adversarial review's C1 case, now measured.
    scenarios.append(run_series(
        "Scenario 21 — BTC +60% per day for 2 days, LIQ of the short on "
        "day 1 at the +50% liquidation boundary (C1)",
        [90_000.0, 144_000.0, 230_400.0],
        liquidation_boundary=0.50,
    ))

    # Scenario 22 — the cliff's edge: BTC +45% in 1 day, just below the
    # boundary. The short loses 2 x 45% = 90% of the margin, so the
    # position survives with 10% of the margin to spare: gross and LIQ
    # NAV are both 49,500 (DOWN 55, redemption 0.3793 BTC). Five points
    # of rise separate keeping 55% of the NAV from keeping nothing — the
    # boundary is a cliff, not a slope. Together with scenario 20 it
    # brackets the boundary: +45% survives, +50% dies.
    scenarios.append(run_series(
        "Scenario 22 — BTC 90,000 -> 130,500 (+45% in 1 day), just below "
        "the +50% liquidation boundary (C1)",
        [90_000.0, 130_500.0],
        liquidation_boundary=0.50,
    ))

    # Scenario 23 — the intermediate point of the volatility ladder:
    # the same 30-day sideways idea as scenarios 3 and 18, but at +-5%
    # a day (alternates +5% / -4.76%, returning to 90,000 every 2 days).
    # Each 2-day cycle multiplies the NAV by (2 - 1.05) x (2 - 1/1.05) =
    # 0.95 x 1.0476 = 0.99524, so 15 cycles cost -6.91% — between
    # scenario 18's -1.17% at +-2% and scenario 3's -8.77% in 10 days at
    # +-10% (-24.06% a month extrapolated). The decay scales with the
    # square of the daily move, so the ladder is now measured at three
    # points: -1.17%, -6.91%, -24.06% a month. Gross only, like
    # scenarios 3 and 18.
    prices = [90_000.0]
    for _ in range(15):
        prices.append(prices[-1] * 1.05)        # +5%    -> 94,500
        prices.append(prices[-1] / 1.05)        # -4.76% -> 90,000
    scenarios.append(run_series(
        "Scenario 23 — intermediate-volatility sideways BTC for 30 days "
        "(alternates +5% / -4.76%, ends at 90,000)",
        prices,
    ))

    # Scenario 24 — the same intermediate-volatility path as scenario 23,
    # NET of the full daily settlement cost stack of scenario 19 (taker
    # 0.045% per side + borrow 2 bps/day + price impact 2 bps = 0.30% of
    # the NAV per day). The stack costs the same per day as on the +-2%
    # path, so the gap to scenario 19's NET NAV (81,276.09) is pure
    # volatility: the heavier decay at +-5% (-6.91% gross vs -1.17%)
    # takes the NET NAV to 76,535.21 (-14.96%). Over its 30 days the
    # +-5% path NET of the full stack loses more than the +-10% path
    # lost NET of taker-only costs in 10 days (-10.42%, scenario 8):
    # the longer horizon and the heavier stack outweigh the lighter
    # decay. The ladder's message, NET as well as gross: the volatility
    # regime, not the horizon, decides what a sideways month costs.
    prices = [90_000.0]
    for _ in range(15):
        prices.append(prices[-1] * 1.05)
        prices.append(prices[-1] / 1.05)
    scenarios.append(run_series(
        "Scenario 24 — intermediate-volatility sideways BTC for 30 days, "
        "NET of full daily settlement: taker 0.045%/side + borrow "
        "2 bps/day + price impact 2 bps",
        prices,
        costs={"position_fee_bps_per_side": 4.5, "borrow_bps_per_day": 2.0,
               "price_impact_bps": 2.0},
    ))

    # Scenario 25 — the USDC depeg stress case (M6, Tese 11): under the
    # USDC-collateral design the whole NAV is in USDC, so a depeg cuts
    # the NAV by the depeg itself, whatever BTC does. BTC is flat at
    # 90,000 for 10 days, so the gross NAV never moves — only the peg
    # does: 1.00 on days 0-1, 0.87 on days 2-8 (USDC's March 2023 low),
    # back to 1.00 from day 9. The PEG NAV falls 13% to 78,300 (DOWN 87,
    # redemption 0.87 BTC) for the seven depegged days and recovers in
    # full when the peg does — the loss is only realized by a holder who
    # redeems during the depeg. The venue is assumed to keep marking
    # USDC at $1.00 (as Hyperliquid does), so the short's margin is
    # untouched; if the venue marked to the depegged price the margin
    # would fall 13% too and the liquidation boundary would tighten —
    # a second-order effect, not modeled here.
    scenarios.append(run_series(
        "Scenario 25 — BTC flat at 90,000 for 10 days, USDC depegs to "
        "$0.87 on days 2-8 (March 2023 low) and repegs (M6, Tese 11)",
        [90_000.0] * 11,
        peg=[1.00, 1.00] + [0.87] * 7 + [1.00, 1.00],
    ))

    # Scenario 26 — the redemption-swap stress case (M6, Tese 11): under
    # the USDC-collateral design, redeeming in BTC means the vault
    # market-buys wBTC with USDC at exit. Same path as scenario 4 (BTC
    # -10% a day for 10 days, gross redemption 7.4388 BTC per 1
    # deposited BTC): the vault must buy 7.44x the deposited BTC on the
    # open market, in a crash, when liquidity is thinnest. At a 100 bps
    # stress impact the swap takes 1% of the NAV (US$ 2,334.37), so the
    # SWAP redemption is 7.3644 BTC — a 0.0744 BTC haircut, 2.48x the
    # 0.03 BTC the same 100 bps costs on scenario 1's 3 BTC redemption:
    # the cost scales with the redemption multiple. 100 bps is an
    # illustrative stress assumption, not a venue quote — at 10 bps the
    # redemption is 7.4313 BTC, at 500 bps 7.0668 BTC.
    prices = [90_000.0]
    for _ in range(10):
        prices.append(prices[-1] * 0.90)
    scenarios.append(run_series(
        "Scenario 26 — BTC falls 10% per day for 10 days, redemption "
        "swap of 100 bps at exit (M6, Tese 11)",
        prices,
        redemption_swap_bps=100.0,
    ))

    for name, rows, funding_bps, costs, settle_every, fees, short_mult, liq_boundary, peg, swap_bps in scenarios:
        print_scenario(name, rows, funding_bps, costs, settle_every, fees, short_mult, liq_boundary, peg, swap_bps)

    # Scenario 27 — T15 put vault comparison (cross-referenced from sim_t15_puts.py)
    print_t15_comparison()

    # Scenario 28 — T16 DLC vault comparison (cross-referenced from sim_t16_dlc.py)
    print_t16_comparison()

    # Scenario 29 — T17 monthly target comparison (cross-referenced from sim_t17_mensal.py)
    print_t17_comparison()

    # Scenario 30 — T18 signal rebalancing comparison (cross-referenced from sim_t18_sinal.py)
    print_t18_comparison()

    # Scenario 31 — path-correlated funding (M8 of the adversarial review)
    print_m8_correlated_funding()

    # Scenario 32 — T19 paired UP/DOWN vault (cross-referenced from sim_t19_pareado.py)
    print_t19_comparison()

    # Scenario 33 — T20 dated quarterly futures (cross-referenced from sim_t20_futuros.py)
    print_t20_comparison()

    # Scenario 34 — T21 volatility-target leverage (cross-referenced from sim_t21_vol.py)
    print_t21_comparison()

    # Scenario 35 — T22 collateral yield (cross-referenced from sim_t22_yield.py)
    print_t22_comparison()

    # Scenario 36 — T23 staggered tranches (cross-referenced from sim_t23_escalonado.py)
    print_t23_comparison()

    # Scenario 37 — T24 numeraire (cross-referenced from sim_t24_numerario.py)
    print_t24_comparison()

    # Scenario 38 — T25 smoothing reserve (cross-referenced from sim_t25_reserva.py)
    print_t25_comparison()

    # Scenario 39 — T26 price-band rebalancing (cross-referenced from sim_t26_banda.py)
    print_t26_comparison()

    # Scenario 40 — T27 multi-venue split (cross-referenced from sim_t27_multivenue.py)
    print_t27_comparison()

    # Scenario 41 — T28 lending-loop short (cross-referenced from sim_t28_emprestimo.py)
    print_t28_comparison()

    # Scenario 42 — T29 funding-gated exposure (cross-referenced from sim_t29_funding_gate.py)
    print_t29_comparison()

    # Scenario 43 — T30 swing pricing (cross-referenced from sim_t30_swing.py)
    print_t30_comparison()

    # Scenario 44 — T31 front-running (cross-referenced from sim_t31_frontrun.py)
    print_t31_comparison()

    # Scenario 45 — T32 inverse contract (cross-referenced from sim_t32_inverso.py)
    print_t32_comparison()

    # Scenario 46 — T33 contingent recapitalisation (cross-referenced from sim_t33_recap.py)
    print_t33_comparison()

    # Scenario 47 — T34 anchor reference price (cross-referenced from sim_t34_ancora.py)
    print_t34_comparison()

    # Scenario 48 — T35 keeper liveness (cross-referenced from sim_t35_keeper.py)
    print_t35_comparison()

    # Scenario 49 — T36 asymmetric re-anchor (cross-referenced from sim_t36_assimetrica.py)
    print_t36_comparison()

    # Scenario 50 — T37 transient cohorts (cross-referenced from sim_t37_coortes.py)
    print_t37_comparison()

    # Scenario 51 — T38 composability loop (cross-referenced from sim_t38_loop.py)
    print_t38_comparison()

    # Scenario 52 — T39 portfolio hedge (cross-referenced from sim_t39_hedge.py)
    print_t39_comparison()

    # Scenario 53 — T40 secondary discount (cross-referenced from sim_t40_desconto.py)
    print_t40_comparison()

    # Scenario 54 — T41 multi-asset basket (cross-referenced from sim_t41_cesta.py)
    print_t41_comparison()

    # Scenario 55 — T42 run under impairment (cross-referenced from sim_t42_corrida.py)
    print_t42_comparison()

    # Scenario 56 — T43 capacity / mint cap (cross-referenced from sim_t43_capacidade.py)
    print_t43_comparison()

    # Scenario 57 — T44 ADL forced close (cross-referenced from sim_t44_adl.py)
    print_t44_comparison()

    # Scenario 58 — T45 mixed collateral (cross-referenced from sim_t45_colateral_misto.py)
    print_t45_comparison()

    # Scenario 59 — T46 junior first-loss tranche (cross-referenced from sim_t46_tranche_junior.py)
    print_t46_comparison()

    # Scenario 60 — T47 mark/index basis (cross-referenced from sim_t47_basis_mark.py)
    print_t47_comparison()

    # Scenario 61 — T48 proof of hedge (cross-referenced from sim_t48_prova_hedge.py)
    print_t48_comparison()

    # Scenario 62 — T49 stale oracle (cross-referenced from sim_t49_oraculo_parado.py)
    print_t49_comparison()

    # Scenario 63 — T50 bridge / trapped margin (cross-referenced from sim_t50_ponte_margem.py)
    print_t50_comparison()

    # Scenario 64 — T51 maintenance margin (cross-referenced from sim_t51_margem_manutencao.py)
    print_t51_comparison()

    # Scenario 65 — T52 direct transfer / donation (cross-referenced from sim_t52_doacao_direta.py)
    print_t52_comparison()

    # Scenario 66 — T53 fixed cost per lot / minimum NAV (cross-referenced from sim_t53_custo_fixo_keeper.py)
    print_t53_comparison()

    # Scenario 67 — T54 collateral depeg x BTC move (cross-referenced from sim_t54_depeg_colateral.py)
    print_t54_comparison()

    # Scenario 68 — T55 issuer freeze of collateral (cross-referenced from sim_t55_congelamento_emissor.py)
    print_t55_comparison()

    # Scenario 69 — T56 ancillary rights on the backing (cross-referenced from sim_t56_direitos_acessorios.py)
    print_t56_comparison()

    # Scenario 70 — T57 venue migration window (cross-referenced from sim_t57_migracao_venue.py)
    print_t57_comparison()

    # Scenario 71 — T58 compromised owner key (cross-referenced from sim_t58_chave_owner.py)
    print_t58_comparison()

    # Scenario 72 — T59 lost DOWN / ghost supply (cross-referenced from sim_t59_down_perdido.py)
    print_t59_comparison()

    # Scenario 73 — T60 denomination drift (cross-referenced from sim_t60_denominacao.py)
    print_t60_comparison()

    # Scenario 74 — T61 anchor phase (cross-referenced from sim_t61_fase_ancora.py)
    print_t61_comparison()

    # Scenario 75 — T62 secondary liquidity (cross-referenced from sim_t62_liquidez_amm.py)
    print_t62_comparison()

    # Scenario 76 — T63 fee splitting (cross-referenced from sim_t63_fatiamento_taxa.py)
    print_t63_comparison()

    # Scenario 77 — T64 oracle error inside the band (cross-referenced from sim_t64_erro_oraculo_fronteira.py)
    print_t64_comparison()

    # Scenario 78 — T65 zombie vault (cross-referenced from sim_t65_vault_zumbi.py)
    print_t65_comparison()

    # Scenario 79 — T66 rebalance-flow feedback (cross-referenced from sim_t66_realimentacao_fluxo.py)
    print_t66_comparison()

    # Scenario 80 — T67 governance on an elastic supply (cross-referenced from sim_t67_governanca_supply_elastico.py)
    print_t67_comparison()

    # Scenario 81 — T68 DOWN as collateral / recursive loop (cross-referenced from sim_t68_down_colateral_loop.py)
    print_t68_comparison()

    # Scenario 82 — T69 future-revenue hedge (cross-referenced from sim_t69_hedge_receita.py)
    print_t69_comparison()

    # Scenario 83 — T70 BTC+DOWN 50/50 synthetic dollar (cross-referenced from sim_t70_dolar_sintetico.py)
    print_t70_comparison()

    # Scenario 84 — T71 cross-hedge altcoin with DOWN (cross-referenced from sim_t71_hedge_cruzado.py)
    print_t71_comparison()

    # Scenario 85 — T72 DOWN as short variance (cross-referenced from sim_t72_variancia.py)
    print_t72_comparison()

    # Scenario 86 — T73 Kelly position size (cross-referenced from sim_t73_kelly.py)
    print_t73_comparison()

    # Scenario 87 — T74 anti-liquidation reserve (cross-referenced from sim_t74_reserva_antiliquidacao.py)
    print_t74_comparison()

    # Scenario 88 — T75 DOWN as CDP collateral (cross-referenced from sim_t75_down_cdp.py)
    print_t75_comparison()

    # Scenario 89 — T76 short DOWN leveraged long (cross-referenced from sim_t76_short_down.py)
    print_t76_comparison()

    # Scenario 90 — T77 DCA into DOWN (cross-referenced from sim_t77_dca_down.py)
    print_t77_comparison()

    # Scenario 91 — T78 holder exit rules (cross-referenced from sim_t78_regras_saida.py)
    print_t78_comparison()

    # Scenario 92 — T79 LP in an AMM (cross-referenced from sim_t79_lp_amm.py)
    print_t79_comparison()

    # Scenario 93 — T80 staking the fees (cross-referenced from sim_t80_staking_taxas.py)
    print_t80_comparison()

    # Scenario 94 — T81 DOWN vs bought put (cross-referenced from sim_t81_down_vs_put.py)
    print_t81_comparison()

    # Scenario 95 — T82 DOWN vs direct perp short (cross-referenced from sim_t82_down_vs_perp.py)
    print_t82_comparison()

    # Scenario 96 — T83 DOWN + bought call (cross-referenced from sim_t83_down_call.py)
    print_t83_comparison()

    # Scenario 97 — T84 collar on DOWN (cross-referenced from sim_t84_collar.py)
    print_t84_comparison()

    # Scenario 98 — T85 DOWN + bought straddle (cross-referenced from sim_t85_down_straddle.py)
    print_t85_comparison()

    # Scenario 99 — T86 DOWN + bought strangle (cross-referenced from sim_t86_down_strangle.py)
    print_t86_comparison()

    # Scenario 100 — T87 DOWN + sold strangle (cross-referenced from sim_t87_down_strangle_vendido.py)
    print_t87_comparison()

    # Scenario 101 — T88 DOWN + iron condor (cross-referenced from sim_t88_iron_condor.py)
    print_t88_comparison()

    # Scenario 102 — T89 DOWN + asymmetric wings (cross-referenced from sim_t89_asas_assimetricas.py)
    print_t89_comparison()

    # Scenario 103 — T90 reset frequency (cross-referenced from sim_t90_frequencia_reset.py)
    print_t90_comparison()

    # Scenario 104 — T91 partial reset (cross-referenced from sim_t91_reset_parcial.py)
    print_t91_comparison()

    # Scenario 105 — T92 asymmetric lambda (cross-referenced from sim_t92_lambda_assimetrico.py)
    print_t92_comparison()

    # Scenario 106 — T93 lambda under mixed returns (cross-referenced from sim_t93_lambda_misto.py)
    print_t93_comparison()

    # Scenario 107 — T94 lambda under autocorrelation (cross-referenced from sim_t94_lambda_autocorrelacao.py)
    print_t94_comparison()

    # Scenario 108 — T95 adaptive lambda (cross-referenced from sim_t95_lambda_adaptativo.py)
    print_t95_comparison()

    # Scenario 109 — T96 continuous lambda (cross-referenced from sim_t96_lambda_continuo.py)
    print_t96_comparison()

    # Scenario 110 — T97 short-ramp lambda (cross-referenced from sim_t97_lambda_rampa.py)
    print_t97_comparison()

    # Scenario 111 — T98 fine ramp and window 60 (cross-referenced from sim_t98_rampa_janela.py)
    print_t98_comparison()

    # Scenario 112 — T99 dual window (cross-referenced from sim_t99_janela_dupla.py)
    print_t99_comparison()

    # Scenario 113 — T100 Markov switching (cross-referenced from sim_t100_troca_markov.py)
    print_t100_comparison()

    # Scenario 114 — T101 asymmetric durations (cross-referenced from sim_t101_duracoes_assimetricas.py)
    print_t101_comparison()

    # Scenario 115 — T102 duration shape (cross-referenced from sim_t102_forma_duracao.py)
    print_t102_comparison()

    # Scenario 116 — T103 short window (cross-referenced from sim_t103_janela_curta.py)
    print_t103_comparison()

    # Scenario 117 — T104 minimum window, wide ramp (cross-referenced from sim_t104_janela_minima.py)
    print_t104_comparison()

    # Scenario 118 — T105 turnover cost priced (cross-referenced from sim_t105_custo_giro.py)
    print_t105_comparison()

    # Scenario 119 — T106 fixed cost per call (cross-referenced from sim_t106_custo_fixo.py)
    print_t106_comparison()

    # Scenario 120 — T107 combined cost, banded oracle (cross-referenced from sim_t107_custo_combinado.py)
    print_t107_comparison()

    # Scenario 121 — T108 band on delta deviation (cross-referenced from sim_t108_banda_delta.py)
    print_t108_comparison()

    # Scenario 122 — T109 volatility-correlated gas (cross-referenced from sim_t109_gas_correlacionado.py)
    print_t109_comparison()

    # Scenario 123 — T110 waiting for gas to fall (cross-referenced from sim_t110_espera_gas.py)
    print_t110_comparison()

    # Scenario 124 — T111 waiting threshold/cap grid (cross-referenced from sim_t111_limiar_teto_espera.py)
    print_t111_comparison()

    # Scenario 125 — T112 threshold below 1.0x (cross-referenced from sim_t112_limiar_baixo_espera.py)
    print_t112_comparison()

    # Scenario 126 — T113 wide band, matched calls (cross-referenced from sim_t113_banda_larga_casada.py)
    print_t113_comparison()

    # Scenario 127 — T114 extreme width + waiting (cross-referenced from sim_t114_largura_extrema_espera.py)
    print_t114_comparison()

    # Scenario 128 — T115 wide band + deviation cap (cross-referenced from sim_t115_banda_teto_desvio.py)
    print_t115_comparison()

    # Scenario 129 — T116 full reset on cap trigger (cross-referenced from sim_t116_reset_teto.py)
    print_t116_comparison()

    # Scenario 130 — T117 reinforced partial reset on cap (cross-referenced from sim_t117_reset_parcial_teto.py)
    print_t117_comparison()

    # Scenario 131 — T118 low/adaptive lambda floor on cap (cross-referenced from sim_t118_piso_baixo_adaptativo.py)
    print_t118_comparison()

    # Scenario 132 — T119 fine adaptive residual on cap (cross-referenced from sim_t119_residuo_adaptativo_fino.py)
    print_t119_comparison()

    # Scenario 133 — T120 reinforcement also on band (cross-referenced from sim_t120_reforco_banda.py)
    print_t120_comparison()

    # Scenario 134 — T121 band width with reinforcement (cross-referenced from sim_t121_largura_reforco.py)
    print_t121_comparison()

    # Scenario 135 — T122 cap != 20% at extreme widths (cross-referenced from sim_t122_teto_extremos.py)
    print_t122_comparison()

    # Scenario 136 — T123 adaptive residual also on band (cross-referenced from sim_t123_residuo_banda.py)
    print_t123_comparison()

    # Scenario 137 — T124 absolute residual target (cross-referenced from sim_t124_residuo_absoluto.py)
    print_t124_comparison()

    # Scenario 138 — T125 absolute target on cap only (cross-referenced from sim_t125_residuo_absoluto_teto.py)
    print_t125_comparison()

    # Scenario 139 — T126 cap != 20% with absolute target (cross-referenced from sim_t126_teto_alvo_absoluto.py)
    print_t126_comparison()

    # Scenario 140 — T127 proportional cost c off 10 bps (cross-referenced from sim_t127_custo_proporcional.py)
    print_t127_comparison()

    # Scenario 141 — T128 superlinear impact in trade size (cross-referenced from sim_t128_impacto_superlinear.py)
    print_t128_comparison()

    # Scenario 142 — T129 slicing/TWAP inside the call (cross-referenced from sim_t129_fracionamento_twap.py)
    print_t129_comparison()

    # Scenario 143 — T130 permanent vs temporary impact (cross-referenced from sim_t130_impacto_permanente.py)
    print_t130_comparison()

    # Scenario 144 — T131 square-root (Almgren) impact (cross-referenced from sim_t131_impacto_raiz.py)
    print_t131_comparison()

    # Scenario 145 — T132 square-root impact match point (cross-referenced from sim_t132_casamento_raiz.py)
    print_t132_comparison()
    # Scenario 146 — T133 impact exponent between 3/2 and 2 (cross-referenced from sim_t133_expoente_impacto.py)
    print_t133_comparison()
    # Scenario 147 — T134 permanent impact under alpha < 2 (cross-referenced from sim_t134_permanente_expoente.py)
    print_t134_comparison()
    # Scenario 148 — T135 fine p under alpha < 2 (cross-referenced from sim_t135_p_fino.py)
    print_t135_comparison()
    # Scenario 149 — T136 match point m under alpha < 2 (cross-referenced from sim_t136_casamento_alfa.py)
    print_t136_comparison()
    # Scenario 150 — T137 gamma level under alpha < 2 (cross-referenced from sim_t137_gamma_alfa.py)
    print_t137_comparison()
    # Scenario 151 — T138 n=8 slices under alpha < 2 (cross-referenced from sim_t138_n8_alfa.py)
    print_t138_comparison()
    # Scenario 152 — T139 n=16 slices under alpha < 2 (cross-referenced from sim_t139_n16_alfa.py)
    print_t139_comparison()
    # Scenario 153 — T140 fine gamma under alpha < 2 (cross-referenced from sim_t140_gamma_fino.py)
    print_t140_comparison()
    # Scenario 154 — T141 n=32 slices under alpha < 2 (cross-referenced from sim_t141_n32_alfa.py)
    print_t141_comparison()
    # Scenario 155 — T142 m x gamma interaction under alpha < 2 (cross-referenced from sim_t142_interacao_m_gamma.py)
    print_t142_comparison()
    # Scenario 156 — T143 fine p under gamma != 0.08 (cross-referenced from sim_t143_p_fino_gamma.py)
    print_t143_comparison()
    # Scenario 157 — T144 n=64 slices under alpha < 2 (cross-referenced from sim_t144_n64_alfa.py)
    print_t144_comparison()
    # Scenario 158 — T145 gamma below 0.02 under alpha < 2 (cross-referenced from sim_t145_gamma_baixo.py)
    print_t145_comparison()
    # Scenario 159 — T146 fine p under m != 10% (p x m interaction) under alpha < 2 (cross-referenced from sim_t146_p_fino_m.py)
    print_t146_comparison()
    # Scenario 160 — T147 very low gamma (below 0.005) under alpha < 2 (cross-referenced from sim_t147_gamma_muito_baixo.py)
    print_t147_comparison()
    # Scenario 161 — T148 fine m (7.5%/15%) under gamma != 0.08, alpha < 2 (cross-referenced from sim_t148_m_fino_gamma.py)
    print_t148_comparison()
    # Scenario 162 — T149 gamma=0 exact under alpha < 2 (cross-referenced from sim_t149_gamma_zero.py)
    print_t149_comparison()
    # Scenario 163 — T150 n=128 slices under alpha < 2 (cross-referenced from sim_t150_n128_alfa.py)
    print_t150_comparison()
    # Scenario 164 — T151 maker rebate c<0 under alpha < 2 (cross-referenced from sim_t151_rebate_maker.py)
    print_t151_comparison()
    # Scenario 165 — T152 high taker c 25/50bps under alpha < 2 (cross-referenced from sim_t152_c_taker_alto.py)
    print_t152_comparison()
    # Scenario 166 — T153 stress-correlated c under alpha < 2 (cross-referenced from sim_t153_c_estresse.py)
    print_t153_comparison()
    # Scenario 167 — T154 stress c w=0.5 under alpha < 2 (cross-referenced from sim_t154_c_estresse_w50.py)
    print_t154_comparison()
    # Scenario 168 — T155 stress c w-curve under alpha < 2 (cross-referenced from sim_t155_c_estresse_curva_w.py)
    print_t155_comparison()
    # Scenario 169 — T156 stress c w in quarters under alpha < 2 (cross-referenced from sim_t156_c_estresse_w_quartos.py)
    print_t156_comparison()

    # Save results.csv (one file, all series)
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "day", "btc_price_usd", "nav_usd", "down_price_usd",
                    "redeem_btc_per_1_btc_deposited", "funding_bps_per_day",
                    "net_nav_usd", "net_down_price_usd",
                    "net_redeem_btc_per_1_btc_deposited",
                    "settle_every_n_days", "annual_fee_bps",
                    "funding_perf_fee_pct", "reserve_usd", "short_multiple",
                    "liq_nav_usd", "liq_down_price_usd",
                    "liq_redeem_btc_per_1_btc_deposited",
                    "liquidation_boundary",
                    "peg_nav_usd", "peg_down_price_usd",
                    "peg_redeem_btc_per_1_btc_deposited", "usdc_peg_usd",
                    "swap_nav_usd", "swap_down_price_usd",
                    "swap_redeem_btc_per_1_btc_deposited",
                    "redemption_swap_bps"])
        for name, rows, funding_bps, costs, settle_every, fees, short_mult, liq_boundary, peg, swap_bps in scenarios:
            for day, price, nav, down, redeem, net_nav, net_down, net_redeem, reserve, liq_nav, peg_nav, swap_nav in rows:
                w.writerow([name, day, f"{price:.2f}", f"{nav:.2f}",
                            f"{down:.2f}", f"{redeem:.6f}", f"{funding_bps:.2f}",
                            f"{net_nav:.2f}", f"{net_down:.2f}", f"{net_redeem:.6f}",
                            settle_every if costs else "",
                            fees.get("annual_fee_bps", "") if fees else "",
                            fees.get("funding_perf_fee_pct", "") if fees else "",
                            f"{reserve:.2f}", f"{short_mult:.1f}",
                            f"{liq_nav:.2f}", f"{liq_nav / SUPPLY:.2f}",
                            f"{liq_nav / price if price else 0.0:.6f}",
                            f"{liq_boundary:.2f}" if liq_boundary is not None else "",
                            f"{peg_nav:.2f}", f"{peg_nav / SUPPLY:.2f}",
                            f"{peg_nav / price if price else 0.0:.6f}",
                            f"{peg[day]:.2f}" if peg is not None else "",
                            f"{swap_nav:.2f}", f"{swap_nav / SUPPLY:.2f}",
                            f"{swap_nav / price if price else 0.0:.6f}",
                            f"{swap_bps:.1f}" if swap_bps else ""])

    print(f"\nResults saved to {RESULTS_PATH}")

    # Consistency check against the reference example (fails if it diverges)
    _, r1, _, _, _, _, _, _, _, _ = scenarios[0]
    _, r2, _, _, _, _, _, _, _, _ = scenarios[1]
    assert abs(r1[-1][2] - 135_000.0) < 0.01, f"NAV scenario 1: {r1[-1][2]}"
    assert abs(r1[-1][3] - 150.0) < 0.01, f"DOWN scenario 1: {r1[-1][3]}"
    assert abs(r1[-1][4] - 3.0) < 1e-9, f"redemption scenario 1: {r1[-1][4]}"
    assert abs(r2[-1][2] - 45_000.0) < 0.01, f"NAV scenario 2: {r2[-1][2]}"
    assert abs(r2[-1][3] - 50.0) < 0.01, f"DOWN scenario 2: {r2[-1][3]}"
    assert abs(r2[-1][4] - 1.0 / 3.0) < 1e-9, f"redemption scenario 2: {r2[-1][4]}"
    # Terminal case: a +100% move in one period zeroes the NAV (whitepaper §5 table).
    _, r6, _, _, _, _, _, _, _, _ = scenarios[5]
    assert r6[-1][2] == 0.0, f"NAV scenario 6: {r6[-1][2]}"
    assert r6[-1][3] == 0.0, f"DOWN scenario 6: {r6[-1][3]}"
    assert r6[-1][4] == 0.0, f"redemption scenario 6: {r6[-1][4]}"
    # Funding case: same prices as scenario 3, so the NAV must end lower
    # than scenario 3 (funding paid erodes it on top of volatility decay).
    _, r3, _, _, _, _, _, _, _, _ = scenarios[2]
    _, r7, _, _, _, _, _, _, _, _ = scenarios[6]
    assert r7[-1][2] < r3[-1][2], f"NAV scenario 7 ({r7[-1][2]}) not below scenario 3 ({r3[-1][2]})"
    assert abs(r7[-1][2] - 80_460.42) < 0.01, f"NAV scenario 7: {r7[-1][2]}"
    assert abs(r7[-1][3] - 89.40) < 0.01, f"DOWN scenario 7: {r7[-1][3]}"
    assert abs(r7[-1][4] - 0.8940) < 1e-4, f"redemption scenario 7: {r7[-1][4]}"
    # Net-cost cases: same prices as scenarios 3 and 4, so the gross NAV
    # must be identical and the net NAV strictly lower every day after day 0.
    _, r8, _, _, _, _, _, _, _, _ = scenarios[7]
    _, r4, _, _, _, _, _, _, _, _ = scenarios[3]
    _, r9, _, _, _, _, _, _, _, _ = scenarios[8]
    assert all(r8[d][2] == r3[d][2] for d in range(len(r3))), "gross NAV scenario 8 != scenario 3"
    assert all(r9[d][2] == r4[d][2] for d in range(len(r4))), "gross NAV scenario 9 != scenario 4"
    assert all(r8[d][5] < r8[d][2] for d in range(1, len(r8))), "net NAV scenario 8 not below gross"
    assert all(r9[d][5] < r9[d][2] for d in range(1, len(r9))), "net NAV scenario 9 not below gross"
    # Worked by hand, day 1 of scenario 8: BTC +10% moves the NAV
    # 90,000 -> 81,000, then the full settlement costs 0.18% of the NAV at
    # the start of the day (2 x 90,000 x 2 x 0.045% = 162), leaving 80,838.00.
    # Day 2: BTC -9.09% moves it 80,838.00 -> 88,186.91, then the settlement
    # costs 0.18% of 80,838.00 (= 145.51), leaving 88,041.40.
    assert abs(r8[1][5] - 80_838.00) < 0.01, f"NET NAV scenario 8 day 1: {r8[1][5]}"
    assert abs(r8[2][5] - 88_041.40) < 0.01, f"NET NAV scenario 8 day 2: {r8[2][5]}"
    # Worked by hand, day 1 of scenario 9: BTC -10% moves the NAV
    # 90,000 -> 99,000, then the settlement costs 162, leaving 98,838.00.
    assert abs(r9[1][5] - 98_838.00) < 0.01, f"NET NAV scenario 9 day 1: {r9[1][5]}"
    # Final net values, cross-checked with an independent Decimal computation
    # (same recurrence, separate implementation): scenario 8 ends at a NET
    # NAV of 80,624.06 (-10.42% vs -8.77% gross) and scenario 9 at a NET NAV
    # of 229,644.95 (+155.16% vs +159.37% gross).
    assert abs(r8[-1][5] - 80_624.06) < 0.01, f"NET NAV scenario 8 final: {r8[-1][5]}"
    assert abs(r8[-1][6] - 89.58) < 0.01, f"NET DOWN scenario 8 final: {r8[-1][6]}"
    assert abs(r8[-1][7] - 0.8958) < 1e-4, f"NET redemption scenario 8 final: {r8[-1][7]}"
    assert abs(r9[-1][5] - 229_644.95) < 0.01, f"NET NAV scenario 9 final: {r9[-1][5]}"
    assert abs(r9[-1][6] - 255.16) < 0.01, f"NET DOWN scenario 9 final: {r9[-1][6]}"
    assert abs(r9[-1][7] - 7.3179) < 1e-4, f"NET redemption scenario 9 final: {r9[-1][7]}"
    # Full-settlement cost model: 0.18% of the NAV per day compounds to
    # -48.2% per year — the viability report's headline number.
    assert abs((1 - 0.0018) ** 365 - 1 - (-0.482)) < 0.001, "annualized drag != -48.2%"
    assert abs(daily_settlement_cost_usd(90_000.0, position_fee_bps_per_side=4.5) - 162.0) < 1e-9
    assert abs(daily_settlement_cost_usd(90_000.0, position_fee_bps_per_side=6.0) - 216.0) < 1e-9
    assert abs(daily_settlement_cost_usd(90_000.0, position_fee_bps_per_side=1.5) - 54.0) < 1e-9
    # Maker settlement frequency (Tese 3): same prices as scenario 3, so
    # the gross NAV of scenarios 10 and 11 must be identical to it.
    _, r10, _, _, _, _, _, _, _, _ = scenarios[9]
    _, r11, _, _, _, _, _, _, _, _ = scenarios[10]
    assert all(r10[d][2] == r3[d][2] for d in range(len(r3))), "gross NAV scenario 10 != scenario 3"
    assert all(r11[d][2] == r3[d][2] for d in range(len(r3))), "gross NAV scenario 11 != scenario 3"
    # Weekly settlement: no charge before day 7, so the net NAV equals the
    # gross NAV on days 1-6 and drops below it from day 7 on. Daily maker
    # settlement: the net NAV is below the gross one every day after day 0.
    assert all(r10[d][5] == r10[d][2] for d in range(1, 7)), "net NAV scenario 10 charged before day 7"
    assert all(r10[d][5] < r10[d][2] for d in range(7, len(r10))), "net NAV scenario 10 not below gross from day 7"
    assert all(r11[d][5] < r11[d][2] for d in range(1, len(r11))), "net NAV scenario 11 not below gross"
    # Worked by hand, day 7 of scenario 10: the net NAV at the start of the
    # day is 85,179.62; BTC +10% moves it to 76,661.66, then the single
    # weekly settlement costs 0.06% of 85,179.62 (= 51.11), leaving
    # 76,610.55. Day 1 of scenario 11: 90,000 -> 81,000, minus 0.06% of
    # 90,000 (= 54.00), leaving 80,946.00.
    assert abs(r10[7][5] - 76_610.55) < 0.01, f"NET NAV scenario 10 day 7: {r10[7][5]}"
    assert abs(r11[1][5] - 80_946.00) < 0.01, f"NET NAV scenario 11 day 1: {r11[1][5]}"
    # Final net values, cross-checked with an independent Decimal computation
    # (same recurrence, separate implementation): scenario 10 ends at a NET
    # NAV of 82,055.60 (-8.83% vs -8.77% gross) and scenario 11 at a NET NAV
    # of 81,612.20 (-9.32% vs -8.77% gross) — ten daily maker charges cost
    # about 9x the single weekly one over these 10 days.
    assert abs(r10[-1][5] - 82_055.60) < 0.01, f"NET NAV scenario 10 final: {r10[-1][5]}"
    assert abs(r10[-1][6] - 91.17) < 0.01, f"NET DOWN scenario 10 final: {r10[-1][6]}"
    assert abs(r10[-1][7] - 0.9117) < 1e-4, f"NET redemption scenario 10 final: {r10[-1][7]}"
    assert abs(r11[-1][5] - 81_612.20) < 0.01, f"NET NAV scenario 11 final: {r11[-1][5]}"
    assert abs(r11[-1][6] - 90.68) < 0.01, f"NET DOWN scenario 11 final: {r11[-1][6]}"
    assert abs(r11[-1][7] - 0.9068) < 1e-4, f"NET redemption scenario 11 final: {r11[-1][7]}"
    # Annualized drag of a 0.06% per-settlement charge: weekly (365/7
    # settlements a year) compounds to -3.1% and daily to -19.7% — the two
    # numbers the viability report's Tese 3 claims. Both verified here.
    assert abs((1 - 0.0006) ** (365 / 7) - 1 - (-0.031)) < 0.001, "weekly maker drag != -3.1%"
    assert abs((1 - 0.0006) ** 365 - 1 - (-0.197)) < 0.001, "daily maker drag != -19.7%"
    # Positive funding (Tese 5): scenario 12 has no costs, so its net NAV
    # equals its gross NAV, and it must end ABOVE scenario 3 (funding
    # received offsets part of the volatility decay). Scenario 13 has the
    # same funding and the weekly maker settlement of scenario 10, so its
    # gross NAV must equal scenario 12's, its net NAV must equal the gross
    # one on days 1-6 and drop below it from day 7 on, and it must end
    # above scenario 10's NET NAV (same cost, plus funding) and above
    # scenario 3's gross NAV (funding more than pays one weekly charge).
    _, r12, _, _, _, _, _, _, _, _ = scenarios[11]
    _, r13, _, _, _, _, _, _, _, _ = scenarios[12]
    assert all(r12[d][5] == r12[d][2] for d in range(len(r12))), "net NAV scenario 12 != gross (no costs)"
    assert r12[-1][2] > r3[-1][2], f"NAV scenario 12 ({r12[-1][2]}) not above scenario 3 ({r3[-1][2]})"
    assert all(r13[d][2] == r12[d][2] for d in range(len(r12))), "gross NAV scenario 13 != scenario 12"
    assert all(r13[d][5] == r13[d][2] for d in range(1, 7)), "net NAV scenario 13 charged before day 7"
    assert all(r13[d][5] < r13[d][2] for d in range(7, len(r13))), "net NAV scenario 13 not below gross from day 7"
    assert r13[-1][5] > r10[-1][5], f"NET NAV scenario 13 ({r13[-1][5]}) not above scenario 10 ({r10[-1][5]})"
    assert r13[-1][5] > r3[-1][2], f"NET NAV scenario 13 ({r13[-1][5]}) not above scenario 3 gross ({r3[-1][2]})"
    # Worked by hand, day 1 of scenario 12: BTC +10% moves the NAV
    # 90,000 -> 81,000, then funding of +3 bps x 2 x 90,000 = +54 settles,
    # leaving 81,054.00. Day 7 of scenario 13: the net NAV at the start of
    # the day is 85,491.00; BTC +10% moves it to 76,941.90, then funding
    # (+3 bps x 2 x 85,491.00 = +51.29) and the weekly settlement cost
    # (0.06% of 85,491.00 = 51.29) cancel exactly, leaving 76,941.90.
    assert abs(r12[1][2] - 81_054.00) < 0.01, f"NAV scenario 12 day 1: {r12[1][2]}"
    assert abs(r13[7][5] - 76_941.90) < 0.01, f"NET NAV scenario 13 day 7: {r13[7][5]}"
    # Final values, cross-checked with an independent Decimal computation
    # (same recurrence, separate implementation): scenario 12 ends at a NAV
    # of 82,611.21 (-8.21% vs -8.77% gross in scenario 3) and scenario 13
    # at a NET NAV of 82,556.18 (-8.27%) — funding added +500.87 over the
    # 10 days, the single weekly charge took 51.29 of it on day 7.
    assert abs(r12[-1][2] - 82_611.21) < 0.01, f"NAV scenario 12 final: {r12[-1][2]}"
    assert abs(r12[-1][3] - 91.79) < 0.01, f"DOWN scenario 12 final: {r12[-1][3]}"
    assert abs(r12[-1][4] - 0.9179) < 1e-4, f"redemption scenario 12 final: {r12[-1][4]}"
    assert abs(r13[-1][5] - 82_556.18) < 0.01, f"NET NAV scenario 13 final: {r13[-1][5]}"
    assert abs(r13[-1][6] - 91.73) < 0.01, f"NET DOWN scenario 13 final: {r13[-1][6]}"
    assert abs(r13[-1][7] - 0.9173) < 1e-4, f"NET redemption scenario 13 final: {r13[-1][7]}"
    # Funding baseline conversion (Tese 5): +0.06% of the NAV per day is
    # +21.9% per year simple and +24.5% compounded — the report quotes the
    # simple figure. The observed 2025 figure (+21.2%/year) is 0.058%/day
    # of the NAV, i.e. 2.90 bps/day on the 2x notional, so the +3 bps/day
    # baseline rounds it up slightly.
    assert abs(0.0006 * 365 - 0.219) < 1e-9, "simple funding != +21.9%/year"
    assert abs((1.0006) ** 365 - 1 - 0.245) < 0.001, "compounded funding != +24.5%/year"
    assert abs(21.2 / 365 / 2 * 100 - 2.90) < 0.01, "2025 funding != 2.90 bps/day"
    # Explicit rebalance fee (Tese 9): scenarios 14 and 15 have the same
    # prices, funding and weekly maker settlement as scenario 13, so their
    # gross NAV must equal scenario 12's, and their net NAV must end below
    # scenario 13's (the fee takes a slice) but above scenario 10's (same
    # settlement cost, no funding at all). The fee is charged every day,
    # so the net NAV is below the gross one every day after day 0.
    _, r14, _, _, _, _, _, _, _, _ = scenarios[13]
    _, r15, _, _, _, _, _, _, _, _ = scenarios[14]
    assert all(r14[d][2] == r12[d][2] for d in range(len(r12))), "gross NAV scenario 14 != scenario 12"
    assert all(r15[d][2] == r12[d][2] for d in range(len(r12))), "gross NAV scenario 15 != scenario 12"
    assert all(r14[d][5] < r14[d][2] for d in range(1, len(r14))), "net NAV scenario 14 not below gross"
    assert all(r15[d][5] < r15[d][2] for d in range(1, len(r15))), "net NAV scenario 15 not below gross"
    assert r13[-1][5] > r14[-1][5] > r10[-1][5], "NET NAV scenario 14 not between scenarios 13 and 10"
    assert r13[-1][5] > r15[-1][5] > r10[-1][5], "NET NAV scenario 15 not between scenarios 13 and 10"
    # Worked by hand, day 1 of scenario 14: BTC +10% moves the NAV
    # 90,000 -> 81,000, then funding of +3 bps x 2 x 90,000 = +54 settles
    # with 20% diverted to the reserve (+10.80), leaving 81,043.20.
    # Day 1 of scenario 15: 90,000 -> 81,000, funding +54 settles in
    # full, then the annual fee (90,000 x 1% / 365 = 2.47) is charged,
    # leaving 81,051.53. Day 7 of scenario 14: the net NAV at the start
    # of the day is 85,428.65; BTC +10% moves it to 76,885.79, funding
    # (+51.26 gross, 41.01 after the 20% slice) and the weekly settlement
    # cost (51.26) leave 76,875.53. Day 7 of scenario 15: the funding
    # (+51.29) and the settlement cost (51.29) cancel exactly on the
    # 85,476.76 start-of-day NAV, and the annual fee (2.34) leaves
    # 76,926.75.
    assert abs(r14[1][5] - 81_043.20) < 0.01, f"NET NAV scenario 14 day 1: {r14[1][5]}"
    assert abs(r14[1][8] - 10.80) < 0.01, f"reserve scenario 14 day 1: {r14[1][8]}"
    assert abs(r15[1][5] - 81_051.53) < 0.01, f"NET NAV scenario 15 day 1: {r15[1][5]}"
    assert abs(r15[1][8] - 2.47) < 0.01, f"reserve scenario 15 day 1: {r15[1][8]}"
    assert abs(r14[7][5] - 76_875.53) < 0.01, f"NET NAV scenario 14 day 7: {r14[7][5]}"
    assert abs(r15[7][5] - 76_926.75) < 0.01, f"NET NAV scenario 15 day 7: {r15[7][5]}"
    # Final values, cross-checked with an independent Decimal computation
    # (same recurrence, separate implementation): scenario 14 ends at a
    # NET NAV of 82,455.84 (-8.38% vs -8.21% gross) with a reserve of
    # 99.13 — about 1.9x the single weekly settlement cost (51.29), so
    # the performance fee paid for the rebalance and left a surplus.
    # Scenario 15 ends at a NET NAV of 82,533.26 (-8.30%) with a reserve
    # of 22.64 — about 44% of the weekly settlement cost, not enough to
    # pay for it alone.
    assert abs(r14[-1][5] - 82_455.84) < 0.01, f"NET NAV scenario 14 final: {r14[-1][5]}"
    assert abs(r14[-1][6] - 91.62) < 0.01, f"NET DOWN scenario 14 final: {r14[-1][6]}"
    assert abs(r14[-1][7] - 0.9162) < 1e-4, f"NET redemption scenario 14 final: {r14[-1][7]}"
    assert abs(r14[-1][8] - 99.13) < 0.01, f"reserve scenario 14 final: {r14[-1][8]}"
    assert abs(r15[-1][5] - 82_533.26) < 0.01, f"NET NAV scenario 15 final: {r15[-1][5]}"
    assert abs(r15[-1][6] - 91.70) < 0.01, f"NET DOWN scenario 15 final: {r15[-1][6]}"
    assert abs(r15[-1][7] - 0.9170) < 1e-4, f"NET redemption scenario 15 final: {r15[-1][7]}"
    assert abs(r15[-1][8] - 22.64) < 0.01, f"reserve scenario 15 final: {r15[-1][8]}"
    # Fee sizing (Tese 9): a 20% performance fee on the +21.9%/year
    # simple funding baseline sends +4.38%/year to the reserve, against
    # a weekly maker cost of -3.1%/year — it covers the rebalance with
    # margin. A 1%/year NAV fee covers only about a third of that cost
    # (1.0 / 3.1 = 0.32), so it would have to be about 3.1%/year to fully
    # pay for the weekly rebalance without funding revenue.
    assert abs(0.20 * 21.9 - 4.38) < 1e-9, "performance fee != +4.38%/year"
    assert abs(1.0 / 3.1 - 0.32) < 0.01, "annual fee coverage != ~1/3"
    # Spot-loan hedge limit (Tese 6): scenarios 16 and 17 use a 0.8x short
    # (80% LTV), so the net exposure is +0.2x — the token moves WITH BTC.
    # On the -50% day the real DOWN gains 50% (scenario 1: NAV 135,000);
    # the loan version LOSES 10% (NAV 81,000, DOWN 90, redemption 1.8 BTC).
    # On the mirror day (+50%, checked inline via nav_after) it GAINS 10%
    # (NAV 99,000, DOWN 110, redemption 0.7333 BTC) — the opposite of an
    # inverse token. On the sideways path it GAINS 0.73% where the real
    # DOWN loses 8.77%: each 2-day cycle multiplies the NAV by
    # 1.02 x 0.9818 = 1.00145. The default short_multiple = 2.0 is also
    # checked here: with s = 2.0 the -50% day still gives 135,000.
    _, r16, _, _, _, _, _, _, _, _ = scenarios[15]
    _, r17, _, _, _, _, _, _, _, _ = scenarios[16]
    assert abs(r16[-1][2] - 81_000.00) < 0.01, f"NAV scenario 16: {r16[-1][2]}"
    assert abs(r16[-1][3] - 90.00) < 0.01, f"DOWN scenario 16: {r16[-1][3]}"
    assert abs(r16[-1][4] - 1.8) < 1e-9, f"redemption scenario 16: {r16[-1][4]}"
    assert r16[-1][2] < NAV0 < r1[-1][2], "scenario 16 must lose where scenario 1 gains"
    rise_nav, _ = nav_after(NAV0, P0, 135_000.0, short_multiple=0.8)
    assert abs(rise_nav - 99_000.00) < 0.01, f"NAV +50% day at 0.8x short: {rise_nav}"
    assert abs(rise_nav / SUPPLY - 110.00) < 0.01, "DOWN +50% day at 0.8x short"
    assert abs(rise_nav / 135_000.0 - 0.7333) < 1e-4, "redemption +50% day at 0.8x short"
    default_nav, _ = nav_after(NAV0, P0, 45_000.0)
    assert abs(default_nav - 135_000.00) < 0.01, "default short_multiple != 2.0"
    # Worked by hand, day 1 of scenario 17: BTC +10% moves the NAV
    # 90,000 -> 91,800 (factor 0.8 + 0.2 x 1.10 = 1.02). Day 2: BTC -9.09%
    # moves it 91,800 -> 90,130.91 (factor 0.8 + 0.2 / 1.10 = 0.9818).
    assert abs(r17[1][2] - 91_800.00) < 0.01, f"NAV scenario 17 day 1: {r17[1][2]}"
    assert abs(r17[2][2] - 90_130.91) < 0.01, f"NAV scenario 17 day 2: {r17[2][2]}"
    # Final values, cross-checked with an independent Decimal computation
    # (same recurrence, separate implementation): scenario 17 ends at a NAV
    # of 90,656.45 (+0.73% vs -8.77% for the real DOWN on the same path).
    assert r17[-1][2] > r3[-1][2], f"NAV scenario 17 ({r17[-1][2]}) not above scenario 3 ({r3[-1][2]})"
    assert r17[-1][2] > NAV0, "NAV scenario 17 must end above the start (net long)"
    assert abs(r17[-1][2] - 90_656.45) < 0.01, f"NAV scenario 17 final: {r17[-1][2]}"
    assert abs(r17[-1][3] - 100.73) < 0.01, f"DOWN scenario 17 final: {r17[-1][3]}"
    assert abs(r17[-1][4] - 1.0073) < 1e-4, f"redemption scenario 17 final: {r17[-1][4]}"
    # LTV arithmetic (Tese 6): -1x needs B = 2 BTC borrowed per 1 BTC of
    # collateral, i.e. LTV 200%; at the 80% Aave cap the net exposure is
    # 1 - 0.8 = +0.2x, and even at 85% it is +0.15x — still long.
    assert abs(1.0 - 0.8 - 0.2) < 1e-9, "net exposure at 80% LTV != +0.2x"
    assert abs(1.0 - 0.85 - 0.15) < 1e-9, "net exposure at 85% LTV != +0.15x"
    # Realistic volatility (M3) and the full cost stack (C3): scenarios 18
    # and 19 run the same 30-day sideways path at +-2% a day. Each 2-day
    # cycle multiplies the NAV by (2 - 1.02) x (2 - 1/1.02) = 0.98 x 1.0196
    # = 0.99922, so 15 cycles cost only about -1.17% — against -8.77% in
    # 10 days at +-10% (scenario 3) and -24.1% a month extrapolated from
    # it. The gross NAV of scenario 18 must end above scenario 3's (less
    # decay at lower vol) and its day-1/day-2 values are 88,200.00 and
    # 89,929.41 by hand. Scenario 19's net NAV must be below scenario 18's
    # gross NAV every day after day 0 and below scenario 3's gross NAV at
    # the end (the heavier per-day cost outweighs the lighter decay), while
    # still ending above scenario 8's net NAV (the +-10% path loses more
    # to decay than the realistic path loses to the heavier cost). Its
    # day-1 net value is 88,200.00 minus the 270.00 settlement cost
    # (0.30% of 90,000) = 87,930.00, and day 2 is 89,654.12 minus 0.30%
    # of 87,930.00 (263.79) = 89,390.33. Final values cross-checked with
    # an independent Decimal computation (same recurrence, separate
    # implementation): scenario 18 ends at 88,946.97 (-1.17%), scenario 19
    # at a NET NAV of 81,276.09 (-9.69%). The full cost stack is 0.30% of
    # the NAV per day — (1 - 0.003)^365 - 1 = -66.6% a year, against -48.2%
    # for the taker fee alone.
    _, r18, _, _, _, _, _, _, _, _ = scenarios[17]
    _, r19, _, _, _, _, _, _, _, _ = scenarios[18]
    assert abs(r18[-1][2] - 88_946.97) < 0.01, f"NAV scenario 18 final: {r18[-1][2]}"
    assert abs(r18[-1][3] - 98.83) < 0.01, f"DOWN scenario 18 final: {r18[-1][3]}"
    assert abs(r18[-1][4] - 0.9883) < 1e-4, f"redemption scenario 18: {r18[-1][4]}"
    assert r18[-1][2] > r3[-1][2], f"NAV scenario 18 ({r18[-1][2]}) not above scenario 3 ({r3[-1][2]})"
    assert abs(r18[1][2] - 88_200.00) < 0.01, f"NAV scenario 18 day 1: {r18[1][2]}"
    assert abs(r18[2][2] - 89_929.41) < 0.01, f"NAV scenario 18 day 2: {r18[2][2]}"
    assert abs((0.98 * (2 - 1 / 1.02)) ** 15 - 1 - (-0.0117)) < 0.001, "monthly decay at +-2% != -1.17%"
    assert abs((0.9 * (2 - 1 / 1.1)) ** 15 - 1 - (-0.241)) < 0.001, "monthly decay at +-10% != -24.1%"
    assert abs(r19[-1][5] - 81_276.09) < 0.01, f"NET NAV scenario 19 final: {r19[-1][5]}"
    assert abs(r19[-1][6] - 90.31) < 0.01, f"NET DOWN scenario 19 final: {r19[-1][6]}"
    assert abs(r19[-1][7] - 0.9031) < 1e-4, f"NET redemption scenario 19: {r19[-1][7]}"
    assert all(r19[d][5] < r19[d][2] for d in range(1, len(r19))), "net NAV scenario 19 not below gross"
    assert r19[-1][5] < r3[-1][2], f"NET NAV scenario 19 ({r19[-1][5]}) not below scenario 3 gross ({r3[-1][2]})"
    assert r19[-1][5] > r8[-1][5], f"NET NAV scenario 19 ({r19[-1][5]}) not above scenario 8 ({r8[-1][5]})"
    assert abs(r19[1][5] - 87_930.00) < 0.01, f"NET NAV scenario 19 day 1: {r19[1][5]}"
    assert abs(r19[2][5] - 89_390.33) < 0.01, f"NET NAV scenario 19 day 2: {r19[2][5]}"
    assert abs(daily_settlement_cost_usd(90_000.0, position_fee_bps_per_side=4.5,
                                         borrow_bps_per_day=2.0,
                                         price_impact_bps=2.0) - 270.0) < 1e-9, "full cost stack != US$ 270/day"
    assert abs((1 - 0.003) ** 365 - 1 - (-0.666)) < 0.001, "full cost stack drag != -66.6%"
    # Liquidation boundary (C1): scenarios 20-22 apply a +50% per-period
    # boundary to the gross model (LIQ track, column index 9). The short
    # loses 2x the move, so at +50% the loss is 2 x 0.50 = 100% of the
    # margin — liquidated; at +45% it is 2 x 0.45 = 90%, so the position
    # survives with 10% of the margin to spare. Scenario 20 is the +50%
    # day of scenario 2: the gross NAV is still 45,000 (DOWN 50,
    # redemption 0.33 BTC — the formula while the short is alive), but
    # the LIQ NAV is zero, terminal. Scenario 21 is scenario 5's path:
    # the gross NAV is 36,000 on day 1 and 14,400 on day 2, but the LIQ
    # NAV is zero from day 1 — the +60% day 1 already crosses the
    # boundary. Scenario 22 is +45%: gross and LIQ are both 49,500
    # (DOWN 55, redemption 0.3793 BTC) — the cliff's edge, five points
    # below the boundary. The boundary is per period, not per total
    # move: a +60% rise spread over two days (+25.2% then +27.8%,
    # BTC's largest daily gain since 2014 first — 1.252 x 1.278 =
    # +60.01% in total, the two days as printed) survives both days
    # with daily rebalancing, ending at a NAV of 48,605.04 — checked
    # inline, cross-checked with an independent Decimal computation
    # (same recurrence, separate implementation), as are the three
    # scenario finals.
    _, r20, _, _, _, _, _, _, _, _ = scenarios[19]
    _, r21, _, _, _, _, _, _, _, _ = scenarios[20]
    _, r22, _, _, _, _, _, _, _, _ = scenarios[21]
    assert abs(r20[-1][2] - 45_000.00) < 0.01, f"gross NAV scenario 20: {r20[-1][2]}"
    assert abs(r20[-1][2] - r2[-1][2]) < 0.01, "gross NAV scenario 20 != scenario 2"
    assert r20[-1][9] == 0.0, f"LIQ NAV scenario 20: {r20[-1][9]}"
    assert r20[0][9] == NAV0, "LIQ NAV scenario 20 day 0 != NAV0"
    assert abs(r21[1][2] - 36_000.00) < 0.01, f"gross NAV scenario 21 day 1: {r21[1][2]}"
    assert abs(r21[-1][2] - 14_400.00) < 0.01, f"gross NAV scenario 21 final: {r21[-1][2]}"
    assert r21[1][9] == 0.0, f"LIQ NAV scenario 21 day 1: {r21[1][9]}"
    assert r21[-1][9] == 0.0, f"LIQ NAV scenario 21 final: {r21[-1][9]}"
    assert abs(r22[-1][2] - 49_500.00) < 0.01, f"gross NAV scenario 22: {r22[-1][2]}"
    assert abs(r22[-1][9] - 49_500.00) < 0.01, f"LIQ NAV scenario 22: {r22[-1][9]}"
    assert abs(r22[-1][3] - 55.00) < 0.01, f"DOWN scenario 22: {r22[-1][3]}"
    assert abs(r22[-1][4] - 0.3793) < 1e-4, f"redemption scenario 22: {r22[-1][4]}"
    assert abs(r22[-1][9] / 130_500.0 - 0.3793) < 1e-4, "LIQ redemption scenario 22"
    assert abs(2 * 0.50 - 1.00) < 1e-9, "short loss at +50% != 100% of margin"
    assert abs(2 * 0.45 - 0.90) < 1e-9, "short loss at +45% != 90% of margin"
    slow_nav, _ = nav_after(NAV0, P0, 112_680.0)
    slow_nav, _ = nav_after(slow_nav, 112_680.0, 144_005.04)
    assert abs(slow_nav - 48_605.04) < 0.01, f"NAV slow two-day +60%: {slow_nav}"
    # Intermediate volatility (scenarios 23-24): the same 30-day sideways
    # idea at +-5% a day completes the ladder with scenarios 3 (+-10%)
    # and 18 (+-2%). Each 2-day cycle multiplies the NAV by
    # (2 - 1.05) x (2 - 1/1.05) = 0.95 x 1.0476 = 0.99524, so 15 cycles
    # cost -6.91% — between scenario 18's -1.17% and scenario 3's
    # -24.06% a month. Scenario 23's gross NAV must end between
    # scenario 3's (82,110.34) and scenario 18's (88,946.97), with day-1
    # 85,500.00 and day-2 89,571.43 by hand. Scenario 24 is the same path
    # NET of the full daily settlement stack of scenario 19: its net NAV
    # must be below scenario 23's gross NAV every day after day 0 and
    # below scenario 19's NET NAV (81,276.09) at the end — the stack
    # costs the same 0.30% of the NAV per day on both paths, so the gap
    # is pure volatility — and below scenario 8's NET NAV (80,624.06):
    # over its 30 days the +-5% path NET of the full stack loses more
    # (-14.96%) than the +-10% path lost NET of taker-only costs in 10
    # days (-10.42%). Its day-1 net value is 85,500.00 minus the 270.00
    # settlement cost (0.30% of 90,000) = 85,230.00, and day 2 is
    # 89,288.57 minus 0.30% of 85,230.00 (255.69) = 89,032.88. Final
    # values cross-checked with an independent Decimal computation (same
    # recurrence, separate implementation): scenario 23 ends at
    # 83,781.36 (-6.91%), scenario 24 at a NET NAV of 76,535.21
    # (-14.96%). The ladder's monthly decays are checked as -1.17% at
    # +-2%, -6.91% at +-5% and -24.06% at +-10% (the +-10% figure is the
    # 15-cycle extrapolation of scenario 3's 10-day path).
    _, r23, _, _, _, _, _, _, _, _ = scenarios[22]
    _, r24, _, _, _, _, _, _, _, _ = scenarios[23]
    assert abs(r23[-1][2] - 83_781.36) < 0.01, f"NAV scenario 23 final: {r23[-1][2]}"
    assert abs(r23[-1][3] - 93.09) < 0.01, f"DOWN scenario 23 final: {r23[-1][3]}"
    assert abs(r23[-1][4] - 0.9309) < 1e-4, f"redemption scenario 23: {r23[-1][4]}"
    assert r3[-1][2] < r23[-1][2] < r18[-1][2], f"NAV scenario 23 ({r23[-1][2]}) not between scenarios 3 and 18"
    assert abs(r23[1][2] - 85_500.00) < 0.01, f"NAV scenario 23 day 1: {r23[1][2]}"
    assert abs(r23[2][2] - 89_571.43) < 0.01, f"NAV scenario 23 day 2: {r23[2][2]}"
    assert abs((0.95 * (2 - 1 / 1.05)) ** 15 - 1 - (-0.0691)) < 0.001, "monthly decay at +-5% != -6.91%"
    assert abs(r24[-1][5] - 76_535.21) < 0.01, f"NET NAV scenario 24 final: {r24[-1][5]}"
    assert abs(r24[-1][6] - 85.04) < 0.01, f"NET DOWN scenario 24 final: {r24[-1][6]}"
    assert abs(r24[-1][7] - 0.8504) < 1e-4, f"NET redemption scenario 24: {r24[-1][7]}"
    assert all(r24[d][5] < r24[d][2] for d in range(1, len(r24))), "net NAV scenario 24 not below gross"
    assert r24[-1][5] < r19[-1][5], f"NET NAV scenario 24 ({r24[-1][5]}) not below scenario 19 ({r19[-1][5]})"
    assert r24[-1][5] < r8[-1][5], f"NET NAV scenario 24 ({r24[-1][5]}) not below scenario 8 ({r8[-1][5]})"
    assert abs(r24[1][5] - 85_230.00) < 0.01, f"NET NAV scenario 24 day 1: {r24[1][5]}"
    assert abs(r24[2][5] - 89_032.88) < 0.01, f"NET NAV scenario 24 day 2: {r24[2][5]}"
    # USDC depeg and redemption-swap stress (M6, Tese 11): scenario 25
    # holds BTC flat, so its gross NAV never moves (90,000 every day) —
    # only the peg does. The PEG NAV must be 78,300.00 (DOWN 87.00,
    # redemption 0.8700 BTC) on days 2-8 and back to 90,000 from day 9:
    # a 13% depeg cuts the NAV 13% regardless of BTC, and the loss is
    # only realized by redeeming during the depeg. Scenario 26 is
    # scenario 4's path, so its gross NAV must equal scenario 4's
    # (233,436.82, redemption 7.4388 BTC); the SWAP NAV is 1% less
    # (231,102.45, DOWN 256.78, redemption 7.3644 BTC) — a 0.0744 BTC
    # haircut, US$ 2,334.37, 2.48x the 0.03 BTC the same 100 bps costs
    # on scenario 1's 3 BTC redemption. The combined stress (depeg x
    # swap) is checked inline: 0.87 x 0.99 = 0.8613. The swap
    # sensitivity is checked from scenario 26's own gross redemption:
    # 10 bps costs 0.0074 BTC, 500 bps 0.3719 BTC.
    _, r25, _, _, _, _, _, _, _, _ = scenarios[24]
    _, r26, _, _, _, _, _, _, _, _ = scenarios[25]
    assert all(r25[d][2] == NAV0 for d in range(len(r25))), "gross NAV scenario 25 must be flat (BTC flat)"
    assert all(r25[d][10] == 90_000.00 for d in (0, 1, 9, 10)), "PEG NAV scenario 25 not 90,000 outside the depeg"
    assert all(r25[d][10] == 78_300.00 for d in range(2, 9)), "PEG NAV scenario 25 not 78,300 during the depeg"
    assert abs(r25[2][10] / SUPPLY - 87.00) < 0.01, "PEG DOWN scenario 25 day 2"
    assert abs(r25[2][10] / 90_000.0 - 0.87) < 1e-9, "PEG redemption scenario 25 day 2"
    assert abs(r25[-1][10] - 90_000.00) < 0.01, "PEG NAV scenario 25 final (peg recovered)"
    assert abs(90_000.0 * (1 - 0.87) - 11_700.00) < 0.01, "depeg loss != US$ 11,700"
    assert abs(r26[-1][2] - r4[-1][2]) < 0.01, "gross NAV scenario 26 != scenario 4"
    assert abs(r26[-1][4] - 7.4388) < 1e-4, "gross redemption scenario 26"
    assert abs(r26[-1][11] - 231_102.45) < 0.01, f"SWAP NAV scenario 26 final: {r26[-1][11]}"
    assert abs(r26[-1][11] / SUPPLY - 256.78) < 0.01, "SWAP DOWN scenario 26 final"
    assert abs(r26[-1][11] / r26[-1][1] - 7.3644) < 1e-4, "SWAP redemption scenario 26 final"
    assert abs(r26[-1][4] - r26[-1][11] / r26[-1][1] - 0.0744) < 1e-4, "swap haircut scenario 26 != 0.0744 BTC"
    assert abs(r26[-1][2] - r26[-1][11] - 2_334.37) < 0.01, "swap haircut scenario 26 != US$ 2,334.37"
    assert abs((r26[-1][4] - r26[-1][11] / r26[-1][1]) / 0.03 - 2.48) < 0.01, "swap haircut ratio != 2.48x scenario 1"
    assert abs(0.87 * 0.99 - 0.8613) < 1e-9, "combined depeg x swap != 0.8613"
    assert abs(r26[-1][4] * 0.999 - 7.4313) < 1e-4, "swap sensitivity 10 bps"
    assert abs(r26[-1][4] * 0.95 - 7.0668) < 1e-4, "swap sensitivity 500 bps"
    print("Reference example check: OK "
          "(drop -50% => NAV US$ 135,000, DOWN US$ 150, redemption 3 BTC; "
          "rise +50% => NAV US$ 45,000, DOWN US$ 50, redemption 0.33 BTC; "
          "rise +100% in 1 day => NAV US$ 0, DOWN US$ 0, redemption 0 BTC)")


if __name__ == "__main__":
    import sys

    args = sys.argv[1:]
    if not args:
        main()
    elif args == ["--summary"]:
        print_summary()
    elif args in (["--help"], ["-h"]):
        print(USAGE)
    else:
        print(f"error: unknown argument(s): {' '.join(args)}\n", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        raise SystemExit(2)
