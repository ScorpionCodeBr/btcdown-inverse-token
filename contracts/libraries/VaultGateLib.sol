// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../BTCDownVaultV2.sol";
import "./VaultAccountingLib.sol";

/// @title VaultGateLib — reconciliation gate measurement and snapshot
/// @notice External library (delegatecall) split out of `BTCDownVaultV2`
///         for the EIP-170 runtime limit; behaviour unchanged (see
///         VaultAccountingLib header). Implements the measurement of
///         docs/RECONCILIATION_GATE.md §§2-3, 5: every §2 check's
///         reading, so any holder can reproduce the verdict from the
///         event or from `gateState()` — no second, divergent drift
///         computation anywhere.
library VaultGateLib {
    uint256 internal constant BPS = 10_000;
    uint256 internal constant MAX_PRICE_AGE = 1 hours;
    uint256 internal constant MAX_DIVERGENCE_BPS = 100;

    /// @notice Every gate evaluation that does not revert (§5). A failing
    ///         evaluation reverts with its specific error, which rolls the
    ///         event back with the rest of the transaction — the failing
    ///         verdict stays reproducible off the revert path via the
    ///         non-reverting `gateState()` view.
    event GateEvaluated(
        BTCDownVaultV2.GateTrigger indexed trigger,
        bool accountingPass,
        bool driftInBand,
        uint256 targetNotionalUsd,
        uint256 actualNotionalUsd,
        int256 signedDriftBps,
        uint256 effectiveLeverageBps,
        int256 pnlReportedUsd,
        int256 pnlImpliedUsd,
        uint256 pnlToleranceUsd,
        uint256 markPrice,
        uint256 oraclePrice,
        uint256 divergenceBps,
        uint256 collateralQ,
        uint256 pendingOrderId
    );
    /// @notice Companion to GateEvaluated (§§2, 5): the bucket-sum and
    ///         known-orders readings of the same evaluation, split into
    ///         a second event because one flat event with every §2 value
    ///         exceeds the compiler stack. Same transaction, same verdict.
    event GateAccountingEvaluated(
        BTCDownVaultV2.GateTrigger indexed trigger,
        uint256 marginUsd,
        uint256 collateralBucketUsd,
        uint256 bucketDiffUsd,
        uint256 expectedOrderId,
        bool knownOrder
    );

    error StalePrice();
    error PriceDivergence();
    error AccountingMismatch();
    error UnknownOrder(uint256 pendingOrderId, uint256 expectedOrderId);
    error BucketSumMismatch(uint256 marginUsd, uint256 collateralBucketUsd);
    error PendingOrderExists();
    error DriftTooHigh();

    /// @notice The current gate verdict with every measured value (§5).
    ///         Reporting read: never reverts — stale/divergent prices, a
    ///         pending order or a PnL mismatch read as
    ///         `accountingPass == false` with the offending values in
    ///         place, so a holder can reproduce why pricing is paused
    ///         without sending a reverting transaction.
    function gateState(BTCDownVaultV2.State storage s)
        external
        view
        returns (BTCDownVaultV2.GateState memory)
    {
        return measureInternal(s);
    }

    function measureInternal(BTCDownVaultV2.State storage s)
        internal
        view
        returns (BTCDownVaultV2.GateState memory g)
    {
        g.collateralQ = VaultAccountingLib.collateralPriceInternal(s);
        if (address(s.adapter) == address(0)) return g;
        g.actualNotionalUsd = s.adapter.shortNotionalUsd();
        g.pendingOrderId = s.adapter.pendingOrder().orderId;
        g.marginUsd = s.adapter.marginUsd();
        g.collateralBucketUsd = s.adapter.collateralBucketUsd();
        g.bucketDiffUsd = g.marginUsd > g.collateralBucketUsd
            ? g.marginUsd - g.collateralBucketUsd
            : g.collateralBucketUsd - g.marginUsd;
        g.expectedOrderId = s.expectedOrderId;
        g.knownOrder = g.pendingOrderId == 0 || g.pendingOrderId == s.expectedOrderId;
        int256 nav = VaultAccountingLib.navUsdInternal(s);
        g.targetNotionalUsd = nav > 0 ? VaultAccountingLib.targetForNavInternal(s, uint256(nav)) : 0;
        if (g.targetNotionalUsd == 0) {
            g.signedDriftBps = g.actualNotionalUsd > 0 ? int256(BPS) : int256(0);
        } else {
            g.signedDriftBps =
                ((int256(g.actualNotionalUsd) - int256(g.targetNotionalUsd)) * int256(BPS))
                / int256(g.targetNotionalUsd);
        }
        // Effective leverage is against NAV, not the (possibly
        // intelligence-scaled) target: 10,000 = exactly -1x.
        if (nav > 0) g.effectiveLeverageBps = (g.actualNotionalUsd * BPS) / uint256(nav);
        g.driftInBand = driftWithinBandInternal(s, g.targetNotionalUsd);
        bool fresh = true;
        try s.btcOracle.getPrice() returns (uint256 price, uint256 updatedAt) {
            g.oraclePrice = price;
            if (price == 0 || updatedAt > block.timestamp || block.timestamp - updatedAt > MAX_PRICE_AGE) {
                fresh = false;
            }
        } catch {
            fresh = false;
        }
        try s.collateralOracle.getPrice() returns (uint256 q, uint256 qAt) {
            if (q == 0 || qAt > block.timestamp || block.timestamp - qAt > MAX_PRICE_AGE) fresh = false;
        } catch {
            fresh = false;
        }
        (uint256 mark, uint256 markAt) = s.adapter.markPrice();
        g.markPrice = mark;
        if (mark == 0 || markAt > block.timestamp || block.timestamp - markAt > MAX_PRICE_AGE) {
            fresh = false;
        }
        if (mark > 0 && g.oraclePrice > 0) {
            uint256 hi = mark > g.oraclePrice ? mark : g.oraclePrice;
            uint256 lo = mark > g.oraclePrice ? g.oraclePrice : mark;
            g.divergenceBps = ((hi - lo) * BPS) / lo;
        }
        uint256 size = s.adapter.shortSizeBtc();
        if (size > 0 && mark > 0) {
            g.pnlImpliedUsd = (int256(size) * (int256(s.adapter.entryPrice()) - int256(mark))) / 1e8;
            g.pnlReportedUsd = s.adapter.unrealizedPnlUsd(mark);
        }
        uint256 navAbs = nav >= 0 ? uint256(nav) : uint256(-nav);
        g.pnlToleranceUsd = navAbs / BPS;
        if (g.pnlToleranceUsd < 1e18) g.pnlToleranceUsd = 1e18; // US$ 1
        int256 pnlDiff = g.pnlReportedUsd > g.pnlImpliedUsd
            ? g.pnlReportedUsd - g.pnlImpliedUsd
            : g.pnlImpliedUsd - g.pnlReportedUsd;
        g.accountingPass = fresh && g.divergenceBps <= MAX_DIVERGENCE_BPS && g.pendingOrderId == 0
            && g.knownOrder && g.bucketDiffUsd <= g.pnlToleranceUsd
            && uint256(pnlDiff) <= g.pnlToleranceUsd;
    }

    function emitGateInternal(BTCDownVaultV2.State storage s, BTCDownVaultV2.GateTrigger trigger) internal {
        // A filled/cancelled order is no longer expected: clear the stale
        // id so a later venue order reusing reads cannot pass as known.
        if (address(s.adapter) != address(0) && s.adapter.pendingOrder().orderId == 0) {
            s.expectedOrderId = 0;
        }
        BTCDownVaultV2.GateState memory g = measureInternal(s);
        emit GateEvaluated(
            trigger,
            g.accountingPass,
            g.driftInBand,
            g.targetNotionalUsd,
            g.actualNotionalUsd,
            g.signedDriftBps,
            g.effectiveLeverageBps,
            g.pnlReportedUsd,
            g.pnlImpliedUsd,
            g.pnlToleranceUsd,
            g.markPrice,
            g.oraclePrice,
            g.divergenceBps,
            g.collateralQ,
            g.pendingOrderId
        );
        emit GateAccountingEvaluated(
            trigger, g.marginUsd, g.collateralBucketUsd, g.bucketDiffUsd, g.expectedOrderId, g.knownOrder
        );
    }

    /// @dev Snapshot reads with the accounting-mismatch gate (item 5):
    ///      fresh, agreeing prices and a PnL that cross-checks against
    ///      size * (entry - mark), or nothing prices. A pending resize
    ///      order also blocks pricing: pending is not filled.
    function snapshotInternal(BTCDownVaultV2.State storage s, BTCDownVaultV2.GateTrigger trigger)
        internal
        returns (int256 nav, uint256 q, uint256 supply, uint256 btcPrice)
    {
        btcPrice = VaultAccountingLib.freshPriceInternal(s.btcOracle);
        q = VaultAccountingLib.freshPriceInternal(s.collateralOracle);
        (uint256 mark, uint256 markAt) = s.adapter.markPrice();
        if (mark == 0 || markAt > block.timestamp || block.timestamp - markAt > MAX_PRICE_AGE) {
            revert StalePrice();
        }
        uint256 hi = mark > btcPrice ? mark : btcPrice;
        uint256 lo = mark > btcPrice ? btcPrice : mark;
        if (((hi - lo) * BPS) / lo > MAX_DIVERGENCE_BPS) revert PriceDivergence();
        uint256 pendingId = s.adapter.pendingOrder().orderId;
        if (pendingId != 0) {
            // Known-orders (§2): our own resting resize blocks pricing as
            // pending-not-filled; an order we never placed is a mismatch.
            if (pendingId != s.expectedOrderId) revert UnknownOrder(pendingId, s.expectedOrderId);
            revert PendingOrderExists();
        }
        nav = VaultAccountingLib.navUsdInternal(s);
        supply = s.down.totalSupply();
        checkBucketSumInternal(s, nav);
        checkPnlCrossCheckInternal(s, mark, nav);
        emitGateInternal(s, trigger); // §5: the passing evaluation, fully measured
    }

    /// @dev Drift gate (RECONCILIATION_GATE §3): release requires
    ///      |actual - target| <= max(bandBps * target / 10,000, dust).
    function driftWithinBandInternal(BTCDownVaultV2.State storage s, uint256 target)
        internal
        view
        returns (bool)
    {
        uint256 actual = s.adapter.shortNotionalUsd();
        uint256 diff = actual > target ? actual - target : target - actual;
        uint256 band = (target * s.driftBandBps) / BPS;
        if (band < s.dustUsd) band = s.dustUsd;
        return diff <= band;
    }

    function checkDriftInternal(BTCDownVaultV2.State storage s, uint256 target) internal view {
        if (!driftWithinBandInternal(s, target)) revert DriftTooHigh();
    }

    /// @dev Bucket-sum gate (RECONCILIATION_GATE §2): the venue margin
    ///      bucket the NAV identity consumes must agree with the venue's
    ///      independent collateral-balance read, within the same
    ///      max(US$ 1, 1 bp of NAV) rounding tolerance as the PnL
    ///      cross-check. Queued escrow sits in vault cash excluded from
    ///      both reads, so it can never leak into the bucket silently.
    function checkBucketSumInternal(BTCDownVaultV2.State storage s, int256 nav) internal view {
        uint256 margin = s.adapter.marginUsd();
        uint256 bucket = s.adapter.collateralBucketUsd();
        uint256 diff = margin > bucket ? margin - bucket : bucket - margin;
        uint256 navAbs = nav >= 0 ? uint256(nav) : uint256(-nav);
        uint256 tolerance = navAbs / BPS;
        if (tolerance < 1e18) tolerance = 1e18; // US$ 1
        if (diff > tolerance) revert BucketSumMismatch(margin, bucket);
    }

    /// @dev PnL cross-check (RECONCILIATION_GATE §2): venue-reported
    ///      unrealized PnL must agree with size * (entry - mark) within
    ///      the larger of US$ 1 and 1 bp of NAV — rounding room, not
    ///      disagreement room.
    function checkPnlCrossCheckInternal(BTCDownVaultV2.State storage s, uint256 mark, int256 nav) internal view {
        uint256 size = s.adapter.shortSizeBtc();
        if (size == 0) return;
        int256 implied = (int256(size) * (int256(s.adapter.entryPrice()) - int256(mark))) / 1e8;
        int256 reported = s.adapter.unrealizedPnlUsd(mark);
        int256 diff = reported > implied ? reported - implied : implied - reported;
        uint256 navAbs = nav >= 0 ? uint256(nav) : uint256(-nav);
        uint256 tolerance = navAbs / BPS;
        if (tolerance < 1e18) tolerance = 1e18; // US$ 1
        if (uint256(diff) > tolerance) revert AccountingMismatch();
    }
}
