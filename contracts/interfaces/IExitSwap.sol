// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title IExitSwap — opt-in stablecoin -> BTC exit swap (REDESIGN §5)
/// @notice The vault's default payout stays the dollar collateral; the
///         that default is the adopted decision (docs/OWNER_DECISIONS.md).
///         A redeemer who wants BTC opts in per claim and bears the
///         swap cost: the router pulls exactly `collateralIn` (6-decimal
///         stablecoin units) from the caller and sends BTC (8-decimal
///         units) to `recipient`, reverting if the output would be
///         below `minBtcOut`. The vault measures the recipient's actual
///         BTC balance delta (not the returned amount), so a router
///         that under-delivers — or lies about delivering — cannot
///         consume a claim. No venue is chosen by this interface.
interface IExitSwap {
    /// @notice BTC (8 dec) the router would pay for `collateralIn`
    ///         (6 dec) right now, net of its fees/impact. May revert
    ///         when the router cannot price (stale marks, no liquidity).
    function quoteBtcOut(uint256 collateralIn) external view returns (uint256 btcOut);

    /// @notice Swaps exactly `collateralIn` pulled from the caller for
    ///         at least `minBtcOut` BTC sent to `recipient`.
    function swapExactIn(uint256 collateralIn, uint256 minBtcOut, address recipient)
        external
        returns (uint256 btcOut);
}
