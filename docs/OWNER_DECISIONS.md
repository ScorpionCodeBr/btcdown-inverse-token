# Recorded owner sub-decisions — decision material, none adopted

Status: consolidated 2026-12-15. The credible package itself is
**adopted** (USDC collateral, 1x short, weekly batching — see
`docs/REDESIGN_USDC_1X.md`); it is not reopened here. What remains is
a short list of parameter sub-decisions that were deliberately left
unset so no deploy or default adopts them silently. Each mechanism is
already implemented and tested against the emulated venue; only the
value (or on/off) is the owner's to choose.

**If the owner decides nothing, nothing breaks and nothing waits:**
every item below ships with the safe default in the "shipped" column,
the vault runs as the pure weekly -1x, and each choice can be made
later by the single call named in "how to enact". Numbers are from
emulated calibration (`docs/CALIBRATION.md`, `docs/INTELLIGENCE.md`) —
synthetic paths, no real price/funding/venue data; re-running on real
data before any real-money use is a post-v1.0 limit.

| # | Sub-decision | Shipped default | Proposal | Recommendation |
|---|---|---|---|---|
| 1 | Intelligence thresholds (win-in-fall / stop-in-rise) | off (pure weekly -1x) | enable with `combined_persistent` thresholds | keep off as the promise; enable only as labelled path insurance |
| 2 | Deviation band | 5% | widen to 10% | widen to 10% |
| 3 | Depeg deposit-pause threshold | disabled (0) | pause new deposits while q < 0.98 | enable at 0.98 |
| 4 | Default payout asset | stablecoin; BTC via opt-in swap (router unset) | keep stablecoin default + opt-in BTC | keep as shipped; wire router only with a real venue |
| 5 | Insurance fee split | 0 (all fees to NAV) | none proposed | keep 0 until flow exists; seed capital matters more |

## 1. Intelligence thresholds

The persistent state machine ships disabled; while disabled the target
is exactly the adopted pure weekly -1x and the crank reverts. Enabling
requires supplying all 17 thresholds explicitly
(`enableIntelligence(IntelligenceParams)`); the vault ships no values.

Measured trade-off (emulated, 26 weeks, mean final NAV return;
`docs/INTELLIGENCE.md`): in a continued fall, persistent combined
returns +27.0% vs +50.6% pure — roughly half the fall gain surrendered.
In exchange it keeps fall profits through a V reversal (+27.6% vs
-11.1% deterministic), loses less in a rise (-22.6% vs -29.2%), bleeds
far less sideways (-0.9% vs -8.5%), cuts max drawdown in every regime,
and stays exactly quiet inside a +-5% sine / +-8% weekly whipsaw.
Fees are not the cost (13.2 bps of NAV over 26 weeks vs 6.4 pure);
surrendered upside is. Tight 5% thresholds fail the sine test
catastrophically (-19.0%) and are rejected; wide thresholds protect
more and surrender more (+18.2% fall / -17.5% rise).

Recommendation: keep pure weekly -1x as the default promise — it is
the adopted design and the only version honestly called "-1x". If the
owner wants the intelligence, enable the measured
`combined_persistent` thresholds (take-profit -10%/-20%/-30% from the
cycle peak cutting exposure to 0.75/0.50/0.25; adverse +10%/+20% from
entry cutting to 0.50/0; rebound +7.5%/+15% from the trough after a
>=10% fall cutting to 0.50/0; trend/completed-V/4-week time
re-entry), documented as path insurance, never as alpha. Enact:
`enableIntelligence(params)` (owner-only, hedge must be live);
`disableIntelligence()` restores the pure target.

## 2. Deviation band (shipped 5%, proposed 10%)

With weekly batching, intra-week resizes create tracking error against
-1x weekly and pay fees; what they buy is a cap on effective leverage
and margin-tail insurance (`docs/CALIBRATION.md`, annual vol 60%):

| band | tracking err (bps/week RMS) | resizes/yr | fees (bps NAV/yr) | leverage cap before trigger |
|---|---|---|---|---|
| **5% (shipped)** | **89.9** | **167.0** | **21.32** | **~1.105x** |
| 10% (proposed) | 72.3 | 76.4 | 13.02 | ~1.22x |
| weekly only | 0.2 | 52.0 | 10.32 | 1.5x on a +20% week |

Recommendation: widen to 10% — fees fall 39% and tracking error 20%
versus 5%, while the crank remains the intra-week margin defence.
Keeping 5% is defensible only if capping leverage near 1.1x matters
more than ~8 bps/yr of fees plus decay. Removing the crank is not
proposed. Enact: the band is immutable per vault, so this is a deploy
choice — `V2_DEVIATION_BAND_BPS=1000` in `script/DeployV2.s.sol`
(default 500). No live vault changes.

## 3. Depeg deposit-pause threshold (shipped disabled, proposed q < 0.98)

Collateral is marked at market q, so a depeg is already visible in
the NAV immediately (q = 0.87, BTC flat: US$ 90,000 NAV reads
US$ 78,300) and only realized by whoever redeems during it. The open
question is narrower: should *new deposits* pause while the
stablecoin trades below a threshold, so new money does not enter at a
distorted mark? Redemptions never pause under any option.

Recommendation: enable at q < 0.98, resume at q >= 0.98 — a 2% depeg
is already far outside normal stablecoin noise, and pausing only
deposits costs existing holders nothing. The mechanism also pauses
when q cannot be verified fresh (stale/future/zero), and a threshold
above the peg is rejected as a wiring mistake. Enact:
`setDepegPauseThresholdQ(98_000_000)` (8 decimals); `0` disables.

## 4. Default payout asset (shipped: stablecoin, BTC opt-in)

Redemption pays out of dollar collateral. The shipped behaviour pays
the stablecoin; a redeemer may opt in per claim to `claimInBtc(epoch,
minBtcOut)`, swapping through a once-wired `IExitSwap` router at their
own cost and slippage bound (emulated stress: 100 bps impact on a
7.4388 BTC redemption costs 0.0744 BTC — a stress assumption, not a
venue quote). The router ships unset, so claims are stablecoin-only
until wired.

Recommendation: keep the stablecoin default with BTC as opt-in, and
label the product accordingly — it must never claim BTC backing for
dollar collateral. Making BTC the default would force every redeemer
to pay crash-time swap impact whether they want BTC or not. Enact:
nothing for the default; `setExitSwap(router, btcToken)` (once, owner)
only when a real venue exists (post-v1.0).

## 5. Insurance fee split (shipped 0, none proposed)

At the 10 bps mint/redemption fee, a split `s` over gross weekly flow
`f` (fraction of NAV) accrues `s x f x 10 bps` of NAV per week to the
fund. Even `s = 50%` at `f = 10%` is 0.5 bp/week, ~26 bps/yr,
reaching a 2%-of-NAV fund in ~7.7 years from fees alone. There is no
flow assumption to calibrate against, and none is invented here.

Recommendation: keep 0 until real flow exists; early coverage is
decided by seed capital (`depositInsurance`), not the split, and
diverting fees before there is flow only slows NAV compounding.
Enact later: `setInsuranceSplitBps(splitBps)` (owner-only, <= 10000).

## What is not on this list

Venue choice, the real adapter, audit, testnet/mainnet and any real
money are post-v1.0 limits, not sub-decisions this document can
settle; each needs its own express owner decision and measurement.
Launch limits (NAV cap, deposit cap) likewise stay unset until a
launch is actually decided.
