// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../BTCDownVaultV2.sol";
import "./VaultAccountingLib.sol";

/// @title VaultIntelligenceLib — opt-in exposure state machine
/// @notice External library (delegatecall) split out of `BTCDownVaultV2`
///         for the EIP-170 runtime limit; behaviour unchanged (see
///         VaultAccountingLib header). The win-in-the-fall /
///         stop-in-the-rise intelligence (docs/INTELLIGENCE.md) as an
///         opt-in exposure state machine, disabled until enabled over
///         a live hedge: while disabled the target is exactly the
///         adopted pure weekly -1x. The adopted stop-only thresholds
///         are `adoptedParams()` below (docs/OWNER_DECISIONS.md #1);
///         enabling still takes every threshold explicitly. The cycle
///         state (entry, peak, trough) persists
///         across weekly batches, which resize to the current target
///         exposure instead of restoring 1x.
library VaultIntelligenceLib {
    uint256 internal constant BPS = 10_000;
    uint256 internal constant EPOCH_LENGTH = 7 days;

    event IntelligenceEnabled(uint256 entryPriceUsd);
    event IntelligenceDisabled(uint256 exposureBpsBefore);
    event IntelligenceCycleReset(uint256 priceUsd);

    error AdapterNotSet();
    error HedgeInactive();
    error BatchReleasePending();
    error DeviationAdjustmentPending();
    error IntelligenceNotEnabled();
    error IntelligenceAdjustmentPending();
    error InvalidIntelligenceParams();

    /// @notice Council-adopted intelligence thresholds (2026-12-15,
    ///         docs/OWNER_DECISIONS.md #1): stop-only persistent rules.
    ///         Take-profit exposures stay at 100% -- cutting into a fall
    ///         surrendered roughly half the fall gain in emulation, and
    ///         the product is judged by net profit when BTC falls. The
    ///         intelligence exits on the way up instead: adverse
    ///         +10%/+20% from entry cuts to 50%/0, rebound +7.5%/+15%
    ///         from the trough after a >=10% fall cuts to 50%/0, trend
    ///         resumption 2% below the reversal-cut trough restores 1x,
    ///         and a 4-week time re-entry starts a fresh cycle.
    function adoptedParams() external pure returns (BTCDownVaultV2.IntelligenceParams memory) {
        return BTCDownVaultV2.IntelligenceParams({
            tp1FallBps: 1000, tp1ExposureBps: BPS,
            tp2FallBps: 2000, tp2ExposureBps: BPS,
            tp3FallBps: 3000, tp3ExposureBps: BPS,
            adverse1RiseBps: 1000, adverse1ExposureBps: 5000,
            adverse2RiseBps: 2000, adverse2ExposureBps: 0,
            reversalMinFallBps: 1000,
            reversal1ReboundBps: 750, reversal1ExposureBps: 5000,
            reversal2ReboundBps: 1500, reversal2ExposureBps: 0,
            reentryDropBps: 200, reentryWeeks: 4
        });
    }

    /// @notice Owner enables the intelligence with explicit thresholds
    ///         and starts a fresh cycle at the current fresh BTC price,
    ///         at full 1x exposure. Pass `adoptedParams()` for the
    ///         adopted stop-only thresholds; while disabled the vault
    ///         is the pure weekly -1x. Only
    ///         over a live hedge with no resize in flight, so the cycle
    ///         anchors to a real position. The onlyOwner gate stays on
    ///         the vault wrapper; `batchPriced` is the vault's
    ///         `pendingBatch[nextEpochToSettle].priced` read.
    function enable(
        BTCDownVaultV2.State storage s,
        BTCDownVaultV2.IntelligenceParams calldata p,
        bool batchPriced
    ) external {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (!s.hedgeActive || s.down.totalSupply() == 0) revert HedgeInactive();
        if (batchPriced) revert BatchReleasePending();
        if (s.pendingDeviation.active) revert DeviationAdjustmentPending();
        if (s.pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        validateInternal(p);
        s.intelligenceParams = p;
        s.intelligenceEnabled = true;
        s.exposureBps = BPS;
        s.exposureRestorePending = false;
        uint256 price = VaultAccountingLib.freshPriceInternal(s.btcOracle);
        s.cycleEntryPriceUsd = price;
        s.cyclePeakPriceUsd = price;
        s.cycleTroughPriceUsd = price;
        s.reversalCutTroughUsd = 0;
        s.lastExposureCutAt = 0;
        emit IntelligenceEnabled(price);
    }

    /// @notice Owner disables the intelligence: the target returns to
    ///         pure 1x immediately, and if exposure had been cut the
    ///         deviation crank becomes due at once to resize back —
    ///         disabling never leaves a silently reduced hedge.
    function disable(BTCDownVaultV2.State storage s) external {
        if (!s.intelligenceEnabled) revert IntelligenceNotEnabled();
        // Disabling mid-ladder would retarget the hedge under a resting
        // order; finalize/retry (permissionless) or emergency first.
        if (s.pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        uint256 before = s.exposureBps;
        s.intelligenceEnabled = false;
        s.exposureBps = BPS;
        s.exposureRestorePending = before < BPS && s.hedgeActive;
        s.reversalCutTroughUsd = 0;
        s.lastExposureCutAt = 0;
        emit IntelligenceDisabled(before);
    }

    /// @notice Take-profit and adverse thresholds in force (bps).
    function cutParams(BTCDownVaultV2.State storage s)
        external
        view
        returns (
            uint256 tp1FallBps,
            uint256 tp1ExposureBps,
            uint256 tp2FallBps,
            uint256 tp2ExposureBps,
            uint256 tp3FallBps,
            uint256 tp3ExposureBps,
            uint256 adverse1RiseBps,
            uint256 adverse1ExposureBps,
            uint256 adverse2RiseBps,
            uint256 adverse2ExposureBps
        )
    {
        BTCDownVaultV2.IntelligenceParams storage p = s.intelligenceParams;
        return (
            p.tp1FallBps,
            p.tp1ExposureBps,
            p.tp2FallBps,
            p.tp2ExposureBps,
            p.tp3FallBps,
            p.tp3ExposureBps,
            p.adverse1RiseBps,
            p.adverse1ExposureBps,
            p.adverse2RiseBps,
            p.adverse2ExposureBps
        );
    }

    /// @notice Reversal and re-entry thresholds in force (bps / weeks).
    function reversalParams(BTCDownVaultV2.State storage s)
        external
        view
        returns (
            uint256 reversalMinFallBps,
            uint256 reversal1ReboundBps,
            uint256 reversal1ExposureBps,
            uint256 reversal2ReboundBps,
            uint256 reversal2ExposureBps,
            uint256 reentryDropBps,
            uint256 reentryWeeks
        )
    {
        BTCDownVaultV2.IntelligenceParams storage p = s.intelligenceParams;
        return (
            p.reversalMinFallBps,
            p.reversal1ReboundBps,
            p.reversal1ExposureBps,
            p.reversal2ReboundBps,
            p.reversal2ExposureBps,
            p.reentryDropBps,
            p.reentryWeeks
        );
    }

    function validateInternal(BTCDownVaultV2.IntelligenceParams calldata p) internal pure {
        bool tpOk = p.tp1FallBps > 0 && p.tp1FallBps < p.tp2FallBps && p.tp2FallBps < p.tp3FallBps
            && p.tp3FallBps < BPS && p.tp1ExposureBps <= BPS && p.tp2ExposureBps <= p.tp1ExposureBps
            && p.tp3ExposureBps <= p.tp2ExposureBps;
        bool adverseOk = p.adverse1RiseBps > 0 && p.adverse1RiseBps < p.adverse2RiseBps
            && p.adverse2RiseBps <= BPS && p.adverse1ExposureBps <= BPS
            && p.adverse2ExposureBps <= p.adverse1ExposureBps;
        bool reversalOk = p.reversalMinFallBps > 0 && p.reversalMinFallBps < BPS
            && p.reversal1ReboundBps > 0 && p.reversal1ReboundBps < p.reversal2ReboundBps
            && p.reversal2ReboundBps <= BPS && p.reversal1ExposureBps <= BPS
            && p.reversal2ExposureBps <= p.reversal1ExposureBps && p.reentryDropBps > 0
            && p.reentryDropBps < BPS && p.reentryWeeks > 0;
        if (!tpOk || !adverseOk || !reversalOk) revert InvalidIntelligenceParams();
    }

    /// @dev One state-machine step at `price`, mirroring
    ///      `run_path_persistent` in simulation/intelligence_triggers.py:
    ///      exposure only falls intra-cycle (take-profit steps from the
    ///      peak, adverse steps from the entry, reversal steps on a
    ///      rebound from the trough after a real fall), except trend
    ///      resumption (new trough below the reversal-cut trough
    ///      restores the take-profit level), a completed V (price back
    ///      at the peak after a reversal cut) and the time re-entry
    ///      decided at a weekly batch (`atBatch`). An adverse-only cut
    ///      has no trend re-entry — only the time re-entry — exactly
    ///      as simulated. Caller resizes if exposure changed.
    function updateInternal(BTCDownVaultV2.State storage s, uint256 price, bool atBatch) internal {
        if (!s.intelligenceEnabled) return;
        BTCDownVaultV2.IntelligenceParams storage p = s.intelligenceParams;
        if (price > s.cyclePeakPriceUsd) s.cyclePeakPriceUsd = price;
        if (price < s.cycleTroughPriceUsd) s.cycleTroughPriceUsd = price;
        uint256 peak = s.cyclePeakPriceUsd;
        uint256 fallBps = ((peak - s.cycleTroughPriceUsd) * BPS) / peak;
        uint256 target = cutTargetInternal(s, price, peak, fallBps, p);
        // Trend resumption: new trough below the reversal-cut trough
        // restores the take-profit level for the current fall.
        if (s.reversalCutTroughUsd != 0 && price <= (s.reversalCutTroughUsd * (BPS - p.reentryDropBps)) / BPS) {
            uint256 tpLevel = tpLevelInternal(price, peak, p);
            if (tpLevel > target) target = tpLevel;
            s.reversalCutTroughUsd = 0;
        }
        // Fresh cycle: completed V, or time re-entry at a weekly batch.
        bool freshCycle = (s.reversalCutTroughUsd != 0 && fallBps >= p.reversalMinFallBps && price >= peak)
            || (atBatch && s.exposureBps < BPS && s.lastExposureCutAt != 0
                && block.timestamp - s.lastExposureCutAt >= p.reentryWeeks * EPOCH_LENGTH);
        if (freshCycle) {
            s.cycleEntryPriceUsd = price;
            s.cyclePeakPriceUsd = price;
            s.cycleTroughPriceUsd = price;
            s.reversalCutTroughUsd = 0;
            s.lastExposureCutAt = 0;
            target = BPS;
            emit IntelligenceCycleReset(price);
        } else if (target < s.exposureBps) {
            s.lastExposureCutAt = block.timestamp;
        }
        s.exposureBps = target;
    }

    /// @dev The cut side of one step: take-profit from the peak,
    ///      adverse from the entry, reversal on a rebound from the
    ///      trough (recording the cut trough for trend resumption).
    ///      Exposure only ever falls here.
    function cutTargetInternal(
        BTCDownVaultV2.State storage s,
        uint256 price,
        uint256 peak,
        uint256 fallBps,
        BTCDownVaultV2.IntelligenceParams storage p
    ) internal returns (uint256 target) {
        target = minInternal(s.exposureBps, tpLevelInternal(price, peak, p));
        if (price >= (s.cycleEntryPriceUsd * (BPS + p.adverse1RiseBps)) / BPS) {
            target = minInternal(target, p.adverse1ExposureBps);
        }
        if (price >= (s.cycleEntryPriceUsd * (BPS + p.adverse2RiseBps)) / BPS) {
            target = minInternal(target, p.adverse2ExposureBps);
        }
        if (fallBps >= p.reversalMinFallBps) {
            uint256 trough = s.cycleTroughPriceUsd;
            if (price >= (trough * (BPS + p.reversal1ReboundBps)) / BPS && p.reversal1ExposureBps < target) {
                target = p.reversal1ExposureBps;
                s.reversalCutTroughUsd = trough;
            }
            if (price >= (trough * (BPS + p.reversal2ReboundBps)) / BPS && p.reversal2ExposureBps < target) {
                target = p.reversal2ExposureBps;
                s.reversalCutTroughUsd = trough;
            }
        }
    }

    /// @dev Take-profit exposure level for the fall from the peak.
    function tpLevelInternal(uint256 price, uint256 peak, BTCDownVaultV2.IntelligenceParams storage p)
        internal
        view
        returns (uint256 level)
    {
        level = BPS;
        if (price <= (peak * (BPS - p.tp1FallBps)) / BPS) level = minInternal(level, p.tp1ExposureBps);
        if (price <= (peak * (BPS - p.tp2FallBps)) / BPS) level = minInternal(level, p.tp2ExposureBps);
        if (price <= (peak * (BPS - p.tp3FallBps)) / BPS) level = minInternal(level, p.tp3ExposureBps);
    }

    function minInternal(uint256 a, uint256 b) internal pure returns (uint256) {
        return a < b ? a : b;
    }

    /// @dev A full close (emergency or terminal) ends any intelligence
    ///      cycle: re-enabling later starts fresh over a live hedge,
    ///      never resurrecting stale anchors or a cut exposure.
    function resetAfterCloseInternal(BTCDownVaultV2.State storage s) internal {
        delete s.pendingIntelligence; // closeAll cancels any resting order
        s.intelligenceEnabled = false;
        s.exposureBps = BPS;
        s.exposureRestorePending = false;
        s.reversalCutTroughUsd = 0;
        s.lastExposureCutAt = 0;
    }
}
