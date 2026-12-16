// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title Deviation crank through the maker ladder (Foundry)
/// @notice Pins checklist item 4's deviation wiring
///         (`docs/MAKER_EXECUTION.md` §2): `beginDeviationAdjustment`
///         places the delta resize on the ladder with the deviation
///         leash, the reference price moves only when
///         `finalizeDeviationAdjustment` reconciles the actual notional
///         within the drift band, an unfilled ladder is retried
///         permissionlessly, and neither the synchronous crank nor a
///         batch prices over a pending adjustment. Fixture mirrors
///         `AsyncBatchRelease.t.sol`: NAV US$ 90,000 / 900 DOWN at
///         US$ 100, reference BTC US$ 90,000; +6% (US$ 95,400) makes
///         NAV US$ 84,600 against a US$ 95,400 actual notional.
///         Run with: forge test
contract DeviationMakerLadderTest is Test {
    MockUSDC internal usdc;
    BTCDown internal down;
    MockOracle internal btcOracle;
    MockOracle internal usdcOracle;
    BTCDownVaultV2 internal vault;
    MockLazyPerpAdapter internal adapter;

    address internal alice = address(0xA11CE);
    uint256 internal constant USD = 1e18;
    uint256 internal constant PRICE = 1e8;
    uint256 internal constant USDC6 = 1e6;

    function setUp() public {
        usdc = new MockUSDC();
        down = new BTCDown();
        btcOracle = new MockOracle(90_000 * PRICE);
        usdcOracle = new MockOracle(1 * PRICE);
        vault = new BTCDownVaultV2(
            address(usdc), address(down), address(btcOracle), address(usdcOracle),
            1 hours, 0, 100 * USD, 1000, 100, 10 * USD, 500
        );
        adapter = new MockLazyPerpAdapter(address(vault), 10 * USD, 500);
        adapter.setCollateral(address(usdc));
        adapter.setCollateralOracle(address(usdcOracle));
        adapter.setMarkPrice(90_000 * PRICE);
        vault.setAdapter(address(adapter));
        down.setVault(address(vault));
        usdc.mint(alice, 1_000_000 * USDC6);
        vm.startPrank(alice);
        usdc.approve(address(vault), 90_000 * USDC6);
        vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(90_000 * PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
    }

    function _refreshPrices(uint256 btc) internal {
        btcOracle.setPrice(btc);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(btc);
    }

    /// +6% trigger: order rests, reference unmoved, sync crank and a
    /// second begin revert, finalize waits for the fill; after the 2h
    /// deviation leash escalates, finalize reconciles and only then
    /// does the reference move to the trigger price.
    function testDesvioAssincronoExemplo() public {
        _refreshPrices(95_400 * PRICE); // +6% > 5% band
        assertTrue(vault.deviationAdjustmentNeeded());
        vault.beginDeviationAdjustment();
        (bool active,, uint256 trigger, uint256 target,,) = vault.pendingDeviation();
        assertTrue(active);
        assertEq(trigger, 95_400 * PRICE);
        assertEq(target, 84_600 * USD);
        assertGt(adapter.pendingOrder().orderId, 0);
        assertEq(adapter.shortNotionalUsd(), 95_400 * USD); // pending != filled
        assertEq(vault.lastResizePriceUsd(), 90_000 * PRICE); // unmoved
        assertFalse(vault.deviationAdjustmentNeeded()); // resting: nothing due

        vm.expectRevert(BTCDownVaultV2.DeviationAdjustmentPending.selector);
        vault.beginDeviationAdjustment();
        vm.expectRevert(BTCDownVaultV2.DeviationAdjustmentPending.selector);
        vault.adjustForDeviation();
        vm.expectRevert(BTCDownVaultV2.PendingOrderExists.selector);
        vault.finalizeDeviationAdjustment();

        vm.warp(block.timestamp + 2 hours); // deviation escalation leash
        _refreshPrices(95_400 * PRICE);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.pendingOrder().orderId, 0);
        assertApproxEqAbs(adapter.shortNotionalUsd(), 84_600 * USD, 1e12);
        // Taker fee 4.5 bps on the US$ 10,800 delta = US$ 4.86.
        assertEq(adapter.pendingFeesUsd(), 4_860_000_000_000_000_000);
        assertTrue(vault.deviationAdjustmentNeeded()); // finalize due

        vault.finalizeDeviationAdjustment();
        (bool stillActive,,,,,) = vault.pendingDeviation();
        assertFalse(stillActive);
        assertEq(vault.lastResizePriceUsd(), 95_400 * PRICE);
        assertFalse(vault.deviationAdjustmentNeeded());
    }

    /// Escalation beyond the slippage cap fills nothing: finalize
    /// reverts on drift, the reference stays put, and the
    /// permissionless retry places a fresh ladder that fills.
    function testDesvioSemFillRetryFinaliza() public {
        adapter.setTakerSlippageBps(11); // above the 10 bps cap
        _refreshPrices(95_400 * PRICE);
        vault.beginDeviationAdjustment();
        vm.warp(block.timestamp + 2 hours);
        _refreshPrices(95_400 * PRICE);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.pendingOrder().orderId, 0);
        assertEq(adapter.shortNotionalUsd(), 95_400 * USD); // reported drift
        vm.expectRevert(BTCDownVaultV2.DriftTooHigh.selector);
        vault.finalizeDeviationAdjustment();
        assertEq(vault.lastResizePriceUsd(), 90_000 * PRICE);

        adapter.setTakerSlippageBps(0);
        vault.retryDeviationResize();
        assertGt(adapter.pendingOrder().orderId, 0);
        vm.warp(block.timestamp + 2 hours);
        _refreshPrices(95_400 * PRICE);
        assertTrue(adapter.advanceExecution());
        vault.finalizeDeviationAdjustment();
        assertApproxEqAbs(adapter.shortNotionalUsd(), 84_600 * USD, 1e12);
        assertEq(vault.lastResizePriceUsd(), 95_400 * PRICE);
    }

    /// Exactly +5% does not trigger (strict band, same as the sync
    /// crank); finalize/retry with nothing pending revert.
    function testDesvioNaoDisparadoEGuardas() public {
        vm.expectRevert(BTCDownVaultV2.NoDeviationAdjustmentPending.selector);
        vault.finalizeDeviationAdjustment();
        vm.expectRevert(BTCDownVaultV2.NoDeviationAdjustmentPending.selector);
        vault.retryDeviationResize();
        _refreshPrices(94_500 * PRICE); // exactly +5%
        assertFalse(vault.deviationAdjustmentNeeded());
        vm.expectRevert(BTCDownVaultV2.DeviationNotTriggered.selector);
        vault.beginDeviationAdjustment();
    }

    /// One owner of the resize: a batch cannot price over a pending
    /// deviation adjustment (even unfilled), and an emergency close
    /// cancels the ladder and clears the pending record instead of
    /// leaving it to finalize against a closed hedge.
    function testLoteEsperaDesvioEEmergenciaLimpa() public {
        _refreshPrices(95_400 * PRICE);
        vault.beginDeviationAdjustment();
        vm.warp(vault.epochEnd(1));
        _refreshPrices(95_400 * PRICE);
        vm.expectRevert(BTCDownVaultV2.DeviationAdjustmentPending.selector);
        vault.settleEpoch(1);
        vm.expectRevert(BTCDownVaultV2.DeviationAdjustmentPending.selector);
        vault.beginEpochSettlement(1);

        vault.emergencyClose(); // owner; cancels resting order
        (bool active,,,,,) = vault.pendingDeviation();
        assertFalse(active);
        assertEq(adapter.pendingOrder().orderId, 0);
        vm.expectRevert(BTCDownVaultV2.NoDeviationAdjustmentPending.selector);
        vault.finalizeDeviationAdjustment();
    }
}
