// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "../BTCDownVaultV2.sol";
import "../interfaces/IOracle.sol";

/// @title VaultAccountingLib — NAV identity, cash, insurance, epoch clock
/// @notice External library (delegatecall) split out of `BTCDownVaultV2`
///         so the vault runtime fits the EIP-170 limit (24,576 bytes).
///         Behaviour is unchanged: every function here is the vault code
///         it replaces, operating on the vault's `State` storage struct
///         (address(this) and msg.sender are the vault's and the
///         caller's, exactly as before). Events/errors are redeclared
///         with identical signatures, so topics and selectors match the
///         vault ABI. `*Internal` functions are inlined into the other
///         libraries; the external entry points are what the vault
///         delegatecalls to.
library VaultAccountingLib {
    using SafeERC20 for IERC20;

    uint256 internal constant BPS = 10_000;
    uint256 internal constant EPOCH_LENGTH = 7 days;
    uint256 internal constant MAX_PRICE_AGE = 1 hours;

    event InsuranceDeposited(address indexed from, uint256 amount, uint256 insuranceFundUsd);
    event InsuranceWithdrawn(address indexed to, uint256 amount, uint256 insuranceFundUsd);
    event DepositsPauseChanged(bool paused, uint256 targetNotionalUsd, uint256 actualNotionalUsd);

    error ZeroAddress();
    error ZeroAmount();
    error StalePrice();
    error InsufficientLiquidity();
    error InsufficientInsuranceBalance();

    // --- Epoch clock ---

    function epochEnd(BTCDownVaultV2.State storage s, uint256 epoch) external view returns (uint256) {
        return epochEndInternal(s, epoch);
    }

    function currentEpoch(BTCDownVaultV2.State storage s) external view returns (uint256) {
        return (block.timestamp - s.anchor) / EPOCH_LENGTH;
    }

    function queueEpoch(BTCDownVaultV2.State storage s) external view returns (uint256) {
        return queueEpochInternal(s);
    }

    function epochEndInternal(BTCDownVaultV2.State storage s, uint256 epoch) internal view returns (uint256) {
        return s.anchor + (epoch + 1) * EPOCH_LENGTH;
    }

    /// @notice Epoch a request submitted now belongs to: after the cutoff
    ///         it rolls to the next epoch automatically and is never priced
    ///         in the closing one (WEEKLY_BATCH §1, anti-gaming).
    function queueEpochInternal(BTCDownVaultV2.State storage s) internal view returns (uint256) {
        uint256 epoch = (block.timestamp - s.anchor) / EPOCH_LENGTH;
        if (block.timestamp >= epochEndInternal(s, epoch) - s.cutoffSeconds) return epoch + 1;
        return epoch;
    }

    // --- NAV identity (REDESIGN §2) ---

    function cashUsd(BTCDownVaultV2.State storage s) external view returns (int256) {
        return cashUsdInternal(s);
    }

    function navUsd(BTCDownVaultV2.State storage s) external view returns (int256) {
        return navUsdInternal(s);
    }

    /// @notice DOWN price in USD (18 dec): NAV / supply, initial price when
    ///         the vault is empty, 0 when NAV is terminal.
    function downPriceUsd(BTCDownVaultV2.State storage s) external view returns (uint256) {
        uint256 supply = s.down.totalSupply();
        if (supply == 0) return s.initialPriceUsd;
        int256 nav = navUsdInternal(s);
        if (nav <= 0) return 0;
        return (uint256(nav) * 1e18) / supply;
    }

    /// @notice Target short notional: NAV at 1x (REDESIGN §3), scaled by
    ///         the intelligence exposure while that opt-in mode is on.
    ///         Disabled, `exposureBps` is BPS and this is exactly NAV.
    function targetShortNotionalUsd(BTCDownVaultV2.State storage s) external view returns (uint256) {
        int256 nav = navUsdInternal(s);
        return nav > 0 ? targetForNavInternal(s, uint256(nav)) : 0;
    }

    /// @notice Signed drift of the actual notional from target, in bps of
    ///         target (the reconciliation measuring instrument, item 5).
    function notionalDriftBps(BTCDownVaultV2.State storage s) external view returns (int256) {
        return notionalDriftBpsInternal(s);
    }

    /// @notice Actual notional / NAV in bps (10,000 = exactly -1x; below =
    ///         under-hedged, above = over-hedged — RECONCILIATION_GATE §1).
    function effectiveLeverageBps(BTCDownVaultV2.State storage s) external view returns (uint256) {
        return effectiveLeverageBpsInternal(s);
    }

    /// @notice Vault cash in USD (18 dec, signed): stablecoin balance
    ///         marked at q, excluding queued escrow and reserved claim
    ///         payouts. Queued collateral counting as NAV would misprice
    ///         every holder. Signed because a reserved payout can exceed
    ///         the current balance while the margin withdrawal that funds
    ///         it is still pending — clamping at zero would overstate the
    ///         NAV and the post-flow short target by the shortfall.
    function cashUsdInternal(BTCDownVaultV2.State storage s) internal view returns (int256) {
        uint256 balance = s.collateral.balanceOf(address(this));
        uint256 reserved = s.totalQueuedDeposits + s.totalClaimablePayouts;
        uint256 q = collateralPriceInternal(s);
        if (balance >= reserved) return int256(collateralToUsdInternal(balance - reserved, q));
        return -int256(collateralToUsdInternal(reserved - balance, q));
    }

    /// @notice The single NAV identity. Reporting read: no freshness checks
    ///         (settlement enforces them before pricing anything).
    function navUsdInternal(BTCDownVaultV2.State storage s) internal view returns (int256) {
        if (address(s.adapter) == address(0)) return cashUsdInternal(s) - int256(insuranceFundUsdInternal(s));
        (uint256 mark,) = s.adapter.markPrice();
        return cashUsdInternal(s) + int256(s.adapter.marginUsd()) + s.adapter.unrealizedPnlUsd(mark)
            + s.adapter.accruedFundingUsd() - int256(s.adapter.pendingFeesUsd())
            - int256(insuranceFundUsdInternal(s));
    }

    function targetForNavInternal(BTCDownVaultV2.State storage s, uint256 nav) internal view returns (uint256) {
        return (nav * s.exposureBps) / BPS;
    }

    function notionalDriftBpsInternal(BTCDownVaultV2.State storage s) internal view returns (int256) {
        if (address(s.adapter) == address(0)) return 0;
        int256 nav = navUsdInternal(s);
        uint256 target = nav > 0 ? targetForNavInternal(s, uint256(nav)) : 0;
        if (target == 0) return s.adapter.shortNotionalUsd() > 0 ? int256(BPS) : int256(0);
        int256 diff = int256(s.adapter.shortNotionalUsd()) - int256(target);
        return (diff * int256(BPS)) / int256(target);
    }

    function effectiveLeverageBpsInternal(BTCDownVaultV2.State storage s) internal view returns (uint256) {
        if (address(s.adapter) == address(0)) return 0;
        int256 nav = navUsdInternal(s);
        if (nav <= 0) return 0;
        return (s.adapter.shortNotionalUsd() * BPS) / uint256(nav);
    }

    // --- Insurance fund (excluded from NAV, held as vault cash) ---
    // Tracked in collateral units and marked at the same q as the cash
    // (like the adapter margin after finding A3): a USD-fixed earmark let
    // the owner withdraw extra units during a depeg and capture the
    // holders' repeg recovery (AI re-verification finding B1).

    function insuranceFundUsdInternal(BTCDownVaultV2.State storage s) internal view returns (uint256) {
        return collateralToUsdInternal(s.insuranceFundUnits, collateralPriceInternal(s));
    }

    /// @notice Anyone may top up insurance; it mints nothing and does not
    ///         move the NAV or the DOWN price.
    function depositInsurance(BTCDownVaultV2.State storage s, uint256 amount) external {
        if (amount == 0) revert ZeroAmount();
        s.collateral.safeTransferFrom(msg.sender, address(this), amount);
        s.insuranceFundUnits += amount;
        emit InsuranceDeposited(msg.sender, amount, insuranceFundUsdInternal(s));
    }

    /// @notice Owner withdraws insurance collateral, capped at the units
    ///         the fund actually holds and at cash beyond escrow/payouts,
    ///         so holder money can never leave through this path — at any
    ///         q. The onlyOwner gate stays on the vault wrapper.
    function withdrawInsurance(BTCDownVaultV2.State storage s, address to, uint256 amount) external {
        if (to == address(0)) revert ZeroAddress();
        if (amount == 0) revert ZeroAmount();
        uint256 balance = s.collateral.balanceOf(address(this));
        uint256 reserved = s.totalQueuedDeposits + s.totalClaimablePayouts;
        if (amount > s.insuranceFundUnits || amount > (balance > reserved ? balance - reserved : 0)) {
            revert InsufficientInsuranceBalance();
        }
        s.insuranceFundUnits -= amount;
        s.collateral.safeTransfer(to, amount);
        emit InsuranceWithdrawn(to, amount, insuranceFundUsdInternal(s));
    }

    // --- Depeg deposit pause (REDESIGN §4; adopted q < 0.98 at deploy) ---

    function depegDepositPauseActive(BTCDownVaultV2.State storage s) external view returns (bool) {
        return depegDepositPauseActiveInternal(s);
    }

    /// @notice True while new deposit queueing is paused on depeg:
    ///         threshold enabled and (fresh q below it, or q cannot be
    ///         verified fresh — new money does not enter on an
    ///         unverifiable peg). At q == threshold deposits resume.
    ///         Reporting read: never reverts.
    function depegDepositPauseActiveInternal(BTCDownVaultV2.State storage s) internal view returns (bool) {
        uint256 threshold = s.depegPauseThresholdQ;
        if (threshold == 0) return false;
        (uint256 q, uint256 updatedAt) = s.collateralOracle.getPrice();
        if (q == 0 || updatedAt > block.timestamp || block.timestamp - updatedAt > MAX_PRICE_AGE) {
            return true;
        }
        return q < threshold;
    }

    // --- Cash / margin moves ---

    /// @dev Cash moves only for the net payout and margin safety
    ///      (LAZY_SETTLEMENT §4): keep `cashBufferBps` of NAV as vault
    ///      cash, post the excess as margin, withdraw from available
    ///      margin when cash (including reserved payouts) falls short.
    ///      Reverts if reserved payouts cannot be covered — releasing
    ///      claims the vault cannot pay is not an option.
    function rebalanceCashInternal(BTCDownVaultV2.State storage s, uint256 navAfterFlows) internal {
        uint256 q = collateralPriceInternal(s);
        uint256 bufferUsd = (navAfterFlows * s.cashBufferBps) / BPS;
        uint256 wantBalance = s.totalClaimablePayouts + usdToCollateralInternal(bufferUsd, q) + s.insuranceFundUnits;
        uint256 balance = s.collateral.balanceOf(address(this));
        if (balance < wantBalance) {
            uint256 shortfallUsd = collateralToUsdInternal(wantBalance - balance, q);
            uint256 available = s.adapter.availableMarginUsd();
            uint256 withdraw = shortfallUsd > available ? available : shortfallUsd;
            if (withdraw > 0) s.adapter.withdrawMarginUsd(withdraw);
            balance = s.collateral.balanceOf(address(this));
            if (balance < s.totalClaimablePayouts) revert InsufficientLiquidity();
        } else if (balance > wantBalance) {
            uint256 excessUsd = collateralToUsdInternal(balance - wantBalance, q);
            if (excessUsd > 0) {
                s.collateral.forceApprove(address(s.adapter), usdToCollateralInternal(excessUsd, q));
                s.adapter.depositMarginUsd(excessUsd);
            }
        }
    }

    /// @dev Posts free vault cash (balance beyond escrow and reserved
    ///      payouts) as margin before a full close: the cash buffer sits
    ///      outside the venue, so a realized loss can exceed posted margin
    ///      while the vault as a whole still covers it. Without the top-up
    ///      the close reverts and the short stays open in a dead vault.
    function topUpMarginFromCashInternal(BTCDownVaultV2.State storage s) internal {
        uint256 balance = s.collateral.balanceOf(address(this));
        uint256 reserved = s.totalQueuedDeposits + s.totalClaimablePayouts;
        if (balance <= reserved) return;
        uint256 freeUsd = collateralToUsdInternal(balance - reserved, collateralPriceInternal(s));
        if (freeUsd == 0) return;
        s.collateral.forceApprove(address(s.adapter), balance - reserved);
        try s.adapter.depositMarginUsd(freeUsd) {} catch {}
    }

    /// @dev After a full close, pull residual venue margin back to vault
    ///      cash up to what cash must hold (claimable payouts + the
    ///      insurance earmark). The pre-close top-up posts all free cash
    ///      — earmark included — as margin; without this pull-back the
    ///      surviving earmark stays stranded on the venue and
    ///      `withdrawInsurance` reverts on free cash even though the
    ///      value exists. Best effort: a venue that cannot release
    ///      margin does not trap the close/refund path.
    function pullResidualMarginToCashInternal(BTCDownVaultV2.State storage s) internal {
        uint256 wantBalance = s.totalClaimablePayouts + s.insuranceFundUnits;
        uint256 balance = s.collateral.balanceOf(address(this));
        if (balance >= wantBalance) return;
        uint256 shortfallUsd = collateralToUsdInternal(wantBalance - balance, collateralPriceInternal(s));
        uint256 available = s.adapter.availableMarginUsd();
        uint256 withdraw = shortfallUsd > available ? available : shortfallUsd;
        if (withdraw > 0) {
            try s.adapter.withdrawMarginUsd(withdraw) {} catch {}
        }
    }

    /// @dev After a full close the insurance earmark is bookkeeping over
    ///      whatever value actually remains (cash + margin + funding -
    ///      fees, before the earmark itself): a loss that ate the fund
    ///      must shrink it, never leave it overstated (legacy rule).
    function reconcileInsuranceAfterCloseInternal(BTCDownVaultV2.State storage s) internal {
        int256 remaining = cashUsdInternal(s) + int256(s.adapter.marginUsd())
            + s.adapter.accruedFundingUsd() - int256(s.adapter.pendingFeesUsd());
        uint256 cap = remaining > 0 ? uint256(remaining) : 0;
        uint256 capUnits = usdToCollateralInternal(cap, collateralPriceInternal(s));
        if (s.insuranceFundUnits > capUnits) s.insuranceFundUnits = capUnits;
    }

    /// @dev First in-band resize clears the restatement deposit pause
    ///      automatically (§4) — no manual unpause to forget.
    function clearDepositsPauseInternal(BTCDownVaultV2.State storage s, uint256 target) internal {
        if (!s.depositsPaused) return;
        s.depositsPaused = false;
        emit DepositsPauseChanged(false, target, s.adapter.shortNotionalUsd());
    }

    // --- Prices and unit conversions ---

    function freshPriceInternal(IOracle oracle) internal view returns (uint256 price) {
        uint256 updatedAt;
        (price, updatedAt) = oracle.getPrice();
        if (price == 0 || updatedAt > block.timestamp || block.timestamp - updatedAt > MAX_PRICE_AGE) {
            revert StalePrice();
        }
    }

    function collateralPriceInternal(BTCDownVaultV2.State storage s) internal view returns (uint256 q) {
        (q,) = s.collateralOracle.getPrice();
        if (q == 0) q = 1e8;
    }

    /// @dev Collateral units (6 dec) marked at q (8 dec) -> USD (18 dec).
    function collateralToUsdInternal(uint256 amount, uint256 q) internal pure returns (uint256) {
        return amount * q * 1e4; // (amount/1e6) * (q/1e8) dollars, scaled to 18 dec
    }

    /// @dev USD (18 dec) -> collateral units (6 dec) at q (8 dec), floored.
    function usdToCollateralInternal(uint256 usd, uint256 q) internal pure returns (uint256) {
        return usd / (1e4 * q); // inverse of collateralToUsdInternal, floored
    }
}
