// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "../interfaces/IPerpAdapter.sol";

// =====================================================================
// LEGACY / SUPERSEDED — test mock of the Phase 1 design, not of the
// current product. On 2026-12-15 the author adopted USDC
// collateral, a 1x short, weekly batched rebalancing and lazy
// settlement: contracts/BTCDownVaultV2.sol, whose tests use
// contracts/adapters/MockLazyPerpAdapter.sol. This mock implements
// the legacy IPerpAdapter (wBTC settlement, 2x target, daily vault)
// and stays because the legacy vault's tests still run against it
// (test/BTCDownVault.t.sol, test/Deploy.t.sol; the fork test is
// skipped without an RPC URL). Do not wire it into V2 work or read
// its synchronous, settle-everything behavior as the adopted
// design. No mainnet and no real money without a separate, express
// decision by the author.
// =====================================================================

/// @title MockPerpAdapter — simulated perp for vault tests
/// @notice Keeps a virtual short: `adjustShort` sets the notional and zeroes
///         the PnL (the entry becomes the current price), as happens when
///         the vault realizes the PnL on rebalance. `unrealizedPnlUsd`
///         computes the linear PnL of the short since entry:
///         pnl = notional * (entry - current) / entry.
///         Funding: `setPendingFunding` sets the accrued funding (test
///         only; 0 by default) and `settleFunding` settles it in wBTC
///         and zeroes the pending amount — the real adapter must read the funding from the perp
///         and actually withdraw/pay it. Only the vault can call the
///         write functions, except `setPendingFunding` (test
///         setup); anyone can read.
/// @notice PNL SETTLEMENT (`settlePnl`): the mock is the short's counterparty and
///         needs wBTC to pay the profit — tests fund it with
///         wBTC (see `test/BTCDownVault.t.sol`). Short profit: the mock
///         transfers wBTC to the vault; loss: the mock withdraws wBTC from the vault
///         (the vault approves the adapter in the constructor). The loss withdrawn is
///         capped at the vault balance: beyond 2x the reference price the
///         short's loss would exceed the entire collateral — on a real perp the
///         position would have been liquidated before — so the mock never leaves the
///         vault balance negative. Without this settlement a redemption after a BTC fall
///         would ask for more wBTC than the vault has (see IPerpAdapter).
contract MockPerpAdapter is IPerpAdapter {
    using SafeERC20 for IERC20;

    address public immutable vault;
    IERC20 public immutable wbtc; // 8 decimals
    uint256 private _shortNotionalUsd; // 18 decimals
    uint256 private _entryPrice; // 8 decimals
    /// @notice Funding accrued since the last settlement via
    ///         `settleFunding`, in USD 18 decimals (positive = receivable).
    ///         Tests only: `setPendingFunding` sets it.
    int256 private _pendingFundingUsd;

    error OnlyVault();
    error ZeroAddress();

    constructor(address vault_, address wbtc_) {
        if (vault_ == address(0) || wbtc_ == address(0)) revert ZeroAddress();
        vault = vault_;
        wbtc = IERC20(wbtc_);
    }

    modifier onlyVault() {
        if (msg.sender != vault) revert OnlyVault();
        _;
    }

    function adjustShort(uint256 targetNotionalUsd, uint256 currentPrice) external override onlyVault {
        _shortNotionalUsd = targetNotionalUsd;
        _entryPrice = currentPrice;
    }

    function closeAll(uint256 currentPrice) external override onlyVault {
        // Close the position realizing the pending PnL at the current price (otherwise the
        // profit/loss would be discarded and the vault balance would stop
        // tracking the NAV).
        _settlePnl(currentPrice);
        _shortNotionalUsd = 0;
        _entryPrice = 0;
    }

    function shortNotionalUsd() external view override returns (uint256) {
        return _shortNotionalUsd;
    }

    function entryPrice() external view override returns (uint256) {
        return _entryPrice;
    }

    function unrealizedPnlUsd(uint256 currentPrice) external view override returns (int256) {
        return _pnlUsd(currentPrice);
    }

    function _pnlUsd(uint256 currentPrice) internal view returns (int256) {
        if (_shortNotionalUsd == 0 || _entryPrice == 0) return 0;
        int256 diff = int256(_entryPrice) - int256(currentPrice);
        return (int256(_shortNotionalUsd) * diff) / int256(_entryPrice);
    }

    function pendingFundingUsd() external view override returns (int256) {
        return _pendingFundingUsd;
    }

    /// @notice Sets the accrued funding (tests only).
    function setPendingFunding(int256 fundingUsd) external {
        _pendingFundingUsd = fundingUsd;
    }

    /// @notice Realizes the accrued funding and settles it in wBTC with the vault,
    ///         zeroing the pending amount (so it is not added to the NAV twice).
    /// @dev Funding received: the mock transfers wBTC to the vault. Funding paid:
    ///      the mock withdraws wBTC from the vault (via the allowance given by the vault in the
    ///      constructor), capped at the vault balance — same cap used in
    ///      `settlePnl`, so as not to stall the rebalance. The mock needs
    ///      wBTC to pay the funding received; tests fund it
    ///      with 10 BTC (see `test/BTCDownVault.t.sol`).
    function settleFunding(uint256 currentPrice) external override onlyVault returns (int256 fundingUsd) {
        fundingUsd = _pendingFundingUsd;
        if (fundingUsd > 0) {
            uint256 wbtcAmount = (uint256(fundingUsd) * 1e8) / (currentPrice * 1e10);
            if (wbtcAmount > 0) wbtc.safeTransfer(vault, wbtcAmount);
        } else if (fundingUsd < 0) {
            uint256 wbtcAmount = (uint256(-fundingUsd) * 1e8) / (currentPrice * 1e10);
            uint256 vaultBalance = wbtc.balanceOf(vault);
            if (wbtcAmount > vaultBalance) wbtcAmount = vaultBalance;
            if (wbtcAmount > 0) wbtc.safeTransferFrom(vault, address(this), wbtcAmount);
        }
        _pendingFundingUsd = 0;
        return fundingUsd;
    }

    /// @notice Realizes the short's PnL and settles it in wBTC with the vault.
    /// @dev Profit: transfers wBTC from the mock to the vault. Loss: withdraws
    ///      wBTC from the vault (via the allowance given by the vault in the constructor),
    ///      capped at the vault balance (see the header warning).
    ///      After settlement the entry becomes the current price.
    function settlePnl(uint256 currentPrice) external override onlyVault returns (int256 pnlUsd) {
        return _settlePnl(currentPrice);
    }

    function _settlePnl(uint256 currentPrice) internal returns (int256 pnlUsd) {
        pnlUsd = _pnlUsd(currentPrice);
        if (pnlUsd > 0) {
            // profit in USD (18 dec) -> wBTC (8 dec): pnlUsd * 1e8 / price18
            uint256 wbtcAmount = (uint256(pnlUsd) * 1e8) / (currentPrice * 1e10);
            if (wbtcAmount > 0) wbtc.safeTransfer(vault, wbtcAmount);
        } else if (pnlUsd < 0) {
            uint256 wbtcAmount = (uint256(-pnlUsd) * 1e8) / (currentPrice * 1e10);
            // The loss never exceeds the vault balance (the position would have been
            // liquidated by the perp before); cap it so as not to revert the
            // settlement or stall the emergency close.
            uint256 vaultBalance = wbtc.balanceOf(vault);
            if (wbtcAmount > vaultBalance) wbtcAmount = vaultBalance;
            if (wbtcAmount > 0) wbtc.safeTransferFrom(vault, address(this), wbtcAmount);
        }
        if (_shortNotionalUsd > 0) _entryPrice = currentPrice;
        return pnlUsd;
    }
}
