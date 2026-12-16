// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../BTCDownVaultV2.sol";
import "./VaultAccountingLib.sol";
import "./VaultGateLib.sol";
import "./VaultIntelligenceLib.sol";

/// @title VaultSettlementLib — weekly batch settlement and release
/// @notice External library (delegatecall) split out of `BTCDownVaultV2`
///         for the EIP-170 runtime limit; behaviour unchanged (see
///         VaultAccountingLib header). Two settlement paths share one
///         pricing core: `settleEpoch` (synchronous) and
///         `beginEpochSettlement` / `finalizeEpochSettlement` (async
///         maker-ladder release), plus `retryEpochResize` and the
///         restatement release of docs/RECONCILIATION_GATE.md §4. The
///         nonReentrant gate stays on the vault wrappers.
library VaultSettlementLib {
    uint256 internal constant BPS = 10_000;
    uint256 internal constant RESTATEMENT_GRACE = 24 hours; // RECONCILIATION_GATE §4 starting parameter

    event EpochSettled(
        uint256 indexed epoch,
        uint256 priceUsd,
        int256 navUsd,
        uint256 totalDeposits,
        uint256 totalRedemptions,
        uint256 mintedDown,
        uint256 payoutCollateral,
        uint256 targetNotionalUsd,
        uint256 actualNotionalUsd,
        bool terminal
    );
    event EpochRestated(
        uint256 indexed epoch,
        uint256 priceUsd,
        int256 navUsd,
        uint256 targetNotionalUsd,
        uint256 actualNotionalUsd,
        int256 signedDriftBps,
        uint256 effectiveLeverageBps
    );
    event DepositsPauseChanged(bool paused, uint256 targetNotionalUsd, uint256 actualNotionalUsd);
    event EpochPriced(
        uint256 indexed epoch,
        uint256 priceUsd,
        int256 navUsd,
        uint256 targetNotionalUsd,
        uint256 actualNotionalUsd,
        uint256 orderId
    );
    event EpochResizeRetried(
        uint256 indexed epoch, uint256 targetNotionalUsd, uint256 actualNotionalUsd, uint256 orderId
    );
    event FeesEarmarkedToInsurance(uint256 feeUsd, uint256 toInsuranceUsd, uint256 insuranceFundUsd);
    event OrphanResidualSweptToInsurance(int256 residualUsd, uint256 insuranceFundUsd);

    error AdapterNotSet();
    error EpochNotEnded();
    error EpochOutOfOrder();
    error DriftTooHigh();
    error RestatementTooEarly();
    error EpochAlreadyPriced();
    error EpochNotPriced();
    error DeviationAdjustmentPending();
    error IntelligenceAdjustmentPending();

    /// @notice Permissionless crank: anyone may settle the next epoch once
    ///         it has ended; the caller receives no value. Epochs settle in
    ///         order and never merge; a late settlement prices at its
    ///         actual snapshot, never at a stale scheduled price.
    function settleEpoch(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => BTCDownVaultV2.PendingBatch) storage pendingBatch,
        uint256 epoch
    ) external {
        settleInternal(s, epochs, pendingBatch, epoch, false);
    }

    /// @notice Restatement crank (RECONCILIATION_GATE §4): after the grace
    ///         from the epoch end, anyone may release a batch whose resize
    ///         still leaves drift outside the band, at the price struck
    ///         from the actual buckets — restatement changes no holder's
    ///         claim, it states plainly that the hedge is off target. New
    ///         deposit queueing pauses until an in-band resize; redemption
    ///         queueing and settlement continue. Never available through
    ///         an accounting mismatch: the snapshot gate runs first,
    ///         exactly as in normal settlement. If the resize does land
    ///         in band, this is just a normal settlement.
    function restateEpoch(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => BTCDownVaultV2.PendingBatch) storage pendingBatch,
        uint256 epoch
    ) external {
        if (block.timestamp < VaultAccountingLib.epochEndInternal(s, epoch) + RESTATEMENT_GRACE) {
            revert RestatementTooEarly();
        }
        // A priced async batch restates through the same release gate;
        // its price was struck in phase 1 and does not move.
        if (pendingBatch[epoch].priced) {
            finalizeInternal(s, epochs, pendingBatch, epoch, true);
            return;
        }
        settleInternal(s, epochs, pendingBatch, epoch, true);
    }

    /// @notice Async phase 1 (MAKER_EXECUTION §§2-3, WEEKLY_BATCH §2
    ///         step 5): strike the one batch price, apply the net flows,
    ///         and place the delta resize on the maker ladder with the
    ///         batch leash. Nothing is claimable yet and the next epoch
    ///         cannot price ahead of this batch. A dust delta needs no
    ///         order and releases in the same transaction.
    function beginEpochSettlement(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => BTCDownVaultV2.PendingBatch) storage pendingBatch,
        uint256 epoch
    ) external {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (epoch != s.nextEpochToSettle) revert EpochOutOfOrder();
        if (block.timestamp < VaultAccountingLib.epochEndInternal(s, epoch)) revert EpochNotEnded();
        if (pendingBatch[epoch].priced) revert EpochAlreadyPriced();
        if (s.pendingDeviation.active) revert DeviationAdjustmentPending();
        if (s.pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        BTCDownVaultV2.Epoch storage e = epochs[epoch];

        (int256 nav, uint256 q, uint256 supply, uint256 btcPrice) =
            VaultGateLib.snapshotInternal(s, BTCDownVaultV2.GateTrigger.BatchPricing);
        // Sweep before releasing the epoch's escrow: queued deposits
        // are excluded from NAV while escrowed, and must not be swept
        // as if they were orphan residual.
        if (supply == 0) nav = sweepOrphanResidualInternal(s);
        s.totalQueuedDeposits -= e.totalDeposits;
        if (nav < 0 || (nav <= 0 && supply > 0)) {
            settleTerminalInternal(s, epoch, e, nav);
            return;
        }
        uint256 price = supply == 0 ? s.initialPriceUsd : (uint256(nav) * 1e18) / supply;
        e.priceUsd = price;
        e.collateralQ = q; // claims are fixed by this snapshot, never repriced
        (uint256 minted, uint256 payout) = applyFlowsInternal(s, e, price, q);
        sweepOrphanResidualInternal(s); // full exit: no orphan NAV/short
        // Intelligence state persists across batches: the batch resizes
        // to the current target exposure, it does not restore 1x. The
        // batch is also where the time re-entry is decided.
        VaultIntelligenceLib.updateInternal(s, btcPrice, true);
        uint256 target = targetShortNotionalInternal(s);
        pendingBatch[epoch] = BTCDownVaultV2.PendingBatch({
            priced: true,
            navUsd: nav,
            mintedDown: minted,
            payoutCollateral: payout,
            targetNotionalUsd: target,
            pricedAt: block.timestamp
        });
        uint256 orderId = s.adapter.placeMakerResize(target, true);
        s.expectedOrderId = orderId; // known-orders gate (§2)
        emitPricedInternal(s, epoch, price, nav, target, orderId);
        if (orderId == 0 && VaultGateLib.driftWithinBandInternal(s, target)) {
            releaseInternal(s, epochs, pendingBatch, epoch, btcPrice, false);
        }
    }

    /// @notice Async phase 2: release a priced batch once no order is in
    ///         flight and the venue's actual notional is within the drift
    ///         band of the frozen target. The accounting gate runs again
    ///         here — a mismatch that appeared during the ladder blocks
    ///         release exactly as it blocks pricing.
    function finalizeEpochSettlement(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => BTCDownVaultV2.PendingBatch) storage pendingBatch,
        uint256 epoch
    ) external {
        finalizeInternal(s, epochs, pendingBatch, epoch, false);
    }

    /// @notice Permissionless retry after a ladder ended unfilled
    ///         (slippage cap, stale-mark cancel): place a fresh maker
    ///         resize re-targeted at the current NAV, since the frozen
    ///         target ages while the batch waits. Never stacks on a
    ///         resting order (the snapshot gate reverts first).
    function retryEpochResize(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => BTCDownVaultV2.PendingBatch) storage pendingBatch,
        uint256 epoch
    ) external {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (!pendingBatch[epoch].priced) revert EpochNotPriced();
        (,, , uint256 btcPrice) = VaultGateLib.snapshotInternal(s, BTCDownVaultV2.GateTrigger.BatchRelease);
        uint256 target = targetShortNotionalInternal(s);
        pendingBatch[epoch].targetNotionalUsd = target;
        uint256 orderId = s.adapter.placeMakerResize(target, true);
        s.expectedOrderId = orderId; // known-orders gate (§2)
        emit EpochResizeRetried(epoch, target, s.adapter.shortNotionalUsd(), orderId);
        if (orderId == 0 && VaultGateLib.driftWithinBandInternal(s, target)) {
            releaseInternal(s, epochs, pendingBatch, epoch, btcPrice, false);
        }
    }

    function emitPricedInternal(
        BTCDownVaultV2.State storage s,
        uint256 epoch,
        uint256 price,
        int256 nav,
        uint256 target,
        uint256 orderId
    ) internal {
        emit EpochPriced(epoch, price, nav, target, s.adapter.shortNotionalUsd(), orderId);
    }

    function finalizeInternal(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => BTCDownVaultV2.PendingBatch) storage pendingBatch,
        uint256 epoch,
        bool restate
    ) internal {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (!pendingBatch[epoch].priced) revert EpochNotPriced();
        (,, , uint256 btcPrice) = VaultGateLib.snapshotInternal(
            s, restate ? BTCDownVaultV2.GateTrigger.Restatement : BTCDownVaultV2.GateTrigger.BatchRelease
        ); // pending order / mismatch block here
        releaseInternal(s, epochs, pendingBatch, epoch, btcPrice, restate);
    }

    /// @dev Terminal NAV: nobody mints into a dead vault. Deposits refund
    ///      in full from escrow; queued DOWN burns against a residual of
    ///      zero or less; the short closes under the emergency path, best
    ///      effort (a venue that cannot close does not trap the refund).
    ///      Caller has already removed the epoch's deposits from escrow.
    function settleTerminalInternal(
        BTCDownVaultV2.State storage s,
        uint256 epoch,
        BTCDownVaultV2.Epoch storage e,
        int256 nav
    ) internal {
        e.settled = true;
        e.settledAt = block.timestamp;
        e.terminal = true;
        s.nextEpochToSettle = epoch + 1;
        s.hedgeActive = false;
        VaultIntelligenceLib.resetAfterCloseInternal(s);
        if (e.totalRedemptions > 0) s.down.burn(address(this), e.totalRedemptions);
        s.totalClaimablePayouts += e.totalDeposits; // full refunds, claimable
        VaultAccountingLib.topUpMarginFromCashInternal(s);
        try s.adapter.closeAll() {} catch {}
        VaultAccountingLib.reconcileInsuranceAfterCloseInternal(s);
        VaultAccountingLib.pullResidualMarginToCashInternal(s);
        emitSettledInternal(s, epoch, e, 0, nav, 0, e.totalDeposits, 0, true);
    }

    function settleInternal(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => BTCDownVaultV2.PendingBatch) storage pendingBatch,
        uint256 epoch,
        bool restate
    ) internal {
        if (address(s.adapter) == address(0)) revert AdapterNotSet();
        if (epoch != s.nextEpochToSettle) revert EpochOutOfOrder();
        if (block.timestamp < VaultAccountingLib.epochEndInternal(s, epoch)) revert EpochNotEnded();
        if (pendingBatch[epoch].priced) revert EpochAlreadyPriced();
        if (s.pendingDeviation.active) revert DeviationAdjustmentPending();
        if (s.pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        BTCDownVaultV2.Epoch storage e = epochs[epoch];

        // 1. Snapshot with the accounting-mismatch gate (item 5).
        (int256 nav, uint256 q, uint256 supply, uint256 btcPrice) = VaultGateLib.snapshotInternal(
            s, restate ? BTCDownVaultV2.GateTrigger.Restatement : BTCDownVaultV2.GateTrigger.BatchPricing
        );
        // Sweep before releasing the epoch's escrow: queued deposits
        // are excluded from NAV while escrowed, and must not be swept
        // as if they were orphan residual.
        if (supply == 0) nav = sweepOrphanResidualInternal(s);
        s.totalQueuedDeposits -= e.totalDeposits;
        if (nav < 0 || (nav <= 0 && supply > 0)) {
            settleTerminalInternal(s, epoch, e, nav);
            return;
        }

        // 2. One batch price for every flow of the epoch.
        uint256 price = supply == 0 ? s.initialPriceUsd : (uint256(nav) * 1e18) / supply;
        e.priceUsd = price;
        e.collateralQ = q; // claims are fixed by this snapshot, never repriced

        // 3. Net flows at the batch price, fees to the vault.
        (uint256 minted, uint256 payout) = applyFlowsInternal(s, e, price, q);
        sweepOrphanResidualInternal(s); // full exit: no orphan NAV/short

        // 4. Resize only the delta toward the post-flow target (1x, or
        //    the intelligence exposure while that opt-in mode is on —
        //    the batch does not restore 1x over a cut; it is where the
        //    time re-entry is decided). Fees stayed in the vault, so
        //    post-flow NAV is read back from the identity rather than
        //    assumed.
        VaultIntelligenceLib.updateInternal(s, btcPrice, true);
        uint256 target = targetShortNotionalInternal(s);
        pendingBatch[epoch] = BTCDownVaultV2.PendingBatch({
            priced: true,
            navUsd: nav,
            mintedDown: minted,
            payoutCollateral: payout,
            targetNotionalUsd: target,
            pricedAt: block.timestamp
        });
        s.adapter.resizeShort(target);

        // 5. Reconcile before release (shared with the async path). A
        //    drift revert rolls the whole settlement back, record included.
        releaseInternal(s, epochs, pendingBatch, epoch, btcPrice, restate);
    }

    /// @dev Reconcile before release: actual notional within the drift
    ///      band of target, or release reverts — on the synchronous path
    ///      the whole settlement rolls back and escrow stays locked; on
    ///      the async path the priced batch simply stays unreleased.
    ///      Unless this is a restatement past the grace (§4), which
    ///      releases at the struck price with deposits paused. Cash
    ///      rebalancing (margin posting / payout funding) happens here,
    ///      after the fill: a real adapter that needs margin posted
    ///      before its order can fill must state that requirement — it
    ///      is a venue-choice criterion, not assumed away.
    function releaseInternal(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => BTCDownVaultV2.PendingBatch) storage pendingBatch,
        uint256 epoch,
        uint256 btcPrice,
        bool restate
    ) internal {
        BTCDownVaultV2.Epoch storage e = epochs[epoch];
        BTCDownVaultV2.PendingBatch storage p = pendingBatch[epoch];
        uint256 target = p.targetNotionalUsd;
        bool inBand = VaultGateLib.driftWithinBandInternal(s, target);
        if (!inBand && !restate) revert DriftTooHigh();
        VaultGateLib.emitGateInternal(
            s, restate ? BTCDownVaultV2.GateTrigger.Restatement : BTCDownVaultV2.GateTrigger.BatchRelease
        );

        // Cash buffer is a share of NAV, not of the (possibly
        // intelligence-scaled) target: a cut exposure must not post
        // the vault's cash to the venue as margin it no longer needs.
        int256 navNow = VaultAccountingLib.navUsdInternal(s);
        VaultAccountingLib.rebalanceCashInternal(s, navNow > 0 ? uint256(navNow) : 0);
        s.hedgeActive = !s.emergencyClosed;
        e.settled = true;
        e.settledAt = block.timestamp;
        s.nextEpochToSettle = epoch + 1;
        if (inBand) {
            s.lastResizePriceUsd = btcPrice;
            s.lastResizeAt = block.timestamp;
            s.exposureRestorePending = false;
            VaultAccountingLib.clearDepositsPauseInternal(s, target);
        } else {
            // Reference price stays put: the deviation crank (and the
            // deposit-pause repair path) keeps retrying the resize.
            e.restated = true;
            s.depositsPaused = true;
            emitRestatedInternal(s, epoch, e, p, target);
            emit DepositsPauseChanged(true, target, s.adapter.shortNotionalUsd());
        }
        emitSettledInternal(s, epoch, e, e.priceUsd, p.navUsd, p.mintedDown, p.payoutCollateral, target, false);
        delete pendingBatch[epoch]; // after the emits read the record
    }

    function emitRestatedInternal(
        BTCDownVaultV2.State storage s,
        uint256 epoch,
        BTCDownVaultV2.Epoch storage e,
        BTCDownVaultV2.PendingBatch storage p,
        uint256 target
    ) internal {
        emit EpochRestated(
            epoch,
            e.priceUsd,
            p.navUsd,
            target,
            s.adapter.shortNotionalUsd(),
            VaultAccountingLib.notionalDriftBpsInternal(s),
            VaultAccountingLib.effectiveLeverageBpsInternal(s)
        );
    }

    function emitSettledInternal(
        BTCDownVaultV2.State storage s,
        uint256 epoch,
        BTCDownVaultV2.Epoch storage e,
        uint256 price,
        int256 nav,
        uint256 minted,
        uint256 payout,
        uint256 target,
        bool terminal
    ) internal {
        uint256 actual = s.adapter.shortNotionalUsd();
        emit EpochSettled(
            epoch, price, nav, e.totalDeposits, e.totalRedemptions, minted, payout, target, actual, terminal
        );
    }

    /// @dev Mints/burns the epoch's net flows at the batch price and
    ///      reserves the payout. Aggregate first; per-user claims floor,
    ///      dust stays in the vault (WEEKLY_BATCH §4).
    function applyFlowsInternal(
        BTCDownVaultV2.State storage s,
        BTCDownVaultV2.Epoch storage e,
        uint256 price,
        uint256 q
    ) internal returns (uint256 minted, uint256 payout) {
        uint256 depositUsd = VaultAccountingLib.collateralToUsdInternal(e.totalDeposits, q);
        minted = (depositUsd * (BPS - s.feeBps) / BPS * 1e18) / price;
        uint256 payoutUsd = (e.totalRedemptions * price / 1e18) * (BPS - s.feeBps) / BPS;
        payout = VaultAccountingLib.usdToCollateralInternal(payoutUsd, q);
        if (s.insuranceSplitBps > 0 && s.feeBps > 0) {
            uint256 feeUsd = (depositUsd * s.feeBps) / BPS
                + ((e.totalRedemptions * price / 1e18) * s.feeBps) / BPS;
            uint256 toInsurance = (feeUsd * s.insuranceSplitBps) / BPS;
            if (toInsurance > 0) {
                // Earmark in collateral units at the settle mark q (B1).
                s.insuranceFundUnits += VaultAccountingLib.usdToCollateralInternal(toInsurance, q);
                emit FeesEarmarkedToInsurance(
                    feeUsd, toInsurance, VaultAccountingLib.insuranceFundUsdInternal(s)
                );
            }
        }
        if (minted > 0) s.down.mint(address(this), minted); // claimable, in supply now
        if (e.totalRedemptions > 0) s.down.burn(address(this), e.totalRedemptions);
        s.totalClaimablePayouts += payout;
    }

    /// @dev Zero supply means no holders: any residual NAV (retained
    ///      fees after a full redemption, a donation, funding on an
    ///      orphan short) belongs to the insurance fund, never to the
    ///      next depositor minting at the initial price — otherwise a
    ///      dust deposit captures the whole residual (AI
    ///      re-verification finding A1; same rule as the legacy
    ///      vault's orphan sweep). A negative residual is absorbed by
    ///      insurance first; what insurance cannot cover stays
    ///      negative and the caller settles terminally (deposits
    ///      refunded, nobody inherits the debt). Called before pricing
    ///      an empty vault and after flows that may empty it, so the
    ///      post-flow target is zero and the orphan short closes in
    ///      the same batch. No-op while supply is non-zero.
    function sweepOrphanResidualInternal(BTCDownVaultV2.State storage s) internal returns (int256 navAfter) {
        if (s.down.totalSupply() != 0) return VaultAccountingLib.navUsdInternal(s);
        int256 nav = VaultAccountingLib.navUsdInternal(s);
        uint256 q = VaultAccountingLib.collateralPriceInternal(s);
        if (nav > 0) {
            s.insuranceFundUnits += VaultAccountingLib.usdToCollateralInternal(uint256(nav), q);
            emit OrphanResidualSweptToInsurance(nav, VaultAccountingLib.insuranceFundUsdInternal(s));
            return 0;
        }
        uint256 insuranceUsd = VaultAccountingLib.insuranceFundUsdInternal(s);
        if (nav < 0 && insuranceUsd > 0) {
            uint256 cover = uint256(-nav) < insuranceUsd ? uint256(-nav) : insuranceUsd;
            uint256 coverUnits = VaultAccountingLib.usdToCollateralInternal(cover, q);
            if (coverUnits > s.insuranceFundUnits) coverUnits = s.insuranceFundUnits;
            s.insuranceFundUnits -= coverUnits;
            emit OrphanResidualSweptToInsurance(-int256(cover), VaultAccountingLib.insuranceFundUsdInternal(s));
            return nav + int256(cover);
        }
        return nav;
    }

    function targetShortNotionalInternal(BTCDownVaultV2.State storage s) internal view returns (uint256) {
        if (s.emergencyClosed) return 0; // emergency close survives settlement
        int256 nav = VaultAccountingLib.navUsdInternal(s);
        return nav > 0 ? VaultAccountingLib.targetForNavInternal(s, uint256(nav)) : 0;
    }
}
