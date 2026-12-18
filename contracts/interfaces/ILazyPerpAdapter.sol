// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title ILazyPerpAdapter — Phase 2 perp adapter with lazy settlement
/// @notice Implements the interface specified in `docs/LAZY_SETTLEMENT.md`
///         for the direction approved on 2026-12-15 (USDC collateral, 1x
///         short target, weekly batching, lazy settlement, maker execution
///         by deviation, notional reconciliation). The NAV identity is
///         `navUsd = collateralUsd + unrealizedPnlUsd + accruedFundingUsd
///         - pendingFeesUsd - insuranceFundUsd` (the insurance earmark is
///         the vault's, not a venue bucket), the terms are disjoint, and every
///         venue event moves value between buckets exactly once — a bucket
///         move never changes the NAV. There is no settlePnl/settleFunding
///         on the pricing path: pricing reads the buckets, it never forces
///         a realization, a swap, or a transfer just to know the price.
/// @dev USD values with 18 decimals; prices with 8 decimals (Chainlink
///      standard); BTC size with 18 decimals. The legacy `IPerpAdapter`
///      (settle everything in wBTC on every operation, 2x target) stays as
///      the Phase 1 skeleton, kept as tested history now that BTCDownVaultV2
///      implements this interface; where
///      the two conflict, this interface wins for Phase 2 work. No mainnet,
///      no real money.
interface ILazyPerpAdapter {
    /// @notice The single resize order that may be in flight (spec §5).
    /// @dev `orderId == 0` means no pending order. A pending order never
    ///      changes `shortNotionalUsd()` until the fill is confirmed by
    ///      reading the venue's actual size — pending is not filled.
    struct PendingOrder {
        uint256 orderId;
        uint256 targetNotionalUsd;
        bool isIncrease;
        uint256 sizeBtc;
        uint256 placedAt;
        uint256 expiry;
    }

    /// @notice Actual short notional at the venue mark price (USD, 18 dec).
    ///         This is the reconciliation instrument: it reports the venue's
    ///         actual state, never the vault's assumption or a pending
    ///         order's target.
    function shortNotionalUsd() external view returns (uint256);

    /// @notice Actual short size in BTC (18 dec), for the PnL cross-check
    ///         `size * (entry - mark)` (spec §2).
    function shortSizeBtc() external view returns (uint256);

    /// @notice Weighted entry price of the open short (8 dec); 0 if flat.
    function entryPrice() external view returns (uint256);

    /// @notice Unrealized PnL of the short at `markPrice` (USD, 18 dec,
    ///         signed: positive = short profit). One NAV bucket.
    function unrealizedPnlUsd(uint256 markPrice) external view returns (int256);

    /// @notice Funding accrued since the credit watermark, not yet credited
    ///         to margin (USD, 18 dec, signed). One NAV bucket: funding
    ///         already credited to margin is never also reported here.
    function accruedFundingUsd() external view returns (int256);

    /// @notice Fees owed but not yet deducted by the venue (USD, 18 dec).
    ///         One NAV bucket: a deducted fee leaves this bucket in the
    ///         same read in which margin falls by the same amount.
    function pendingFeesUsd() external view returns (uint256);

    /// @notice Margin posted at the venue (USD, 18 dec), excluding
    ///         unrealized PnL and funding not yet credited. Part of the
    ///         `collateralUsd` NAV bucket (vault cash is the other part).
    function marginUsd() external view returns (uint256);

    /// @notice The venue's own collateral-balance read (USD, 18 dec): an
    ///         independent second reading of the same bucket `marginUsd()`
    ///         reports, so the vault can run the bucket-sum check
    ///         (RECONCILIATION_GATE §2: vault cash + venue margin equals
    ///         the collateral bucket; queued escrow is in neither). On a
    ///         real venue these are two distinct reads (position margin
    ///         vs account collateral balance); a gap between them — a
    ///         manual withdrawal, a venue-side adjustment, escrow leaking
    ///         into the bucket — is an accounting mismatch, not a number
    ///         to price through. Bucket moves (realization, funding
    ///         credit, fee deduction) move both readings together.
    function collateralBucketUsd() external view returns (uint256);

    /// @notice Margin withdrawable without breaching venue maintenance
    ///         margin (USD, 18 dec). The liquidity waterfall and the
    ///         liquidation boundary read this, not the NAV (spec §4).
    function availableMarginUsd() external view returns (uint256);

    /// @notice Venue mark price (8 dec) and when it was last updated. The
    ///         mark prices the PnL; a stale mark, or one divergent from the
    ///         vault's dual-source oracle beyond the stated band, pauses
    ///         batch pricing (spec §2, reconciliation gate).
    function markPrice() external view returns (uint256 price, uint256 updatedAt);

    /// @notice The resize order currently in flight, if any (spec §5).
    function pendingOrder() external view returns (PendingOrder memory);

    /// @notice Trades only `delta = targetNotionalUsd - shortNotionalUsd()`
    ///         computed from the actual notional, never close/reopen
    ///         (spec §3). Increase: adds size at the fill price, entry
    ///         becomes the size-weighted average, no PnL realized.
    ///         Decrease: reduces size pro-rata, the closed fraction's PnL
    ///         is realized into margin (bucket move, NAV unchanged), the
    ///         remainder's entry is unchanged. A delta within the dust
    ///         threshold is a no-op that still reports success-with-no-order
    ///         (returns order id 0), so a batch never pays a fee to chase
    ///         rounding. At most one order is in flight: a resize while one
    ///         is pending either replaces it under the non-fill policy
    ///         (`docs/MAKER_EXECUTION.md`) or reverts — it never stacks a
    ///         second order that could double the delta.
    /// @return orderId Identifier of the placed order, or 0 if no order was
    ///         placed (dust delta). A returned id is not a fill: the actual
    ///         notional is only what `shortNotionalUsd()` later reads.
    function resizeShort(uint256 targetNotionalUsd) external returns (uint256 orderId);

    /// @notice Places the resize delta as a post-only maker limit order
    ///         under the non-fill ladder of `docs/MAKER_EXECUTION.md` §§2-4
    ///         instead of executing synchronously: priced off the mark on
    ///         the non-crossing side (increase = sell at/above mark,
    ///         decrease = buy at/below), resting for the trigger's rest
    ///         window, repriced toward the mark (offset halving, never
    ///         crossing) at each step expiry, and escalated to taker under
    ///         a slippage cap at the trigger's deadline. `isBatch` selects
    ///         the batch leash (shorter: payouts wait on it) versus the
    ///         deviation leash. A dust delta is success-with-no-order
    ///         (returns 0); a second order while one is in flight reverts
    ///         — orders never stack. Placing is not filling:
    ///         `shortNotionalUsd()` moves only on a confirmed fill, and a
    ///         still-unfilled escalation leaves reported drift, never a
    ///         priced-as-filled state. Vault only. Margin safety bypasses
    ///         this path entirely (immediate taker / emergency close).
    /// @return orderId Identifier of the resting order, or 0 for dust.
    function placeMakerResize(uint256 targetNotionalUsd, bool isBatch) external returns (uint256 orderId);

    /// @notice Permissionless crank advancing the resting maker order one
    ///         step: records any venue fill, reprices at a step expiry,
    ///         escalates to taker (slippage-capped) at the deadline, and
    ///         cancels without replacement while the mark is stale or
    ///         divergent (spec §4). Recomputes the remaining delta from
    ///         the actual notional every time; a remainder within dust
    ///         ends the resize as success-with-no-order. Anyone may call
    ///         it — execution must not wait on the owner.
    /// @return advanced True if an order was in flight and was acted on.
    function advanceExecution() external returns (bool advanced);

    /// @notice Posts stablecoin margin from the vault to the venue
    ///         (spec §4: cash moves for margin safety and to fund the
    ///         hedge). Transfers `amountUsd` worth of collateral (USD,
    ///         18 dec) from the vault and raises the margin bucket by the
    ///         same amount — a bucket move inside `collateralUsd`, NAV
    ///         unchanged. Vault only.
    function depositMarginUsd(uint256 amountUsd) external;

    /// @notice Withdraws stablecoin margin from the venue back to the
    ///         vault (spec §4: net batch payout beyond vault cash draws on
    ///         available margin before any partial decrease). Transfers
    ///         `amountUsd` worth of collateral (USD, 18 dec) to the vault
    ///         and lowers the margin bucket by the same amount — NAV
    ///         unchanged. Must revert above `availableMarginUsd()`: margin
    ///         backing the open short is not withdrawable cash. Vault only.
    function withdrawMarginUsd(uint256 amountUsd) external;

    /// @notice Emergency full close (spec §3): realizes all PnL and funding
    ///         exactly once — funding already credited to margin is not
    ///         settled again — deducts pending fees, and leaves notional,
    ///         accrued funding and pending fees at zero, which the vault
    ///         verifies before unpausing anything. Idempotent when flat:
    ///         a second call settles nothing and returns zeros.
    /// @return realizedPnlUsd PnL realized into margin (USD, 18 dec, signed).
    /// @return fundingSettledUsd Accrued funding credited to margin by this
    ///         call (USD, 18 dec, signed); 0 if it was already credited.
    function closeAll() external returns (int256 realizedPnlUsd, int256 fundingSettledUsd);
}
