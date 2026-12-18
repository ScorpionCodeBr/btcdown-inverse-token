# Economics — BTCDOWN Inverse

> **Approved direction (2026-12-15):** USDC collateral with a **1x short**
> (unleveraged -1x exposure), weekly batching, lazy settlement, maker
> execution by deviation and notional reconciliation. The formulas below
> are the legacy MVP's (BTC collateral, 2x short, daily reset) and are
> superseded as the product design: under the approved direction the
> collateral leg is flat in dollars, so `NAV(P) = NAV0 * (2 - P/P0)` over
> a weekly period, the model zero is a +100% rise in the period (not
> ~+50%; emulated liquidation is sooner, about +81% with the 10% cash
> buffer, docs/CALIBRATION.md), and the depeg/exit-swap stresses (scenarios 25-26)
> become first-class costs. The legacy numbers stay as measured evidence.

## Target

-1x the daily return of BTC. DOWN rises when BTC falls and falls when BTC
rises, in the same proportion, per day.

## Formula

Between rebalances, with P0 equal to the period's reference price and
NAV0 equal to the NAV at the start of the period:

```
NAV(P) = NAV0 * (2 - P / P0)
DOWN_price = NAV / supply
redemption_in_BTC = NAV / P
```

Generalisation to another target: for an inverse target of -Lx, the required short
is (1 + L) times the NAV. For -1x, a short of 2x the NAV. For -2x,
a short of 3x the NAV. This project implements only -1x.

## Why the short is 2x and not 1x

The BTC collateral is already a 1x long position. A 1x short would only
cancel the long and leave the vault stable in dollars (a synthetic
stablecoin). For the net to be -1x, a 2x short is needed: +1 - 2 = -1.

## Reference example (1 BTC deposited at US$ 90,000)

| BTC | NAV | DOWN | Redemption |
|---|---|---|---|
| US$ 90,000 (start) | US$ 90,000 | US$ 100 | 1 BTC |
| US$ 45,000 (-50%) | US$ 135,000 | US$ 150 | 3 BTC |
| US$ 135,000 (+50%) | US$ 45,000 | US$ 50 | 0.33 BTC |
| US$ 180,000 (+100% in a single period) | US$ 0 | US$ 0 | 0 BTC |

The table is the model's arithmetic while the short is alive. On a real perp the +50% row is
already terminal: that day's rise liquidates the short (margin in USDC, so the 2x short loses
the whole margin at +50%) and the LIQ NAV is zero, not US$ 45,000 — and the +100% row is
unreachable in practice (simulation scenarios 20–22).

## Rebalancing and decay

Rebalancing is daily (or hourly in high volatility). It resets
P0 to the current price, so an accumulated rise in BTC doesn't zero the vault all at once.
The price of that is volatility decay: DOWN's return is -1x
per day, not -1x over the whole period.

Simulation (`python3 simulation/simulate.py`, scenario 3): BTC swinging
+10% and -9.09% and ending at US$ 90,000 after 10 days — a 0% BTC change —
and still the NAV falls 8.77% (DOWN from US$ 100 to US$ 91.23, redemption
of 0.9123 BTC). Each 2-day cycle multiplies the NAV by 0.9818.

Prolonged fall (scenario 4): BTC falling 10% a day for 10 days, from
US$ 90,000 to US$ 31,381.06 (-65.13%), NAV rises 159.37% to
US$ 233,436.82, DOWN goes to US$ 259.37 and redemption to 7.4388 BTC.

Prolonged rise (scenario 5): BTC rising 60% a day for 2 days, from
US$ 90,000 to US$ 230,400 (+156%), NAV falls 84%, to US$ 14,400, DOWN to
US$ 16 and redemption of 0.0625 BTC. Without rebalancing the NAV would have zeroed;
with it, it doesn't zero, but the loss is large. That is the gross model: on a real perp the
+60% day 1 already crosses the +50% liquidation boundary and the short is liquidated, so the
LIQ NAV is zero from day 1 (simulation scenario 21) — the real loss is −100% on day 1, not −84%
over 2 days.

## Fees and funding

Mint fee: 0.10% (10 bps), charged in DOWN. Redemption fee: 0.10%
(10 bps), charged in wBTC. Project range: 0.05% to 0.10%; the maximum
allowed by the contract is 10 bps — and only the maximum is enforced
on-chain: the 0.05% floor is the intended operating range (governance
policy), not a bound, and the owner can set fees down to 0. There is no performance fee in the MVP.

The redemption fee stays in the vault in wBTC and belongs to the remaining holders.
If redemption zeroes the supply, there are no remaining holders: the accumulated fee
(for example, 0.003 BTC after a total redemption with a 0.10% fee) is swept
to the insurance fund and the short is closed, so the next depositor
doesn't capture that value for free by minting at a fixed US$ 100 — the new cycle
starts clean, with NAV equal to the deposit.

Perp funding: funding paid or received by the short is settled in wBTC
on every vault operation — deposit, redeem, rebalance and emergency close
(`settleFunding`, inside `_settle`) — and the realized value
is added to the NAV. Without that, the mint and redemption price would exclude the
accrued funding and whoever entered or exited would transfer value with the
old holders (e.g.: with US$ 9,000 of funding receivable and NAV of
US$ 135,000, a deposit of 1 BTC would mint 300 DOWN at US$ 150 instead of
281.25 DOWN at US$ 160). Positive funding (short receives) helps DOWN;
prolonged negative funding erodes the NAV — and funding owed above the NAV
floors it at zero, making the vault terminal. With no holders (supply zero), the
realized funding goes to the insurance fund instead of the NAV — redemption
settles the funding before paying, so orphan funding only arises if it
accrues after total redemption, and the next rebalance or
close sends it to the fund.

## Honest limit

A pure inverse of the type price equals 1 divided by the BTC price is
impossible to back with finite BTC: if BTC went to zero, the token would have
to be worth infinity. The linear model with daily rebalancing is the honest
maximum: -1x per day, with limited upside and decay in a sideways market.

## What the token is not

Not a stablecoin, not an investment with a promised return, has no dollar
backing and doesn't protect against a rise in BTC — it loses when BTC rises,
by design. Whoever buys DOWN is betting on bitcoin falling.
