# Council decisions — five sub-decisions adopted (2026-12-15)

Status: **adopted** by decision council (proponent + adversary +
consensus) under the owner's standing delegation, judged by his
criterion: internal intelligence to gain in the fall and exit in the
rise, measured by net profit when BTC falls. The credible package
(USDC collateral, 1x short, weekly batching, lazy settlement, maker
execution) was already adopted and is not reopened. No mainnet, no
real money; every number below is labelled emulation (seeded GBM,
`simulation/intelligence_triggers.py`, `docs/CALIBRATION.md`), not
market evidence. That re-run on real data was done on 2026-12-17
(docs/REAL_HISTORY.md: 2020-2026 prices and settled funding, proxy
funding venue); what remains post-v1.0 is the pre-fixed forward
readings (calendar time), a real venue/adapter, audit and any
real-money decision. Where emulation below and that evidence
disagree, the evidence wins.

| # | Sub-decision | Adopted |
|---|---|---|
| 1 | Intelligence thresholds | stop-only persistent (`adoptedIntelligenceParams()`); adopted 2026-12-15, but NOT routinely enabled since the 2026-12-17 real-history evidence — see note below |
| 2 | Deviation band | 10% (1000 bps), deploy default |
| 3 | Depeg deposit-pause | pause new deposits while q < 0.98, set at deploy |
| 4 | Default payout asset | stablecoin; BTC via opt-in swap, router unset until a real venue |
| 5 | Insurance fee split | 25% of mint/redemption fees (2500 bps), set at deploy |

## 1. Intelligence thresholds — stop-only, no take-profit cut

**Proponent (combined take-profit + stops):** persistent combined
rules keep fall profits through a V reversal (+27.6% deterministic vs
-11.1% pure), lose less in a rise (-22.6% vs -29.2% mean, 26 weeks)
and bleed far less sideways (-0.9% vs -8.5%).

**Adversary:** the owner's ruler is net profit when BTC falls, and
take-profit steps surrender roughly half of it: fall-regime mean
+27.0% vs +50.6% pure; deterministic continued fall to -60% pays
+64.1% vs +130.2%. A product judged in the fall must not sell its
fall. Stop-only persistent rules (same adverse/reversal stops, no
take-profit cut) measured on the same seeded paths: fall mean
**+31.2%**, continued-fall deterministic **+130.2%** (full pure gain
kept), V-reversal **+41.5%** (better than combined), rise mean
-22.6% (same protection), sine/whipsaw exactly quiet (+1.5%/-3.2%,
same as pure). Fees 20.2 bps of NAV over 26 weeks in the fall regime
vs 6.4 pure — real, and two orders below the gain kept.

**Adversary's residual point, accepted and recorded:** stop-only is
worse sideways (-4.7% vs -0.9% combined) and its fall median is
lower (+15.1% vs +24.4%) — it wins the mean and the deep fall, not
every path. Tight 5% thresholds stay rejected (sine -19.0%).

**Consensus:** enable the persistent state machine with stop-only
thresholds, shipped in the vault as `adoptedIntelligenceParams()`:
take-profit exposures 100%/100%/100% (falls of 10/20/30% cut
nothing); adverse +10% from entry cuts exposure to 50%, +20% to 0;
rebound +7.5%/+15% from the trough after a >=10% fall cuts to
50%/0; trend resumption 2% below the reversal-cut trough restores
1x; 4-week time re-entry at a weekly batch. Enabling needs a live
hedge, so it is the runbook step right after the first settlement;
`disableIntelligence()` restores the pure weekly -1x. Labelled
honestly: with intelligence on, DOWN is path insurance on a -1x
core, not a faithful -1x in a rise.

> **2026-12-17 evidence note (does not rewrite the decision above):**
> replayed on real 2020-2026 history, stop-only can miss the fall
> (docs/REAL_HISTORY.md). The thresholds stay adopted and shipped,
> the runbook no longer enables them routinely, and whether to keep
> them opt-in or redesign the stops is the owner's open, non-blocking
> call. Thresholds were not re-tuned on the data that judges them.

## 2. Deviation band — 10%

**Proponent (widen 5% -> 10%):** calibration (vol 60%/yr): tracking
error 89.9 -> 72.3 bps/week RMS, resizes 167 -> 76/yr, fees
21.32 -> 13.02 bps NAV/yr (-39%).

**Adversary:** the leverage cap before the crank fires loosens from
~1.105x to ~1.22x; weekly-only would be cheaper still (10.32 bps)
but leaves 1.5x on a +20% week with no intra-week margin defence.

**Consensus:** 10% — the crank remains the margin defence, and with
the intelligence stops now cutting exposure on a +10% rise, the
deviation crank no longer carries the whole adverse-move defence.
Deploy default `V2_DEVIATION_BAND_BPS=1000`; immutable per vault.

> **2026-12-17 evidence note (does not rewrite the decision above):**
> the second half of that justification no longer holds by default.
> With the intelligence opt-in and off (note in #1), the deviation
> crank is again the whole intra-week margin defence, and cranks are
> unpaid — if nobody cranks, only the weekly batch resizes. Real
> history (docs/REAL_HISTORY.md) still supports 10% as insurance,
> not alpha: worst 4h close before that bar's crank was 1.40x
> effective leverage / +16.6% since the last resize with the band
> cranked, versus 1.90x / +31.0% weekly-only, both far from the
> ~+81% emulated liquidation boundary (10% cash buffer, no top-up;
> docs/CALIBRATION.md) — at closes only; intra-4h gaps and a real
> venue's margin rules remain invisible. Weekly-only often returned
> more, so nobody may sell the band as return.

## 3. Depeg deposit-pause — q < 0.98

**Proponent:** collateral is marked at q, so a depeg is already in
the NAV; pausing only *new deposits* below 0.98 stops new money
entering at a distorted mark and costs existing holders nothing.
Redemptions never pause.

**Adversary:** a pause at 0.99+ would trip on ordinary stablecoin
noise and become a denial-of-service on deposits; a stale-q pause
could also block deposits on oracle failure alone.

**Consensus:** 0.98 — 2% is far outside normal noise, resume at
q >= 0.98, and the stale/unverifiable-q pause stays (new money does
not enter on an unverifiable peg). Set at deploy
(`V2_DEPEG_PAUSE_Q=98000000`); `0` disables.

## 4. Default payout asset — stablecoin, BTC opt-in

**Proponent (BTC default):** holders bought inverse BTC exposure;
paying BTC closes the loop without a second trade.

**Adversary:** collateral is dollars. A BTC default forces every
redeemer to pay crash-time swap impact whether they want BTC or not
(emulated stress: 100 bps on a 7.4388 BTC redemption = 0.0744 BTC),
and must never be marketed as BTC backing.

**Consensus:** stablecoin default, per-claim opt-in
`claimInBtc(epoch, minBtcOut)` at the redeemer's own cost/slippage
bound. Router stays unset until a real venue exists (post-v1.0);
claims are stablecoin-only until then.

## 5. Insurance fee split — 25% of fees

**Proponent (50%):** the fund is the only buffer between a venue
loss and holder NAV; at 10 bps fees and 10%-of-NAV weekly flow, 50%
accrues 0.5 bp/week (~26 bps/yr), reaching 2% of NAV in ~7.7 years.

**Adversary (0%):** that is slow either way — seed capital
(`depositInsurance`) decides early coverage, not the split — and
every diverted bp slows NAV compounding, the thing holders are
judged on. There is no flow data to calibrate against.

**Consensus:** 25% — half the proponent's drag (at 10% weekly flow:
0.25 bp/week, ~13 bps/yr, 2% of NAV in ~15 years from fees alone;
at 25% flow, ~32 bps/yr), but the fund now has a permanent,
automatic funding path instead of depending on donations, and the
drag is bounded by flow: no flow, no drag. Set at deploy
(`V2_INSURANCE_SPLIT_BPS=2500`); revisit when real flow exists.

## What is not decided here

Venue choice, the real adapter, audit, testnet/mainnet, real money
and launch caps (NAV/deposit) remain post-v1.0 limits, each needing
its own express owner decision and measurement.
