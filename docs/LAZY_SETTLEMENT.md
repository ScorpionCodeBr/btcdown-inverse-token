# Lazy settlement — adapter interface (Phase 2, item 3)

Status: design specification for the direction approved on 2026-12-15
(USDC collateral, 1x short target, weekly batching, lazy settlement,
maker execution triggered by deviation, notional reconciliation — see
`docs/ROADMAP.md`, Phase 2, the accounting spec in
`docs/REDESIGN_USDC_1X.md`, and the batch window in
`docs/WEEKLY_BATCH.md`). This document specifies what the perp adapter
interface must expose so the NAV can carry unrealized amounts and only
the delta ever trades. It is not code, not a deploy, and not a promise
of return. No mainnet, no real money. The legacy interface
(`contracts/interfaces/IPerpAdapter.sol`: `settlePnl` and
`settleFunding` realizing everything in wBTC on every operation, then
`adjustShort` to a 2x target) stays as the Phase 1 skeleton until this
redesign replaces it; where this spec and the legacy design conflict,
this spec wins for Phase 2 work. Update 2026-12-15: the interface and a
synchronous mock are implemented against §§1–6
(`contracts/interfaces/ILazyPerpAdapter.sol`,
`contracts/adapters/MockLazyPerpAdapter.sol`, tests in
`test/MockLazyPerpAdapter.t.sol`); the mock fills instantly at its mark,
so async pending/partial-fill behaviour (§5) is still only specified,
not modelled, until the real adapter.

## 1. The one rule: bucket moves never change the NAV

The NAV identity is the single one from `docs/REDESIGN_USDC_1X.md` §2:

```
navUsd = collateralUsd + unrealizedPnlUsd + accruedFundingUsd
       - pendingFeesUsd
```

Lazy settlement works only if the four terms are disjoint buckets and
every venue event moves value between buckets exactly once:

- `collateralUsd`: stablecoin in the vault plus margin posted at the
  venue, marked at the depeg price `q`, **excluding** unrealized PnL
  and funding not yet credited. If the venue auto-credits funding (or
  realized PnL) into the margin balance, that amount leaves its old
  bucket and enters this one in the same read — the adapter keeps a
  watermark of what has already been credited, so credited funding is
  never also reported as accrued.
- `unrealizedPnlUsd`: short PnL at the venue mark price, signed.
  Realizing part of it (a partial decrease, §3) moves that part into
  `collateralUsd`; the remainder stays here. The sum does not change.
- `accruedFundingUsd`: funding accrued since the watermark, signed,
  not yet credited to margin. It enters the NAV once, when it accrues,
  not again when it is credited.
- `pendingFeesUsd`: execution/funding fees owed but not yet deducted
  by the venue. When the venue deducts a fee from margin, the amount
  leaves this bucket and `collateralUsd` falls by the same amount;
  deducting it in both places, or in neither, is a bug by definition,
  like a second NAV computation.

Corollary: there is no `settlePnl`/`settleFunding` call on the pricing
path. Pricing a batch reads the four buckets; it never forces a
realization, a swap, or a transfer just to know the price. Cash moves
only for the reasons in §4.

## 2. Reads the interface must expose

All USD values 18 decimals, prices 8 decimals, as today. Every read
must reflect the venue's actual state, never the vault's assumption:

- `shortNotionalUsd()` — actual notional at the venue mark price.
  This is the reconciliation instrument (`notionalDriftBps()` in the
  legacy vault keeps its shape, with the 1x target); a pending order
  does not change it until it fills (§5).
- `shortSizeBtc()` and `entryPrice()` — actual size and weighted
  entry, so unrealized PnL can be cross-checked against
  `size * (entry - mark)` instead of trusted blindly. A mismatch
  beyond rounding pauses pricing (item 5 gate).
- `unrealizedPnlUsd(markPrice)` — signed, at the venue mark.
- `accruedFundingUsd()` — signed, since the watermark (§1).
- `pendingFeesUsd()` — fees owed, not yet deducted.
- `marginUsd()` and `availableMarginUsd()` — margin posted and the
  part withdrawable without breaching venue maintenance margin; the
  liquidity waterfall (§4) and the liquidation boundary read these,
  not the NAV.
- `markPrice()` with its timestamp. The venue mark prices the PnL;
  the vault's dual-source oracle (stale or >1% divergent aborts, as
  today) prices the target and the batch. If mark and oracle diverge
  beyond the stated band, or the mark is stale, batch pricing pauses
  — pricing holders off a mark the venue would not liquidate at, or
  vice versa, transfers value between entering and exiting holders.

## 3. Writes: delta-only resize, never close/reopen

- `resizeShort(targetNotionalUsd)` trades only
  `delta = target - shortNotionalUsd()` (actual, not assumed). Below
  a dust threshold (parameter, to fix before code) it is a no-op that
  still reports success-with-no-order, so a batch never pays a fee to
  chase rounding.
- **Increase** (delta > 0): adds size at the fill price; entry becomes
  the size-weighted average. No PnL is realized and the NAV identity
  is unchanged by the resize itself, fees aside.
- **Decrease** (delta < 0): reduces size pro-rata; the closed
  fraction's PnL is realized into margin (bucket move, §1) and the
  entry of the remainder is unchanged. Venues that realize differently
  (e.g. FIFO lots) must still report size/entry/PnL so §2's
  cross-check holds after the fill.
- **Full close** exists only on the emergency path (`closeAll`, as
  today): it realizes all PnL and funding exactly once — funding
  already credited to margin is not settled again — and leaves
  notional, accrued funding and pending fees at zero, which the vault
  verifies before unpausing anything. If the net debt exceeds the
  posted margin (NAV <= 0: funding owed past the margin, or a
  >+100% price jump), the emulated venue caps the cash settlement at
  the margin and writes down the excess (`InsolventCloseWriteDown`),
  returning the full PnL/funding truthfully: the close terminates
  instead of reverting and leaving the short open in a dead vault.
  Labelled emulation of liquidation/ADL; a real adapter's
  insolvency behaviour is a post-v1.0 limit.
- Worked examples (simulation convention, verified by direct
  arithmetic). Start: NAV US$ 90,000, 900 DOWN at US$ 100, short
  1 BTC opened at BTC US$ 90,000 (notional US$ 90,000, 1x).
  - BTC halves to US$ 45,000: unrealized PnL +US$ 45,000, NAV
    US$ 135,000, DOWN US$ 150, actual notional US$ 45,000. Resize to
    the US$ 135,000 target trades delta +US$ 90,000 (adds 2 BTC at
    US$ 45,000); size 3 BTC, weighted entry
    (1×90,000 + 2×45,000)/3 = US$ 60,000, unrealized PnL still
    3×(60,000−45,000) = +US$ 45,000. Nothing was closed or realized
    to rebalance a −50% week.
  - BTC rises 50% to US$ 135,000: unrealized PnL −US$ 45,000, NAV
    US$ 45,000, DOWN US$ 50, actual notional US$ 135,000. Resize to
    the US$ 45,000 target trades delta −US$ 90,000, closing 2/3 of
    the position: realized loss −US$ 30,000 moves to margin
    (collateral US$ 90,000 → US$ 60,000), remaining 1/3 BTC keeps
    entry US$ 90,000 and unrealized PnL −US$ 15,000, NAV still
    60,000 − 15,000 = US$ 45,000.
  - Funding: +US$ 900 accrued (1% of NAV) reads NAV US$ 90,900
    immediately; when the venue credits it to margin, collateral
    becomes US$ 90,900 and accrued funding zero — NAV US$ 90,900
    both before and after the credit.

## 4. When cash actually moves

Lazy does not mean never. Cash moves only for:

1. **Net batch payout.** Redemptions net against deposits first
   (`docs/WEEKLY_BATCH.md` §2). If the net payout exceeds vault cash,
   the adapter withdraws from available margin; only if available
   margin is insufficient does a partial decrease realize PnL to free
   cash — sized to the payout plus the margin buffer, never a full
   close. A redemption must never fail because profit is "unrealized"
   while the NAV says it exists.
2. **Margin safety.** If a price rise pushes margin toward the venue
   maintenance level, vault cash tops up margin before the deviation
   resize, so the hedge is not liquidated while a maker order rests.
   The buffer level is a parameter to fix with venue measurements.
3. **Fees and funding debits** the venue takes from margin, accounted
   as bucket moves (§1), never as surprise NAV changes.

The exit swap to BTC, when elected, stays outside the adapter
(`docs/REDESIGN_USDC_1X.md` §5): the adapter settles in the
stablecoin, so the legacy USDC→wBTC swap inside `settlePnl`/
`settleFunding` (and its unmodelled cost) disappears with the legacy
denomination instead of being carried into Phase 2.

## 5. Async fills: pending is not filled

- `resizeShort` returns an order identifier and the adapter exposes
  `pendingOrder()` (target, side, size, placed-at, expiry). At most
  one resize order is in flight; a new resize while one is pending
  either replaces it under the non-fill policy (checklist item 4) or
  reverts — it never stacks a second order that could double the
  delta.
- Until the fill is confirmed by reading the venue's actual size,
  `shortNotionalUsd()` keeps reporting the pre-order notional, batch
  payouts stay unreleased (`docs/WEEKLY_BATCH.md` §2 step 5), and no
  price is struck as if the target were reached. A failed, expired or
  partially filled order leaves the actual notional wherever it
  landed; the next resize recomputes delta from that actual value.
- Every fill, partial fill, expiry and bucket-moving credit emits an
  event with size, price, fee and the post-event buckets, so the NAV
  history is reconstructible off-chain without trusting the adapter.

## 6. Tests the implementation must ship with

- NAV invariance under pure bucket moves: funding credit, partial
  decrease realization, fee deduction (the §3 examples as fixtures).
- Delta computed from actual notional after a partial fill and after
  a failed order; dust delta is a no-op.
- Double-count guards: credited funding not in accrued, deducted fee
  not in pending, emergency close settling funding exactly once.
- Stale/divergent mark pauses pricing; PnL cross-check
  `size * (entry - mark)` mismatch pauses pricing.
- Net payout larger than vault cash withdraws margin, then realizes
  only the needed fraction; redemption never reverts for unrealized
  profit.

## 7. What this spec does not decide

Venue choice, the maker non-fill policy (checklist item 4: rest time,
repricing, escalation), the drift band value (item 5), the dust
threshold and margin-buffer parameters, the depeg deposit-pause
threshold and default payout asset (`docs/REDESIGN_USDC_1X.md` §4–§5),
launch limits, and anything about mainnet or real money. None of
these blocks writing the adapter interface and its mock against
§§1–6; each value must be stated in code and docs when fixed, not
silently defaulted.
