// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

// =====================================================================
// LEGACY / SUPERSEDED — interface of the Phase 1 design, not the
// current product. On 2026-12-15 the author adopted USDC
// collateral, a 1x short, weekly batched rebalancing and lazy
// settlement: contracts/BTCDownVaultV2.sol speaking to
// contracts/interfaces/ILazyPerpAdapter.sol. This interface instead
// promises settlement in wBTC on every operation for the legacy
// wBTC / 2x / daily vault (contracts/BTCDownVault.sol). It stays as
// history and because the legacy vault, its mock and their tests
// still compile and run against it. Do not implement a new adapter
// against this interface as product work: a real adapter for V2 is
// different work, against ILazyPerpAdapter, and a post-v1.0 limit
// that needs an express decision by the author — no mainnet, no
// real money. Where the two interfaces conflict, ILazyPerpAdapter
// wins.
// =====================================================================

/// @title IPerpAdapter — pluggable interface for the perpetual short position
/// @notice The vault does NOT depend on any specific perp. Any adapter that
///         implements this interface can be plugged in (GMX v2, Hyperliquid,
///         or another). In the MVP only the MockPerpAdapter is functional; the GMXAdapter
///         is a stub with explicit TODOs (see contracts/adapters/GMXAdapter.sol).
/// @dev USD values with 18 decimals; prices with 8 decimals (Chainlink standard).
interface IPerpAdapter {
    /// @notice Adjusts the short to `targetNotionalUsd` at price `currentPrice`.
    ///         On adjustment, the accrued PnL is realized (the entry becomes
    ///         the current price), mirroring the vault's rebalance.
    /// @dev The vault calls this and immediately records the NAV as if the
    ///      short were at the target — it never reads the real notional back
    ///      (`currentNavUsd` only checks whether it is zero). That is only
    ///      true for a synchronous adapter (the mock). On an async perp
    ///      (GMX v2: order created != executed) the adjustment may land
    ///      later, at another price, or fail entirely, and the vault would
    ///      keep pricing mints and redemptions as if hedged at 2x while
    ///      the real position is stale — see `docs/RISKS.md` §5 and TODO 7
    ///      of `GMXAdapter`. A real adapter must close this gap (synchronous
    ///      execution, notional reconciliation before the next operation, or
    ///      holding new operations until the pending order settles).
    function adjustShort(uint256 targetNotionalUsd, uint256 currentPrice) external;

    /// @notice Closes the entire short position (used on emergency pause).
    ///         Realizes the pending PnL in wBTC with the vault before zeroing,
    ///         like `settlePnl` (closing without settling would discard the PnL and the
    ///         vault balance would stop tracking the NAV). Receives the
    ///         current price to settle the PnL at market price.
    /// @dev Pending funding is NOT settled here: the vault settles it via
    ///      `settleFunding` inside `_settle`, before `closeAll` (see
    ///      `emergencyCloseAndPause`), so a real adapter must not
    ///      settle the funding again on close — on a real perp
    ///      funding is settled when the position closes, and settling it twice
    ///      would pay/receive in duplicate.
    function closeAll(uint256 currentPrice) external;

    /// @return Current short notional, in USD (18 decimals).
    function shortNotionalUsd() external view returns (uint256);

    /// @return Short entry price, with 8 decimals.
    function entryPrice() external view returns (uint256);

    /// @notice Unrealized PnL of the short at price `currentPrice`, in USD
    ///         (18 decimals, signed: positive = short profit).
    function unrealizedPnlUsd(uint256 currentPrice) external view returns (int256);

    /// @notice Funding accrued to receive (positive) or to pay (negative)
    ///         since the last settlement via `settleFunding`, in USD
    ///         (18 decimals, signed).
    /// @dev In the MVP the mock returns the value set in tests (0 by
    ///      default); the real adapter must read the funding from the perp. Only
    ///      `settleFunding` zeroes this accrual — reading the value without settling
    ///      and adding it to the NAV would count the same funding at every rebalance.
    function pendingFundingUsd() external view returns (int256);

    /// @notice Realizes the short's accrued funding and settles it in wBTC with
    ///         the vault: funding received -> the adapter transfers wBTC to the
    ///         vault; funding paid -> the adapter withdraws wBTC from the vault (the
    ///         vault approves the adapter in the constructor). After settlement
    ///         the pending funding zeroes, so it is not added to the NAV twice.
    ///         The vault calls this function on every operation, via
    ///         `_settle()` (deposit, redeem, `rebalance()` and emergency
    ///         close), and adds the realized value to the NAV — the mint
    ///         and redeem price must include the accrued funding, otherwise
    ///         whoever enters or exits transfers value with the old holders.
    /// @dev On venues that pay funding in the market's short token (USDC on
    ///      GMX v2 BTC-USDC and on Hyperliquid), the adapter must swap
    ///      USDC→wBTC before settling — the vault only accepts wBTC. That
    ///      swap costs a fee and price impact and is a second async step
    ///      after the position change, and neither the simulation nor the
    ///      fee model includes it (see TODO 11 of `GMXAdapter` and
    ///      `RELATORIO_VIABILIDADE.md` §4.5).
    /// @dev Without this settlement, the funding read at rebalance would be
    ///      added to the NAV with no wBTC backing — and added again at every
    ///      rebalance, because nothing would mark the funding as consumed.
    ///      It is the same problem `settlePnl` solves for PnL: the vault's
    ///      wBTC balance must track the NAV, otherwise redemption
    ///      asks for more wBTC than the vault has (e.g.: US$ 9,000 of funding
    ///      added to a US$ 90,000 NAV makes redeeming 900 DOWN ask for
    ///      1.1 BTC with only 1 BTC in the vault).
    /// @return fundingUsd Realized funding, in USD 18 decimals (positive = received).
    function settleFunding(uint256 currentPrice) external returns (int256 fundingUsd);

    /// @notice Realizes the short's unrealized PnL and settles it in wBTC with
    ///         the vault: profit -> the adapter transfers wBTC to the vault; loss
    ///         -> the adapter withdraws wBTC from the vault (the vault approves the adapter
    ///         in the constructor). After settlement the entry becomes the
    ///         current price (realized PnL = 0), as on rebalance.
    /// @dev Without this settlement the formula NAV would count the short's profit,
    ///      but the vault's wBTC balance would not — and a redemption after a BTC fall
    ///      would ask for more wBTC than the vault has (e.g.: 3 BTC of redemption with
    ///      only 1 BTC deposited). Settlement makes the vault balance track
    ///      the NAV: BTC balance * P = NAV (up to fees and rounding).
    ///      On venues that pay the short's profit in the market's short token
    ///      (USDC on GMX v2 BTC-USDC and on Hyperliquid), the adapter must swap
    ///      USDC→wBTC before settling — the vault only accepts wBTC. That swap
    ///      costs a fee and price impact and is a second async step after the
    ///      position change; a failed or worse-priced swap settles less wBTC
    ///      than the USD PnL, so the adapter must define the failure mode
    ///      instead of silently settling a different value (see TODO 11 of
    ///      `GMXAdapter` and `RELATORIO_VIABILIDADE.md` §4.5). Neither the
    ///      simulation nor the fee model includes the swap cost.
    /// @return pnlUsd Realized PnL, in USD 18 decimals (positive = profit).
    function settlePnl(uint256 currentPrice) external returns (int256 pnlUsd);
}
