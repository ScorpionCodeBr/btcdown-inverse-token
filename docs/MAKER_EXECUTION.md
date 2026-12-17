# Maker-by-deviation execution — non-fill policy (Phase 2, item 4)

Status: design specification, with the ladder implemented against the
mock on 2026-12-15 (`placeMakerResize` / `advanceExecution` in
`contracts/interfaces/ILazyPerpAdapter.sol` and
`contracts/adapters/MockLazyPerpAdapter.sol`, 7 tests in
`test/MakerExecution.t.sol`), and wired into the vault the same day
through the async two-phase batch release (`beginEpochSettlement`
strikes the price and places the ladder, claims stay locked until
`finalizeEpochSettlement` reconciles the actual notional;
`retryEpochResize` re-places an unfilled ladder re-targeted at the
current NAV; 4 tests in `test/AsyncBatchRelease.t.sol`), and the
deviation crank was routed through it the same day
(`beginDeviationAdjustment` places the ladder with the deviation
leash, `finalizeDeviationAdjustment` reconciles before the reference
price moves to the trigger price, `retryDeviationResize` re-places an
unfilled ladder; neither the synchronous crank nor a batch prices
over a pending adjustment; 4 tests in
`test/DeviationMakerLadder.t.sol`, suite 186 pass / 1 skipped). The
real venue adapter remains. For
the direction approved on 2026-12-15
(USDC collateral, 1x short target, weekly batching, lazy settlement,
maker execution triggered by deviation, notional reconciliation — see
`docs/ROADMAP.md`, Phase 2, the accounting spec in
`docs/REDESIGN_USDC_1X.md`, the batch window in
`docs/WEEKLY_BATCH.md`, and the adapter interface in
`docs/LAZY_SETTLEMENT.md`). This document specifies how a resize delta
is executed and what happens when a maker order does not fill. It is
not code, not a deploy, and not a promise of return. No mainnet, no
real money. Where this spec and the legacy design (calendar/taker
rebalancing, full settlement per operation) conflict, this spec wins
for Phase 2 work.

## 1. The honest arithmetic that bounds this policy

Maker execution is worth having, but it is a small saving bought with
drift risk, and the policy is shaped by that ratio. At the project's
simulation cost model (maker 1.5 bps per side, taker 4.5 bps per
side — a cost model, not a venue quote), the weekly-batch worked
example in `docs/WEEKLY_BATCH.md` §2 resizes a delta of
US$ 91,500: maker fee US$ 13.73, taker fee US$ 41.18, saving
US$ 27.45. But while that order rests unfilled, the hedge is off
target by the unfilled part: a 1% BTC move against a fully unfilled
US$ 91,500 delta is US$ 915 of exposure error — 33x the fee saving.
The break-even adverse drift during the rest is exactly the fee gap,
3 bps. Conclusion, stated plainly so nobody over-sells maker
execution later: **rest times are short, repricing is mechanical, and
escalation to taker is a normal outcome, not a failure.** A policy
that rests for hours to save 3 bps while carrying 5%-band drift is
buying fees with leverage error. What maker-first actually buys is
avoiding the taker fee on the (common) quiet resize that fills
quickly near the mark; what it must never buy is a stale hedge.

## 2. When an order is placed

Exactly two triggers place a resize order, both trading only the
delta from the venue's actual notional (`docs/LAZY_SETTLEMENT.md`
§3), and at most one order is ever in flight (§5 there):

1. **Batch resize** — step 4 of weekly settlement
   (`docs/WEEKLY_BATCH.md` §2): resize toward the post-flow target.
   Payouts stay unreleased until reconciliation passes, so this
   order has a user-visible deadline and the shortest leash (§3).
2. **Deviation adjustment** — intra-epoch, when BTC moves strictly
   more than the stated band from the last resize reference
   (`deviationBandBps`, adopted 1000 bps = 10% (OWNER_DECISIONS #2),
   `docs/WEEKLY_BATCH.md` §3). The permissionless crank
   (`beginDeviationAdjustment()` / `finalizeDeviationAdjustment()`,
   implemented 2026-12-15 against the mock ladder, with
   `adjustForDeviation()` kept as the synchronous margin-safety
   bypass) never settles queued flows early and never resets the
   epoch; the ladder below is what a real venue must reproduce.

Margin safety outranks both: if margin approaches the venue
maintenance level, the top-up and any risk-reducing resize execute
immediately as taker (or the emergency close), without waiting for a
maker fill (`docs/LAZY_SETTLEMENT.md` §4). Maker-first applies only
while the position is safe to leave resting.

## 3. Order shape and the non-fill ladder

- **Post-only limit, priced off the mark.** Increasing the short is
  a sell: limit at or above the venue mark; decreasing is a buy:
  limit at or below it. Starting offset: 2 bps from the mark
  (parameter). An order that would cross the spread on placement is
  repriced to post-only or not placed — silently paying taker fees
  inside a "maker" policy is a bug by definition. If the venue
  cannot guarantee post-only, the adapter must check the fill's fee
  type and report it; a taker fill under this policy is recorded as
  an escalation (§4), never relabelled.
- **Rest window, then reprice toward the mark.** Starting
  parameters, to calibrate with venue measurements before code:
  batch resize rests 15 minutes per step; deviation adjustment
  rests 30 minutes per step (no payout waits on it). At each step
  expiry with no (or partial) fill, cancel and replace at half the
  previous offset (2 bps → 1 bp → 0, i.e. at the mark), recomputing
  the remaining delta from the actual notional after any partial
  fill. Offsets never go negative: the ladder never crosses the
  mark to chase.
- **Escalation deadline.** After the ladder is exhausted — starting
  parameters: 1 hour for a batch resize, 2 hours for a deviation
  adjustment — the remaining delta escalates to taker execution
  under a slippage cap (starting parameter: 10 bps from the mark at
  escalation). The cap is a hard bound, not a target: an order that
  cannot fill inside it does not fill at a worse price silently.
- **Still unfilled after escalation** (venue halt, liquidity gap,
  cap breached): the order is cancelled, the actual notional stays
  wherever it landed, and the state is reported as drift, never as
  filled. Consequences follow the existing rules, not new ones:
  batch payouts stay unreleased and pricing pauses under the
  reconciliation gate (checklist item 5); a deviation adjustment
  retries on the next trigger evaluation. Retries recompute delta
  from actuals every time; no retry ever assumes a previous fill.

## 4. Partial fills, cancellation, and stale state

- A partial fill is progress, not a state to unwind: the filled part
  stands (entry re-weighted or PnL realized pro-rata per
  `docs/LAZY_SETTLEMENT.md` §3), the remainder continues down the
  ladder with a recomputed delta, and a remainder below the dust
  threshold ends the resize as success-with-no-order.
- Cancel/replace is atomic in intent: the replacement is placed only
  after the venue confirms the cancel, or via the venue's native
  amend. Two live orders that could together overshoot the delta
  are forbidden, including during a cancel that times out — on
  timeout the adapter reads the venue's actual open orders and size
  before placing anything.
- If the mark goes stale or diverges from the dual-source oracle
  beyond the stated band while an order rests, the order is
  cancelled and no new order is placed until prices agree again
  (`docs/LAZY_SETTLEMENT.md` §2). Resting a limit priced off a mark
  the venue would not liquidate at invites adverse selection exactly
  when the price is wrong.
- Every placement, reprice, partial fill, escalation, cancel and
  expiry emits an event with trigger type, delta, limit price,
  offset step, filled size, fee and fee type (maker/taker), so the
  realized execution cost is reconstructible and the maker saving
  claimed in §1 can be audited against what actually happened —
  including how often escalation ate it.

## 5. What this spec does not decide

The parameter values above (deviation band, offset, rest windows,
ladder length, slippage cap, dust threshold) are starting points to
fix with venue measurements before code, not settled constants; each
must be stated in code and docs when fixed. Also open: venue choice,
the depeg deposit-pause threshold and
default payout asset (`docs/REDESIGN_USDC_1X.md` §4–§5), launch
limits, and anything about mainnet or real money. None of these
blocks writing the execution state machine against §§2–4.

## 6. Tests the implementation must ship with

- Ladder mechanics: offset halving per step, never crossing the
  mark, post-only enforcement (a crossing placement is repriced or
  rejected, never filled as taker under a maker label).
- Escalation at the deadline for both trigger types, slippage cap
  respected, and still-unfilled-after-escalation leaving drift
  reported with payouts unreleased.
- Partial fill mid-ladder: delta recomputed from actual notional,
  dust remainder ends the resize, no double-order during
  cancel/replace (including cancel timeout).
- Margin-safety path bypasses the ladder entirely; stale/divergent
  mark cancels a resting order and blocks replacement.
- Fee-type accounting: maker vs taker fills recorded as what they
  were, pending fees bucket consistent after each outcome
  (`docs/LAZY_SETTLEMENT.md` §1).
