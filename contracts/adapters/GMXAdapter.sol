// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../interfaces/IPerpAdapter.sol";

// =====================================================================
// LEGACY / SUPERSEDED STUB — do not pick up these TODOs as the
// current queue. TODOs 1-11 below were written for the legacy
// Phase 1 interface (IPerpAdapter: wBTC collateral, 2x short, daily
// rebalancing, PnL and funding settled in wBTC on every operation —
// hence, e.g., TODO 11's USDC-to-wBTC swap). On 2026-12-15 the
// author adopted a different design: USDC collateral, a 1x short,
// weekly batched rebalancing and lazy settlement, implemented in
// contracts/BTCDownVaultV2.sol against
// contracts/interfaces/ILazyPerpAdapter.sol. The TODOs below do NOT
// transfer automatically to ILazyPerpAdapter: some underlying venue
// problems recur in another shape (async execution, reconciliation,
// funding), others disappear with USDC collateral and lazy
// settlement, and each would have to be re-derived against the V2
// interface. A real venue adapter for V2 is separate, post-v1.0
// work that needs an express decision by the author — no mainnet,
// no real money. This stub stays as history and a record of the
// venue problems found; test/GMXAdapter.t.sol still pins that every
// function reverts (fail-closed).
// =====================================================================

/// @title GMXAdapter — STUB (not implemented)
/// @notice TODO: implement the real GMX v2 integration before any
///         use outside tests. This contract exists only to pin down the
///         interface and list the work that is missing. ALL functions revert.
///         Do not use with real money. See docs/ROADMAP.md (Phase 2).
/// @dev Items to implement:
///      TODO 1: store the GMX v2 addresses (Router, DataStore, ExchangeRouter,
///              BTC/USD market, collateral token) in the constructor.
///      TODO 2: `adjustShort` — open/increase/reduce the short position via
///              `ExchangeRouter.createOrder` (OrderType.MarketDecrease/Increase,
///              isLong = false), with max slippage and an execution callback.
///      TODO 3: `closeAll` — close the whole position via a decrease order.
///              Do not settle the funding again on close: the vault calls
///              `settleFunding` before `closeAll`, and on a real perp funding
///              is already settled when the position closes — settling twice
///              would pay/receive in duplicate (see IPerpAdapter).
///      TODO 4: `shortNotionalUsd` / `entryPrice` — read the position from the DataStore
///              (GMX position keys) and convert to USD 18 decimals.
///      TODO 5: `unrealizedPnlUsd` — compute PnL with the GMX mark price
///              (not our oracle price, to avoid divergence).
///      TODO 6: `pendingFundingUsd` — read the position's accrued funding.
///      TODO 7: handle GMX async execution (order created != executed),
///              reentrancy, and execution failure (position left unbalanced).
///      TODO 8: tests on an Arbitrum fork before any deploy.
///      TODO 9: `settlePnl` — when realizing the PnL, withdraw the profit from the
///              position on GMX to the vault (or cover the loss with the collateral), so
///              that the vault's wBTC balance tracks the NAV; without this the
///              redemption after a BTC fall cannot be paid (see IPerpAdapter).
///              `closeAll` receives the current price and settles before closing.
///      TODO 10: `settleFunding` — settle the accrued funding in wBTC with
///              the vault and zero the pending amount; adding funding to the NAV without
///              settling it would count unbacked money and the same funding
///              would be added again at every rebalance (see IPerpAdapter).
///              The vault calls `settleFunding` on EVERY operation (via `_settle`,
///              not only on rebalance), so the real adapter must
///              support frequent settlements — on GMX v2 funding is
///              settled when reducing/closing a position, so realizing
///              funding without touching the short notional needs its own
///              design (e.g.: minimal decrease with immediate reopen,
///              if the perp offers no standalone settlement).
///      TODO 11: the short's profit and funding arrive in USDC, not wBTC —
///              on GMX v2 the BTC-USDC market pays the short in the market's
///              short token (USDC). `settlePnl` / `settleFunding` must swap
///              USDC→wBTC before settling with the vault, because the
///              interface promises settlement in wBTC (see IPerpAdapter and
///              RELATORIO_VIABILIDADE.md §4.5). That swap is a third cost
///              the simulation and the fee model do not include (swap fee +
///              price impact, on top of the position fee), and a second
///              async step after the decrease order: the swap can fail or
///              execute at a worse price than the PnL was computed at, so
///              the settled wBTC can be less than the USD PnL — the adapter
///              must define what happens then (revert the settlement, settle
///              the realized amount and book the difference, or hold the
///              USDC until the swap succeeds) instead of silently settling
///              a different value. Hyperliquid has the same shape (margin
///              and PnL in USDC), so whichever adapter is built first
///              carries this TODO.
contract GMXAdapter is IPerpAdapter {
    error NotImplemented();
    error ZeroAddress();

    // TODO 1: GMX v2 addresses (fill in the constructor when implementing).
    address public immutable vault;

    constructor(address vault_) {
        if (vault_ == address(0)) revert ZeroAddress();
        vault = vault_;
    }

    function adjustShort(
        uint256,
        /* targetNotionalUsd */
        uint256 /* currentPrice */
    )
        external
        override
    {
        revert NotImplemented(); // TODO 2
    }

    function closeAll(
        uint256 /* currentPrice */
    )
        external
        override
    {
        revert NotImplemented(); // TODO 3
    }

    function shortNotionalUsd() external view override returns (uint256) {
        revert NotImplemented(); // TODO 4
    }

    function entryPrice() external view override returns (uint256) {
        revert NotImplemented(); // TODO 4
    }

    function unrealizedPnlUsd(
        uint256 /* currentPrice */
    )
        external
        view
        override
        returns (int256)
    {
        revert NotImplemented(); // TODO 5
    }

    function pendingFundingUsd() external view override returns (int256) {
        revert NotImplemented(); // TODO 6
    }

    function settlePnl(
        uint256 /* currentPrice */
    )
        external
        override
        returns (int256)
    {
        revert NotImplemented(); // TODO 9 + TODO 11 (USDC→wBTC swap before settling)
    }

    function settleFunding(
        uint256 /* currentPrice */
    )
        external
        override
        returns (int256)
    {
        revert NotImplemented(); // TODO 10 + TODO 11 (USDC→wBTC swap before settling)
    }
}
