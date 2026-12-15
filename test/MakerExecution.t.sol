// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";

/// @title Maker ladder tests (Foundry)
/// @notice Pins the non-fill ladder of `docs/MAKER_EXECUTION.md` §§2-4
///         against the mock's opt-in async mode: post-only limit off the
///         mark, offset halving per rest step without ever crossing,
///         escalation to taker under the slippage cap at the trigger
///         deadline, partial fills with the remainder recomputed from the
///         actual notional, stale-mark cancellation, no stacked orders,
///         and maker/taker fees recorded as what they were in the
///         pending-fees bucket. Fixture: NAV US$ 90,000, short 1 BTC at
///         BTC US$ 90,000 (1x), dust US$ 10.
///         Run with: forge test
contract MakerExecutionTest is Test {
    MockLazyPerpAdapter internal adapter;

    address internal vaultAddr = address(0xBEEF);
    uint256 internal constant USD = 1e18;
    uint256 internal constant PRICE = 1e8;

    function setUp() public {
        adapter = new MockLazyPerpAdapter(vaultAddr, 10 * USD, 500);
        adapter.depositMargin(90_000 * USD);
        adapter.setMarkPrice(90_000 * PRICE);
        vm.prank(vaultAddr);
        adapter.resizeShort(90_000 * USD); // open 1 BTC short at 90,000 (1x)
    }

    function _place(uint256 target, bool isBatch) internal returns (uint256) {
        vm.prank(vaultAddr);
        return adapter.placeMakerResize(target, isBatch);
    }

    /// Batch ladder: sell limit starts 2 bps above the mark (90,018),
    /// halves to 1 bp (90,009) after the 15-minute rest, then rests at
    /// the mark (90,000) — never below it. Nothing fills meanwhile, so
    /// the actual notional never moves on placement or reprice.
    function testEscadaBatchRepriceSemCruzarMark() public {
        uint256 id = _place(180_000 * USD, true);
        assertGt(id, 0);
        (,,,, uint256 limit, uint256 offset,,,) = adapter.makerOrder();
        assertEq(limit, 90_018 * PRICE);
        assertEq(offset, 2);
        assertEq(adapter.shortNotionalUsd(), 90_000 * USD); // pending != filled
        assertEq(adapter.pendingOrder().orderId, id);

        vm.warp(block.timestamp + 15 minutes);
        assertTrue(adapter.advanceExecution());
        (,,,, limit, offset,,,) = adapter.makerOrder();
        assertEq(limit, 90_009 * PRICE);
        assertEq(offset, 1);

        vm.warp(block.timestamp + 15 minutes);
        assertTrue(adapter.advanceExecution());
        (,,,, limit, offset,,,) = adapter.makerOrder();
        assertEq(limit, 90_000 * PRICE); // at the mark, never crossing
        assertEq(offset, 0);
        assertEq(adapter.shortNotionalUsd(), 90_000 * USD);
    }

    /// Decreasing is a buy: the limit sits below the mark. The deviation
    /// leash rests 30 minutes per step, so a crank at 15 minutes does
    /// not reprice yet.
    function testDecreaseLimitAbaixoDoMarkELeashDesvio() public {
        _place(45_000 * USD, false);
        (,,,, uint256 limit,,,,) = adapter.makerOrder();
        assertEq(limit, 89_982 * PRICE);

        vm.warp(block.timestamp + 15 minutes);
        assertTrue(adapter.advanceExecution());
        (,,,,, uint256 offset, uint256 step,,) = adapter.makerOrder();
        assertEq(offset, 2);
        assertEq(step, 0);

        vm.warp(block.timestamp + 15 minutes);
        assertTrue(adapter.advanceExecution());
        (,,,,, offset, step,,) = adapter.makerOrder();
        assertEq(offset, 1);
        assertEq(step, 1);
    }

    /// Batch escalation at the 1-hour deadline: the remaining delta fills
    /// as taker at the mark, the 4.5 bps fee (US$ 40.50 on US$ 90,000)
    /// lands in the pending-fees bucket, and no order remains.
    function testEscalacaoBatchTakerComTaxa() public {
        _place(180_000 * USD, true);
        vm.warp(block.timestamp + 1 hours);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.shortNotionalUsd(), 180_000 * USD);
        assertEq(adapter.pendingFeesUsd(), 40_500_000_000_000_000_000); // US$ 40.50
        assertEq(adapter.pendingOrder().orderId, 0);
        assertFalse(adapter.advanceExecution()); // nothing left to advance
    }

    /// Escalation that cannot fill inside the 10 bps slippage cap does
    /// not fill at a worse price: the order is cancelled, the notional
    /// stays where it was (reported drift), and no fee is charged.
    function testEscalacaoAcimaDoCapNaoPreenche() public {
        adapter.setTakerSlippageBps(11);
        _place(180_000 * USD, true);
        vm.warp(block.timestamp + 1 hours);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.shortNotionalUsd(), 90_000 * USD);
        assertEq(adapter.pendingFeesUsd(), 0);
        assertEq(adapter.pendingOrder().orderId, 0);
    }

    /// Partial maker fill mid-ladder: half the delta fills at the limit,
    /// the 1.5 bps maker fee (US$ 6.75 on US$ 45,000) is recorded as
    /// maker, the order stays resting with the remainder recomputed from
    /// the actual notional, and filling the rest ends within dust.
    function testFillParcialMakerERemainder() public {
        _place(180_000 * USD, true);
        adapter.setMakerFillBpsOnAdvance(5_000);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.pendingFeesUsd(), 6_750_000_000_000_000_000); // US$ 6.75
        // 45,000 filled at 90,018 is ~44,991 of notional at the 90,000 mark.
        assertApproxEqAbs(adapter.shortNotionalUsd(), 134_991 * USD, 1 * USD);
        assertGt(adapter.pendingOrder().orderId, 0);

        adapter.setMakerFillBpsOnAdvance(10_000);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.pendingOrder().orderId, 0); // remainder within dust
        assertApproxEqAbs(adapter.shortNotionalUsd(), 180_000 * USD, 10 * USD);
    }

    /// A stale mark cancels the resting order without replacement, and
    /// while an order rests neither a second maker order nor a
    /// synchronous resize may stack on top of it.
    function testMarkObsoletoCancelaESemEmpilhar() public {
        _place(180_000 * USD, true);
        vm.prank(vaultAddr);
        vm.expectRevert(MockLazyPerpAdapter.PendingOrderExists.selector);
        adapter.placeMakerResize(180_000 * USD, true);
        vm.prank(vaultAddr);
        vm.expectRevert(MockLazyPerpAdapter.PendingOrderExists.selector);
        adapter.resizeShort(180_000 * USD);

        vm.warp(block.timestamp + 1 hours + 1);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.pendingOrder().orderId, 0);
        assertEq(adapter.shortNotionalUsd(), 90_000 * USD);
    }

    /// Dust delta is success-with-no-order, and only the vault may place.
    function testDustSemOrdemESoVault() public {
        assertEq(_place(90_005 * USD, true), 0);
        assertEq(adapter.pendingOrder().orderId, 0);
        vm.expectRevert(MockLazyPerpAdapter.OnlyVault.selector);
        adapter.placeMakerResize(180_000 * USD, true);
    }
}
