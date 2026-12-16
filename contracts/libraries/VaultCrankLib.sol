// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../BTCDownVaultV2.sol";
import "./VaultAccountingLib.sol";
import "./VaultGateLib.sol";
import "./VaultIntelligenceLib.sol";

/// @title VaultCrankLib — deviation and intelligence resize cranks
/// @notice External library (delegatecall) split out of `BTCDownVaultV2`
///         for the EIP-170 runtime limit; behaviour unchanged (see
///         VaultAccountingLib header). One owner of the resize at a
///         time: a priced-but-unreleased batch, a pending deviation
///         ladder and a pending intelligence ladder each block the
///         others. `batchPriced` is the vault's
///         `pendingBatch[nextEpochToSettle].priced` read, passed in
///         because the batch mapping stays on the vault. The
///         nonReentrant gate stays on the vault wrappers.
library VaultCrankLib {
    uint256 internal constant BPS = 10_000;
    uint256 internal constant MAX_PRICE_AGE = 1 hours;

    event DeviationAdjustmentBegun(
        address indexed caller,
        uint256 referencePriceUsd,
        uint256 triggerPriceUsd,
        uint256 targetNotionalUsd,
        uint256 actualBeforeUsd,
        uint256 orderId
    );
    event DeviationResizeRetried(
        uint256 targetNotionalUsd, uint256 actualNotionalUsd, uint256 orderId
    );
    event DeviationAdjusted(
        address indexed caller,
        uint256 referencePriceUsd,
        uint256 triggerPriceUsd,
        uint256 targetNotionalUsd,
        uint256 actualBeforeUsd,
        uint256 actualAfterUsd
    );
    event IntelligenceExposureChanged(
        uint256 priceUsd, uint256 exposureBpsBefore, uint256 exposureBpsAfter, uint256 targetNotionalUsd
    );
    event IntelligenceAdjustmentBegun(
        address indexed caller,
        uint256 triggerPriceUsd,
        uint256 exposureBpsBefore,
        uint256 exposureBpsAfter,
        uint256 targetNotionalUsd,
        uint256 orderId
    );
    event IntelligenceResizeRetried(
        uint256 targetNotionalUsd, uint256 actualNotionalUsd, uint256 orderId
    );

    error AdapterNotSet();
    error HedgeInactive();
    error BatchReleasePending();
    error DeviationAdjustmentPending();
    error NoDeviationAdjustmentPending();
    error DeviationNotTriggered();
    error IntelligenceNotEnabled();
    error IntelligenceAdjustmentPending();
    error NoIntelligenceAdjustmentPending();

    // --- Intelligence cranks ---

    /// @notice Permissionless intelligence crank (the simulation cranks
    ///         every 4h): fold the fresh BTC price into the cycle state
    ///         and, only if a trigger changes the target exposure,
    ///         resize the short to it synchronously under the same
    ///         accounting and drift gates as the deviation crank.
    ///         Inside the quiet band nothing trades — the crank only
    ///         moves the peak/trough anchors. Queued flows and the
    ///         epoch clock are untouched.
    function crankIntelligence(BTCDownVaultV2.State storage s, bool batchPriced) external {
        if (!s.intelligenceEnabled) revert IntelligenceNotEnabled();
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (!s.hedgeActive) revert HedgeInactive();
        if (batchPriced) revert BatchReleasePending();
        if (s.pendingDeviation.active) revert DeviationAdjustmentPending();
        if (s.pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        (int256 nav,, uint256 supply, uint256 btcPrice) =
            VaultGateLib.snapshotInternal(s, BTCDownVaultV2.GateTrigger.Intelligence);
        if (supply == 0 || nav <= 0) revert HedgeInactive();
        uint256 before = s.exposureBps;
        VaultIntelligenceLib.updateInternal(s, btcPrice, false);
        if (s.exposureBps == before) return; // quiet: anchors moved, no trade
        uint256 target = VaultAccountingLib.targetForNavInternal(s, uint256(nav));
        s.adapter.resizeShort(target);
        VaultGateLib.checkDriftInternal(s, target);
        VaultAccountingLib.rebalanceCashInternal(s, uint256(nav));
        VaultAccountingLib.clearDepositsPauseInternal(s, target);
        s.lastResizePriceUsd = btcPrice;
        s.lastResizeAt = block.timestamp;
        emit IntelligenceExposureChanged(btcPrice, before, s.exposureBps, target);
    }

    /// @notice Async intelligence crank, phase 1 (MAKER_EXECUTION §2):
    ///         same state-machine step as `crankIntelligence`, but the
    ///         exposure resize rests on the maker ladder with the
    ///         deviation leash instead of filling synchronously — the
    ///         simulated maker fee (1.5 bps) instead of taker. Quiet
    ///         inside the band: anchors move, nothing is placed. The
    ///         exposure state steps at once; the hedge catches up at
    ///         finalize, and until then this adjustment owns the resize
    ///         (batch, deviation and sync cranks wait). A dust delta
    ///         finalizes in the same transaction.
    function beginIntelligenceAdjustment(BTCDownVaultV2.State storage s, bool batchPriced) external {
        if (!s.intelligenceEnabled) revert IntelligenceNotEnabled();
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (!s.hedgeActive) revert HedgeInactive();
        if (batchPriced) revert BatchReleasePending();
        if (s.pendingDeviation.active) revert DeviationAdjustmentPending();
        if (s.pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        (int256 nav,, uint256 supply, uint256 btcPrice) =
            VaultGateLib.snapshotInternal(s, BTCDownVaultV2.GateTrigger.Intelligence);
        if (supply == 0 || nav <= 0) revert HedgeInactive();
        uint256 before = s.exposureBps;
        VaultIntelligenceLib.updateInternal(s, btcPrice, false);
        if (s.exposureBps == before) return; // quiet: anchors moved, no trade
        uint256 target = VaultAccountingLib.targetForNavInternal(s, uint256(nav));
        s.pendingIntelligence = BTCDownVaultV2.PendingIntelligence({
            active: true,
            triggerPriceUsd: btcPrice,
            exposureBpsBefore: before,
            exposureBpsAfter: s.exposureBps,
            targetNotionalUsd: target,
            begunAt: block.timestamp
        });
        uint256 orderId = s.adapter.placeMakerResize(target, false);
        s.expectedOrderId = orderId; // known-orders gate (§2)
        emit IntelligenceAdjustmentBegun(msg.sender, btcPrice, before, s.exposureBps, target, orderId);
        if (orderId == 0 && VaultGateLib.driftWithinBandInternal(s, target)) {
            finalizeIntelligenceInternal(s);
        }
    }

    /// @notice Async intelligence crank, phase 2: once no order rests
    ///         and the actual notional is within the drift band of the
    ///         frozen target, rebalance cash and move the resize
    ///         reference to the trigger price (a further move during
    ///         the leash then reads as fresh deviation/intelligence,
    ///         never absorbed silently).
    function finalizeIntelligenceAdjustment(BTCDownVaultV2.State storage s) external {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (!s.pendingIntelligence.active) revert NoIntelligenceAdjustmentPending();
        if (!s.hedgeActive) revert HedgeInactive();
        VaultGateLib.snapshotInternal(s, BTCDownVaultV2.GateTrigger.Intelligence); // pending order / mismatch block here
        finalizeIntelligenceInternal(s);
    }

    /// @notice Permissionless retry after an intelligence ladder ended
    ///         unfilled (slippage cap, stale-mark cancel): fresh maker
    ///         resize re-targeted at the current NAV and the stepped
    ///         exposure (the state machine does not step again here).
    function retryIntelligenceResize(BTCDownVaultV2.State storage s) external {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (!s.pendingIntelligence.active) revert NoIntelligenceAdjustmentPending();
        if (!s.hedgeActive) revert HedgeInactive();
        (int256 nav,,, uint256 btcPrice) =
            VaultGateLib.snapshotInternal(s, BTCDownVaultV2.GateTrigger.Intelligence);
        if (nav <= 0) revert HedgeInactive();
        uint256 target = VaultAccountingLib.targetForNavInternal(s, uint256(nav));
        s.pendingIntelligence.targetNotionalUsd = target;
        s.pendingIntelligence.triggerPriceUsd = btcPrice;
        uint256 orderId = s.adapter.placeMakerResize(target, false);
        s.expectedOrderId = orderId; // known-orders gate (§2)
        emit IntelligenceResizeRetried(target, s.adapter.shortNotionalUsd(), orderId);
        if (orderId == 0 && VaultGateLib.driftWithinBandInternal(s, target)) {
            finalizeIntelligenceInternal(s);
        }
    }

    function finalizeIntelligenceInternal(BTCDownVaultV2.State storage s) internal {
        BTCDownVaultV2.PendingIntelligence memory p = s.pendingIntelligence;
        VaultGateLib.checkDriftInternal(s, p.targetNotionalUsd);
        VaultGateLib.emitGateInternal(s, BTCDownVaultV2.GateTrigger.Intelligence);
        int256 navNow = VaultAccountingLib.navUsdInternal(s);
        VaultAccountingLib.rebalanceCashInternal(s, navNow > 0 ? uint256(navNow) : 0);
        VaultAccountingLib.clearDepositsPauseInternal(s, p.targetNotionalUsd);
        s.lastResizePriceUsd = p.triggerPriceUsd;
        s.lastResizeAt = block.timestamp;
        delete s.pendingIntelligence;
        emit IntelligenceExposureChanged(
            p.triggerPriceUsd, p.exposureBpsBefore, p.exposureBpsAfter, p.targetNotionalUsd
        );
    }

    // --- Deviation trigger (WEEKLY_BATCH §3, MAKER_EXECUTION §2) ---

    /// @notice Whether the intra-epoch deviation crank is due. Reporting
    ///         read for keepers: stale/unreadable prices, a pending order,
    ///         an inactive hedge or a terminal NAV read as not due rather
    ///         than reverting; the crank itself re-checks every gate.
    function deviationAdjustmentNeeded(BTCDownVaultV2.State storage s, bool batchPriced)
        external
        view
        returns (bool)
    {
        if (!s.hedgeActive || address(s.adapter) == address(0) || s.lastResizePriceUsd == 0) return false;
        if (s.down.totalSupply() == 0 || VaultAccountingLib.navUsdInternal(s) <= 0) return false;
        if (s.adapter.pendingOrder().orderId != 0) return false;
        // Ladder ended unfilled: finalize/retry is the due crank.
        if (s.pendingDeviation.active) return true;
        if (s.pendingIntelligence.active) return false; // its finalize owns the resize
        // A priced-but-unreleased batch owns the resize; its retry and
        // release cranks are the repair path, not this one.
        if (batchPriced) return false;
        try s.btcOracle.getPrice() returns (uint256 price, uint256 updatedAt) {
            if (price == 0 || updatedAt > block.timestamp || block.timestamp - updatedAt > MAX_PRICE_AGE) {
                return false;
            }
            // A restatement deposit pause makes the repair crank due even
            // without a fresh deviation (§4: retry until back in band).
            return s.depositsPaused || s.exposureRestorePending
                || deviationBpsInternal(price, s.lastResizePriceUsd) > s.deviationBandBps;
        } catch {
            return false;
        }
    }

    /// @notice Permissionless intra-epoch hedge adjustment: when BTC has
    ///         moved strictly more than `deviationBandBps` from the last
    ///         resize reference, resize only the delta back to the 1x NAV
    ///         target. Queued flows are not settled, no batch price is
    ///         struck and the epoch clock does not move — this bounds
    ///         leverage drift without creating a faster exit lane. The
    ///         accounting gate (fresh/agreeing prices, PnL cross-check, no
    ///         pending order) and the post-resize drift gate apply exactly
    ///         as at batch settlement; on any failure nothing changes and
    ///         the reference stays put for a retry. An emergency-closed or
    ///         terminal hedge is never reopened by this crank.
    function adjustForDeviation(BTCDownVaultV2.State storage s, bool batchPriced) external {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (!s.hedgeActive || s.lastResizePriceUsd == 0) revert HedgeInactive();
        if (batchPriced) revert BatchReleasePending();
        if (s.pendingDeviation.active) revert DeviationAdjustmentPending();
        if (s.pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        (int256 nav,, uint256 supply, uint256 btcPrice) =
            VaultGateLib.snapshotInternal(s, BTCDownVaultV2.GateTrigger.Deviation);
        if (supply == 0 || nav <= 0) revert HedgeInactive();
        if (
            !s.depositsPaused && !s.exposureRestorePending
                && deviationBpsInternal(btcPrice, s.lastResizePriceUsd) <= s.deviationBandBps
        ) {
            revert DeviationNotTriggered();
        }
        uint256 referencePrice = s.lastResizePriceUsd;
        uint256 actualBefore = s.adapter.shortNotionalUsd();
        uint256 target = VaultAccountingLib.targetForNavInternal(s, uint256(nav));
        s.adapter.resizeShort(target);
        VaultGateLib.checkDriftInternal(s, target);
        VaultAccountingLib.rebalanceCashInternal(s, uint256(nav));
        s.exposureRestorePending = false;
        VaultAccountingLib.clearDepositsPauseInternal(s, target);
        s.lastResizePriceUsd = btcPrice;
        s.lastResizeAt = block.timestamp;
        emit DeviationAdjusted(
            msg.sender, referencePrice, btcPrice, target, actualBefore, s.adapter.shortNotionalUsd()
        );
    }

    /// @notice Async deviation adjustment, phase 1 (MAKER_EXECUTION §2):
    ///         same trigger and gates as `adjustForDeviation`, but the
    ///         delta resize rests on the maker ladder with the deviation
    ///         leash instead of filling synchronously. The reference
    ///         price does not move until finalize reconciles the actual
    ///         notional; queued flows and the epoch clock are untouched.
    ///         A dust delta releases in the same transaction.
    function beginDeviationAdjustment(BTCDownVaultV2.State storage s, bool batchPriced) external {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (!s.hedgeActive || s.lastResizePriceUsd == 0) revert HedgeInactive();
        if (batchPriced) revert BatchReleasePending();
        if (s.pendingDeviation.active) revert DeviationAdjustmentPending();
        if (s.pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        (int256 nav,, uint256 supply, uint256 btcPrice) =
            VaultGateLib.snapshotInternal(s, BTCDownVaultV2.GateTrigger.Deviation);
        if (supply == 0 || nav <= 0) revert HedgeInactive();
        if (
            !s.depositsPaused && !s.exposureRestorePending
                && deviationBpsInternal(btcPrice, s.lastResizePriceUsd) <= s.deviationBandBps
        ) {
            revert DeviationNotTriggered();
        }
        uint256 target = VaultAccountingLib.targetForNavInternal(s, uint256(nav));
        s.pendingDeviation = BTCDownVaultV2.PendingDeviation({
            active: true,
            referencePriceUsd: s.lastResizePriceUsd,
            triggerPriceUsd: btcPrice,
            targetNotionalUsd: target,
            actualBeforeUsd: s.adapter.shortNotionalUsd(),
            begunAt: block.timestamp
        });
        uint256 orderId = s.adapter.placeMakerResize(target, false);
        s.expectedOrderId = orderId; // known-orders gate (§2)
        emit DeviationAdjustmentBegun(
            msg.sender, s.lastResizePriceUsd, btcPrice, target, s.pendingDeviation.actualBeforeUsd, orderId
        );
        if (orderId == 0 && VaultGateLib.driftWithinBandInternal(s, target)) {
            finalizeDeviationInternal(s);
        }
    }

    /// @notice Async deviation adjustment, phase 2: once no order rests
    ///         and the actual notional is within the drift band of the
    ///         frozen target, rebalance cash, clear any restatement
    ///         deposit pause and move the reference to the trigger price
    ///         (not the finalize price — the hedge was resized for the
    ///         trigger NAV, so a further move during the leash must read
    ///         as fresh deviation, not be absorbed silently).
    function finalizeDeviationAdjustment(BTCDownVaultV2.State storage s) external {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (!s.pendingDeviation.active) revert NoDeviationAdjustmentPending();
        if (!s.hedgeActive) revert HedgeInactive();
        VaultGateLib.snapshotInternal(s, BTCDownVaultV2.GateTrigger.Deviation); // pending order / mismatch block here
        finalizeDeviationInternal(s);
    }

    /// @notice Permissionless retry after a deviation ladder ended
    ///         unfilled (slippage cap, stale-mark cancel): fresh maker
    ///         resize re-targeted at the current NAV and trigger price.
    function retryDeviationResize(BTCDownVaultV2.State storage s) external {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (!s.pendingDeviation.active) revert NoDeviationAdjustmentPending();
        if (!s.hedgeActive) revert HedgeInactive();
        (int256 nav,,, uint256 btcPrice) =
            VaultGateLib.snapshotInternal(s, BTCDownVaultV2.GateTrigger.Deviation);
        if (nav <= 0) revert HedgeInactive();
        uint256 target = VaultAccountingLib.targetForNavInternal(s, uint256(nav));
        s.pendingDeviation.targetNotionalUsd = target;
        s.pendingDeviation.triggerPriceUsd = btcPrice;
        uint256 orderId = s.adapter.placeMakerResize(target, false);
        s.expectedOrderId = orderId; // known-orders gate (§2)
        emit DeviationResizeRetried(target, s.adapter.shortNotionalUsd(), orderId);
        if (orderId == 0 && VaultGateLib.driftWithinBandInternal(s, target)) {
            finalizeDeviationInternal(s);
        }
    }

    function finalizeDeviationInternal(BTCDownVaultV2.State storage s) internal {
        BTCDownVaultV2.PendingDeviation memory p = s.pendingDeviation;
        VaultGateLib.checkDriftInternal(s, p.targetNotionalUsd);
        VaultGateLib.emitGateInternal(s, BTCDownVaultV2.GateTrigger.Deviation);
        int256 navNow = VaultAccountingLib.navUsdInternal(s);
        VaultAccountingLib.rebalanceCashInternal(s, navNow > 0 ? uint256(navNow) : 0);
        s.exposureRestorePending = false;
        VaultAccountingLib.clearDepositsPauseInternal(s, p.targetNotionalUsd);
        s.lastResizePriceUsd = p.triggerPriceUsd;
        s.lastResizeAt = block.timestamp;
        delete s.pendingDeviation;
        emit DeviationAdjusted(
            msg.sender, p.referencePriceUsd, p.triggerPriceUsd, p.targetNotionalUsd, p.actualBeforeUsd, s.adapter.shortNotionalUsd()
        );
    }

    function deviationBpsInternal(uint256 price, uint256 referencePrice) internal pure returns (uint256) {
        uint256 diff = price > referencePrice ? price - referencePrice : referencePrice - price;
        return (diff * BPS) / referencePrice;
    }

    /// @notice Emergency full close of the short (owner). Risk-reducing
    ///         actions are never gated by the reconciliation checks.
    ///         The onlyOwner gate stays on the vault wrapper.
    function emergencyClose(BTCDownVaultV2.State storage s) external {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        s.hedgeActive = false;
        s.emergencyClosed = true; // settlement must not reopen (A2)
        VaultIntelligenceLib.resetAfterCloseInternal(s);
        delete s.pendingDeviation; // closeAll cancels any resting order
        VaultAccountingLib.topUpMarginFromCashInternal(s);
        s.adapter.closeAll();
        VaultAccountingLib.reconcileInsuranceAfterCloseInternal(s);
        VaultAccountingLib.pullResidualMarginToCashInternal(s);
    }
}
