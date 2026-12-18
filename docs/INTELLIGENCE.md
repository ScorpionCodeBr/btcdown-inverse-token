# Win-in-the-fall / stop-in-the-rise intelligence — measured; stop-only thresholds adopted by council

Owner criterion (2026-12-15): DOWN should have internal intelligence to
gain while BTC falls and stop out on the way up, judged by net-of-cost
profit in a fall. This note measures candidate trigger rules against
the adopted design (USDC collateral, 1x short, weekly batch) with
`simulation/intelligence_triggers.py`. The decision council adopted
the **stop-only persistent** thresholds on 2026-12-15
(docs/OWNER_DECISIONS.md #1): no take-profit cut, so the fall gain is
kept in full, and the intelligence exits on the way up. With it on,
DOWN is path insurance on a -1x core, not a faithful -1x in a rise.

## Implementation status (2026-12-15)

The persistent state machine is implemented in `BTCDownVaultV2`,
**disabled by default** — while disabled the target is exactly the
adopted pure weekly -1x and `crankIntelligence` reverts. Enabling is
owner-only and requires supplying every threshold explicitly
(`enableIntelligence(IntelligenceParams)`); the council thresholds
ship as the `adoptedIntelligenceParams()` view, but nothing enables
them: disabled is the shipped state. While
enabled: cycle state (entry, peak, trough, reversal-cut trough, last
cut time) persists across weekly batches, which resize to the
current target exposure instead of restoring 1x; the permissionless
`crankIntelligence` folds the fresh price into the state and resizes
synchronously under the accounting/drift gates only when a trigger
changes exposure (quiet band = anchors move, nothing trades); trend
resumption, completed-V reset and the time re-entry at a weekly
batch mirror `run_path_persistent`, including its quirk that a
reversal step which does not cut below the level already in force
records no cut trough, and that an adverse-only cut re-enters only
by time. Disabling below 1x flips the target back to pure -1x and
makes the deviation crank due immediately to restore it; emergency
close and terminal settlement end the cycle. Thresholds in force
are readable via `intelligenceCutParams()` /
`intelligenceReversalParams()`; exposure via `exposureBps`.
Pinned by `test/IntelligenceV2.t.sol` (15 tests) and composed over
seven weekly epochs with user flows, funding of both signs and the
time re-entry in `test/AcceptanceIntelligenceV2.t.sol` (see
`docs/ACCEPTANCE.md`).

> **Real-history verdict (2026-12-17, docs/REAL_HISTORY.md):** replayed
> on 2020-2026 prices and settled funding, faithful to the shipped
> vault (this emulation omitted the 10% deviation crank), stop-only
> saves a median 8 points in rises but can ruin a fall (+6.4% vs
> +56.7% pure in the 2021-05 crash; worst fall window -18.9%). Pure
> was positive in 100% of fall windows. Opt-in, off by default, stays.

## Emulation, not evidence

Seeded synthetic GBM (vol 60%/yr, 60 paths x 26 weeks, trigger crank
every 4h, maker 1.5 bps on traded delta; taker = 3x the fee column),
funding +10%/yr received by the short unless stated, plus hand-built
deterministic paths. No real price, funding or venue data. Under
zero-drift GBM no trigger rule creates expected profit; it only reshapes
the path. Anyone selling these rules as alpha is lying.

## The anchor flaw (first finding)

Triggers anchored to the weekly epoch barely fire: a gradual move
re-anchors every week, so a -40% fall over 4 weeks never crosses a
-10% intra-epoch take-profit step, and a +40% rise never crosses a
+10% adverse stop (deterministic paths: epoch-anchored `combined`
-2.8% / -29.6%, close to pure weekly -11.1% / -29.6%). Intelligence
that resets weekly is decoration. The state must persist across
batches: the weekly batch resizes to the *current* target exposure
instead of restoring 1x.

## Candidate: persistent combined

Cycle state (entry, peak since entry, trough since peak). Exposure
only falls intra-cycle: take-profit steps at -10%/-20%/-30% from the
peak cut exposure to 0.75/0.50/0.25; adverse rise +10%/+20% from entry
cuts to 0.50/0; rebound +7.5%/+15% from the trough (after a >=10%
fall) cuts to 0.50/0. Re-entry only on trend resumption (new trough 2%
below the trough that preceded a reversal cut restores the take-profit
level), a completed V (price back at the cycle peak), or a 4-week time
re-entry decided at a weekly batch. Inside the quiet band nothing
trades: a +-5% sine and +-8% weekly whipsaw produce exactly the pure
weekly result (+1.5% / -3.2% over 8 weeks, funding included). Tight
5% thresholds fail that test catastrophically (-19.0% on the sine):
quietude is a requirement, not a nicety.

## Measured trade-off (mean final NAV return, 26 weeks)

| regime | pure weekly | combined (epoch) | combined persistent | wide persistent |
|---|---|---|---|---|
| fall, drift -80%/yr (BTC med -33%) | +50.6% | +46.0% | +27.0% | +18.2% |
| rise, drift +80%/yr (BTC med +30%) | -29.2% | -26.7% | -22.6% | -17.5% |
| sideways, drift 0 | -8.5% | -6.4% | -0.9% | -3.4% |
| whipsaw +-160%/yr weekly | +5.9% | +5.9% | +7.3% | +4.8% |

Persistent rules cut max NAV drawdown in every regime (e.g. sideways
44.2% -> 32.2%, whipsaw 40.1% -> 26.9%) and improve the 10th
percentile outside the fall regime (whipsaw -42.7% -> -28.6%). Fees
are not the cost: 13.2 bps of NAV over 26 weeks vs 6.4 bps pure. The
real cost is surrendered fall upside: deterministic -40% then -60%
total pays +64.1% persistent vs +130.2% pure, while the V-shaped
-40% then rebound to flat pays +27.6% vs -11.1%. Funding shifts the
level, not the ranking (sideways mean at funding -10%/0/+10%:
pure -17.3%/-13.0%/-8.5%, epoch-combined -14.8%/-10.7%/-6.4%).

## Execution in the vault (shipped, disabled by default)

`BTCDownVaultV2` implements the persistent rules behind
`enableIntelligence(params)` (owner-only; every threshold explicit,
the council set available as `adoptedIntelligenceParams()`) / `disableIntelligence()` (restores the pure 1x target
and makes the deviation crank due). While disabled the vault is the
pure weekly -1x and the crank reverts. Two crank paths step the same
state machine: `crankIntelligence()` resizes synchronously;
`beginIntelligenceAdjustment()` rests the resize on the maker ladder
with the deviation leash (`finalizeIntelligenceAdjustment()`
reconciles, `retryIntelligenceResize()` re-places an unfilled ladder)
— the simulated 1.5 bps maker fee instead of taker. The exposure
state steps at begin; until finalize the adjustment owns the resize
(batch pricing, deviation and sync cranks wait, disabling waits), so
a pending ladder is never silently retargeted. Emergency/terminal
close clears the cycle. The simulation cranks every 4h; that cadence
is an operational choice, not a contract rule.

## Council measurement: stop-only persistent (adopted)

Same seeded paths, `stop_only` run persistent (adverse +10% -> 0.50,
+20% -> 0; rebound +7.5%/+15% after a >=10% fall -> 0.50/0; no
take-profit cut; 2% trend re-entry, 4-week time re-entry): fall mean
+31.2% (combined +27.0%, pure +50.6%), rise mean -22.6% (same as
combined), sideways -4.7% (combined -0.9% — the accepted cost),
deterministic continued fall +130.2% (full pure gain), V reversal
+41.5% (combined +27.6%), sine/whipsaw exactly quiet. Fees 20.2 bps
of NAV over 26 weeks in the fall regime vs 6.4 pure. Judged by net
profit when BTC falls, stop-only dominates combined; judged
sideways, it does not. Full proponent/adversary record:
docs/OWNER_DECISIONS.md #1.

## Recommendation (superseded by the council decision above)


1. Keep pure weekly -1x as the default promise; it is the adopted
   design and the only version that can honestly be called "-1x".
2. If the owner wants the intelligence, enable the shipped opt-in
   mode with `combined_persistent` thresholds, documented as path
   insurance: roughly half the continued-fall gain in exchange for
   keeping fall profits through a reversal, smaller rise losses and
   a quieter sideways bleed. Wide thresholds protect more and
   surrender more; tight thresholds whipsaw and are rejected by the
   sine test.
3. Before any real-money use (post-v1.0), re-run on real BTC/funding
   history; GBM has no momentum, gaps or funding regime shifts, and
   those are exactly what stop rules live or die on. **Done
   2026-12-17** (docs/REAL_HISTORY.md): the stops can miss the fall,
   so the intelligence stays opt-in and off by default; the
   pre-fixed forward readings, not another backtest, judge it next.
