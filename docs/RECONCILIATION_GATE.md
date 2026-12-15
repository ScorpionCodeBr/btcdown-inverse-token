# Notional reconciliation gate (Phase 2, item 5)

Status: design specification for the direction approved on 2026-12-15
(USDC collateral, 1x short target, weekly batching, lazy settlement,
maker execution triggered by deviation, notional reconciliation — see
`docs/ROADMAP.md`, Phase 2, the accounting spec in
`docs/REDESIGN_USDC_1X.md`, the batch window in `docs/WEEKLY_BATCH.md`,
the adapter interface in `docs/LAZY_SETTLEMENT.md`, and the execution
policy in `docs/MAKER_EXECUTION.md`). Implementation status
(2026-12-15): the accounting gate (§2: fresh/agreeing prices, PnL
cross-check, no pending order), the post-resize drift band (§3), the
signed drift and effective-leverage views (§§1, 5) and restatement
(§4: `restateEpoch` after a 24h grace from the epoch end, deposit
queueing paused until the first in-band resize, redemptions settling
throughout, never through a mismatch) are implemented in
`contracts/BTCDownVaultV2.sol` and pinned by tests using the mock
adapter's partial-fill hook. The gate-evaluation event (§5) is
implemented 2026-12-15 (`GateEvaluated` with trigger, both verdicts
and every §2 measured value, emitted at batch pricing, batch
release, deviation and restatement; a failing evaluation reverts
with its specific error, rolling the event back, so the
non-reverting `gateState()` view carries the failing verdict with
the offending values in place; zero target with an open short reads
10,000 bps signed drift; 4 tests, suite 205 pass / 1 skipped).
The bucket-sum and known-orders checks (§2) are implemented
2026-12-15 against the emulated venue: `collateralBucketUsd()` is the
venue's independent collateral-balance read, the margin bucket must
agree with it within max(US$ 1, 1 bp of NAV) or pricing/release
reverts `BucketSumMismatch`, queued escrow sits in neither read, the
vault records the maker order id it placed (`expectedOrderId`,
cleared when nothing rests) and a resting order with any other id
reverts `UnknownOrder` — distinct from its own pending resize, which
blocks as pending-not-filled. The readings ride a companion
`GateAccountingEvaluated` event (one flat event with every §2 value
exceeds the compiler stack) and `gateState()`; 6 tests, suite 211
pass / 1 skipped. Still open, as post-v1.0 limits rather than gates:
the same checks against a real venue's reads, and parameter
calibration with venue fill data. This document specifies when the
venue's actual state is trusted enough to price a batch and to release
its payouts. It is not code, not a deploy, and not a promise of return.
No mainnet, no real money. Where this spec and the legacy design
(calendar/taker rebalancing, full settlement per operation) conflict,
this spec wins for Phase 2 work.

## 1. Two different failures, two different gates

"Drift" names two unrelated problems, and conflating them breaks the
product in opposite directions:

1. **Accounting mismatch** — the numbers do not agree with each other:
   reported unrealized PnL does not match `size * (entry - mark)`, the
   collateral bucket does not match vault cash plus venue margin, an
   unknown open order exists, the mark is stale or diverges from the
   dual-source oracle. Pricing through a mismatch transfers value
   between entering, exiting and remaining holders at a price nobody
   can verify. **A mismatch pauses batch pricing and payout release.**
   There is no owner override that prices through it; an override
   would make the gate decorative.
2. **Hedge drift** — the accounting is consistent, but the actual
   short notional is not the 1x target. This is the *normal* state
   between resizes: the notional moves with BTC while the NAV moves
   against it. At the simulation convention (NAV0 = US$ 90,000, short
   1 BTC opened at US$ 90,000), a 5% BTC rise leaves NAV US$ 85,500
   against an actual notional of US$ 94,500 — drift of 1,053 bps with
   nothing wrong. A gate that paused pricing on drift alone would
   pause pricing almost always, including at the weekly snapshot whose
   whole job is to measure that drift and resize it away. **Hedge drift
   therefore gates the release of a batch after its resize, and new
   deposits after a restatement (§4) — never the snapshot pricing
   itself, which is computed from the actual buckets and is correct
   precisely because it uses the actual notional's PnL.**

The measuring instrument already exists in shape: the legacy vault
exposes `targetShortNotionalUsd()` / `notionalDriftBps()` (drift in bps
of the target; a closed short against a positive NAV reads 10,000; a
zero target with any open notional reads 10,000). The redesign keeps
that shape with the 1x target and adds the signed view the gate needs:
`effectiveLeverage = actualNotional / navUsd` (below 1 = under-hedged,
less inverse exposure than promised; above 1 = over-hedged, closer to
the liquidation boundary). The two directions are different risks and
must be reported separately, even though the starting band (§3) is
symmetric.

## 2. The accounting gate (before pricing, before release)

All reads in one gate evaluation must describe the same venue instant:
one call/block on a synchronous venue, or one venue sequence number
with a stated maximum age on an asynchronous one. Mixing a fresh
notional with a stale PnL is a mismatch by definition. The checks:

- **PnL cross-check:** `|unrealizedPnlUsd - sizeBtc * (entry - mark)|`
  within tolerance (starting parameter: the larger of US$ 1 and 1 bp
  of NAV — rounding room, not disagreement room). Example: size 3 BTC,
  entry US$ 60,000, mark US$ 45,000 implies PnL +US$ 45,000; a venue
  report of +US$ 44,900 disagrees by US$ 100, which is 7.4 bps of the
  US$ 135,000 NAV and fails a 1 bp (US$ 13.50) tolerance. Pricing
  pauses until the venue state and the formula agree again.
- **Bucket sum:** vault cash + venue margin equals the collateral
  bucket of the NAV identity (`docs/LAZY_SETTLEMENT.md` §1); queued
  escrow is in neither (it is not NAV, `docs/WEEKLY_BATCH.md` §1);
  accrued funding is since a monotonic watermark and enters once;
  pending fees are non-negative and leave exactly one bucket when
  deducted.
- **Known orders only:** at most one resize order in flight, and it is
  the order the vault placed (id, side, remaining size). An unknown
  open order or an unexpected position change — a manual trade, a
  venue-side adjustment — is a mismatch, not a surprise to absorb
  silently.
- **Prices agree:** venue mark fresh (legacy bound: 1 hour) and within
  100 bps of the dual-source oracle, which itself passes the legacy
  stale/divergence checks. The stablecoin mark `q` used for depeg
  marking (`docs/REDESIGN_USDC_1X.md` §4) is fresh; if the venue
  margins as if `q = 1` while the vault marks at `q`, that gap is
  reported in the gate event, since it moves the real liquidation
  boundary.
- **Zero states are explicit:** zero supply or zero NAV with an open
  notional is the terminal path (`docs/WEEKLY_BATCH.md` §4), not a
  pass; zero NAV with zero notional is the only quiet zero.

On mismatch: no batch prices, no payout or minted DOWN releases,
escrow stays locked and cancellation does not reopen (as already
specified for pending reconciliation), new deposit queueing pauses,
redemption queueing never pauses — the exit request is recorded even
while its settlement waits for trustworthy numbers. Risk-reducing
actions stay available: margin top-up and the emergency close are
never gated. If a mismatch cannot clear, the honest outcome is the
emergency procedure with the discrepancy published, not a priced batch
on unverified numbers.

## 3. The drift gate (after resize, before release)

After the batch resize (`docs/WEEKLY_BATCH.md` §2 step 4) and its
execution ladder (`docs/MAKER_EXECUTION.md` §3), release requires

```
|actualNotional - targetNotional| <= max(bandBps * target / 10,000, dust)
```

with starting parameters **band = 100 bps** and the same dust threshold
as the resize no-op (`docs/LAZY_SETTLEMENT.md` §3), so a tiny vault is
not forced to chase rounding. The 100 bps starting value is sized by
what it costs to be wrong at the band edge: on the weekly worked
example (post-flow NAV and target US$ 136,500, actual notional
US$ 45,000 before the resize, delta +US$ 91,500), passing requires the
actual notional to reach at least US$ 135,135 — at least US$ 90,135,
or 98.5%, of the delta filled. The residual exposure error at the edge
is US$ 1,365; a further 10% BTC move against it misstates performance
by US$ 136.50, i.e. 10 bps of NAV — the same order as one mint fee,
and visible in the gate event. A half-filled resize (actual
US$ 90,750, drift 3,352 bps, effective leverage 0.66x) fails by a wide
margin, as it should: releasing minted DOWN into a 0.66x hedge sells
a -1x promise the vault is not holding. The band value is a parameter
to fix with venue fill measurements before code, stated in code and
docs when fixed; tighter is safer for holders and harder on liveness,
and that trade-off must be made with fill data, not taste.

The same evaluation runs after a deviation adjustment, but with the
consequence already specified there: failure is reported drift and a
retry on the next trigger, never a paused redemption queue. And it
runs before the resize as a measurement only — the pre-resize drift
(6,703 bps in the worked example) is the reason the resize exists,
not a fault.

## 4. Restatement: the exit from a stuck drift gate

A resize can fail for reasons no retry fixes quickly (venue halt,
liquidity gap, slippage cap breached — `docs/MAKER_EXECUTION.md` §3).
Holding escrow hostage forever is not acceptable either, so after the
escalation deadline plus a stated grace (starting parameter: 24 hours
from the batch snapshot), anyone may crank a **restatement** if — and
only if — the accounting gate (§2) passes:

1. The NAV is recomputed from the actual buckets and published with
   the actual notional, signed drift and effective leverage. This is
   not a new price invention: the batch price was already struck from
   actuals, so restatement changes no holder's claim; it states
   plainly that the hedge is off target.
2. The batch's payouts and minted DOWN release at the struck price.
3. **New deposit queueing pauses** until a later resize brings drift
   inside the band. New money must not buy a mis-hedged vault
   unknowingly; existing holders, who already own the drift, keep
   their exit: redemption queueing and redemption settlement at the
   restated NAV continue, and each such batch still attempts its
   resize and re-runs both gates.
4. The deviation trigger keeps retrying the resize intra-epoch; the
   first successful resize inside the band clears the deposit pause
   automatically, with an event. No manual unpause to forget.

Restatement is never available through an accounting mismatch. Drift
can be disclosed and lived with briefly; unverifiable numbers cannot.

## 5. Events and public views

Every gate evaluation emits an event: trigger (batch pricing, batch
release, deviation, restatement), target, actual, signed drift bps,
effective leverage, each §2 check's measured value and tolerance, and
the verdict. The public views (`targetShortNotionalUsd()`,
`notionalDriftBps()`, effective leverage, gate state) must let any
holder reproduce the verdict from chain/venue reads — the proof-of-
reserves dashboard (roadmap Phase 3) reads these, it does not compute
its own second version. A second, divergent drift computation anywhere
is a bug by definition, like a second NAV.

## 6. What this spec does not decide

The parameter values (band, PnL tolerance, restatement grace, dust,
maximum read age on an async venue) are starting points to fix with
venue measurements before code. Also open: venue choice, the depeg
deposit-pause threshold and default payout asset
(`docs/REDESIGN_USDC_1X.md` §4–§5), launch limits, and anything about
mainnet or real money. None of these blocks writing the gate against
§§1–5. With this item specified, all five redesign checklist items
have specs; what remains of the checklist is implementation against
them, then the adapter itself.

## 7. Tests the implementation must ship with

- Natural drift does not pause snapshot pricing: the 5%-rise state
  (NAV US$ 85,500, actual US$ 94,500, drift 1,053 bps) prices a batch
  and records the drift; the same state after a failed resize does
  not release.
- Accounting mismatch pauses pricing and release: the US$ 100 PnL
  disagreement example, an unknown open order, a stale mark, a
  mark/oracle divergence beyond 100 bps, escrow leaking into the
  collateral bucket — each individually.
- Band edge: actual US$ 135,135 against target US$ 136,500 releases;
  US$ 135,134 does not (dust floor aside); half-filled US$ 90,750
  holds escrow with cancellation closed.
- Restatement: unavailable before the grace, unavailable through a
  mismatch at any time, releases at the struck price after it, pauses
  deposits, keeps redemptions settling, and clears automatically on
  the first in-band resize.
- Zero states: zero NAV with open notional takes the terminal path;
  a closed short against positive NAV reads 10,000 bps and fails
  release.
- Signed reporting: under- and over-hedged states of equal |drift|
  report opposite effective leverage and are distinguishable in the
  event and views.
