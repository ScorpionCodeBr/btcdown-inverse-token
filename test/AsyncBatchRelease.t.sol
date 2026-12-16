// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title Async two-phase batch release tests (Foundry)
/// @notice Pins checklist item 4's wiring of the maker ladder into the
///         vault (`docs/MAKER_EXECUTION.md`, `docs/WEEKLY_BATCH.md` §2
///         step 5): phase 1 strikes the batch price and places the maker
///         resize, claims stay locked while the order rests, phase 2
///         releases only once the actual notional reconciles within the
///         drift band. An unfilled ladder is retried permissionlessly; a
///         priced batch past the grace restates like a synchronous one.
///         Fixture mirrors `BTCDownVaultV2.t.sol`: NAV US$ 90,000 /
///         900 DOWN at US$ 100, epoch 1 is the worked example (BTC halves,
///         US$ 15,000 deposits + 90 DOWN redemptions, target US$ 136,500).
///         Run with: forge test
contract AsyncBatchReleaseTest is Test {
    MockUSDC internal usdc;
    BTCDown internal down;
    MockOracle internal btcOracle;
    MockOracle internal usdcOracle;
    BTCDownVaultV2 internal vault;
    MockLazyPerpAdapter internal adapter;

    address internal alice = address(0xA11CE);
    address internal bob = address(0xB0B);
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
        usdc.mint(bob, 1_000_000 * USDC6);
    }

    function _refreshPrices(uint256 btc) internal {
        btcOracle.setPrice(btc);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(btc);
    }

    function _bootstrap() internal {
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

    /// Epoch 1 of the worked example, priced async at BTC US$ 45,000:
    /// price US$ 150 struck, flows applied, maker order resting for the
    /// +US$ 91,500 delta toward the US$ 136,500 target.
    function _beginWorkedExample() internal {
        _bootstrap();
        vm.startPrank(bob);
        usdc.approve(address(vault), 15_000 * USDC6);
        vault.queueDeposit(15_000 * USDC6);
        vm.stopPrank();
        vm.startPrank(alice);
        down.approve(address(vault), 90 * USD);
        vault.queueRedemption(90 * USD);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(45_000 * PRICE);
        vault.beginEpochSettlement(1);
    }

    /// Phase 1 locks everything: no claims, no re-pricing, no synchronous
    /// settlement over the priced batch, no deviation crank, and the next
    /// epoch does not advance. After the ladder escalates and fills,
    /// phase 2 releases at the struck price.
    function testReleaseAssincronoExemploDaSpec() public {
        _beginWorkedExample();
        (bool priced,, , , uint256 target,) = vault.pendingBatch(1);
        assertTrue(priced);
        assertEq(target, 136_500 * USD);
        assertGt(adapter.pendingOrder().orderId, 0);
        assertEq(adapter.shortNotionalUsd(), 45_000 * USD); // pending != filled
        assertEq(vault.nextEpochToSettle(), 1);
        assertFalse(vault.deviationAdjustmentNeeded());

        vm.prank(bob);
        vm.expectRevert(BTCDownVaultV2.EpochNotSettled.selector);
        vault.claim(1);
        vm.expectRevert(BTCDownVaultV2.EpochAlreadyPriced.selector);
        vault.beginEpochSettlement(1);
        vm.expectRevert(BTCDownVaultV2.EpochAlreadyPriced.selector);
        vault.settleEpoch(1);
        vm.expectRevert(BTCDownVaultV2.PendingOrderExists.selector);
        vault.finalizeEpochSettlement(1);
        vm.expectRevert(BTCDownVaultV2.BatchReleasePending.selector);
        vault.adjustForDeviation();

        // Batch leash expires: escalation fills the delta as taker,
        // 4.5 bps on US$ 91,500 = US$ 41.175 into the pending-fees bucket.
        vm.warp(block.timestamp + 1 hours);
        _refreshPrices(45_000 * PRICE);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.pendingOrder().orderId, 0);
        assertApproxEqAbs(adapter.shortNotionalUsd(), 136_500 * USD, 1e12);
        assertEq(adapter.pendingFeesUsd(), 41_175_000_000_000_000_000);

        vault.finalizeEpochSettlement(1);
        assertEq(vault.nextEpochToSettle(), 2);
        (bool stillPriced,,,,,) = vault.pendingBatch(1);
        assertFalse(stillPriced);
        vm.prank(bob);
        vault.claim(1);
        assertEq(down.balanceOf(bob), 100 * USD); // 15,000 / 150, struck price
        uint256 aliceBefore = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertEq(usdc.balanceOf(alice) - aliceBefore, 13_500 * USDC6); // 90 * 150
        // NAV is the post-flow US$ 136,500 minus the taker fee bucket.
        assertApproxEqAbs(vault.navUsd(), int256(136_500 * USD) - int256(41_175_000_000_000_000_000), 1e12);
    }

    /// Escalation beyond the slippage cap fills nothing: release reverts
    /// on drift, and the permissionless retry places a fresh ladder that
    /// fills and releases.
    function testEscalacaoSemFillRetryLibera() public {
        adapter.setTakerSlippageBps(11); // above the 10 bps cap
        _beginWorkedExample();
        vm.warp(block.timestamp + 1 hours);
        _refreshPrices(45_000 * PRICE);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.pendingOrder().orderId, 0);
        assertEq(adapter.shortNotionalUsd(), 45_000 * USD); // reported drift
        vm.expectRevert(BTCDownVaultV2.DriftTooHigh.selector);
        vault.finalizeEpochSettlement(1);

        adapter.setTakerSlippageBps(0);
        vault.retryEpochResize(1);
        assertGt(adapter.pendingOrder().orderId, 0);
        vm.warp(block.timestamp + 1 hours);
        _refreshPrices(45_000 * PRICE);
        assertTrue(adapter.advanceExecution());
        vault.finalizeEpochSettlement(1);
        vm.prank(bob);
        vault.claim(1);
        assertEq(down.balanceOf(bob), 100 * USD);
    }

    /// A priced batch whose ladder never fills restates past the 24h
    /// grace at the struck price, deposits paused, and the repair crank
    /// clears the pause once the hedge is back in band.
    function testRestatementDeLotePrecificado() public {
        adapter.setTakerSlippageBps(11);
        _beginWorkedExample();
        vm.warp(block.timestamp + 1 hours);
        _refreshPrices(45_000 * PRICE);
        assertTrue(adapter.advanceExecution()); // cancelled, unfilled

        vm.expectRevert(BTCDownVaultV2.RestatementTooEarly.selector);
        vault.restateEpoch(1);
        vm.warp(vault.epochEnd(1) + 24 hours);
        _refreshPrices(45_000 * PRICE);
        vault.restateEpoch(1);

        (,, bool settled,, bool restated,,,) = vault.epochs(1);
        assertTrue(settled);
        assertTrue(restated);
        assertTrue(vault.depositsPaused());
        vm.prank(bob);
        vault.claim(1);
        assertEq(down.balanceOf(bob), 100 * USD); // struck price, unchanged

        adapter.setTakerSlippageBps(0);
        assertTrue(vault.deviationAdjustmentNeeded()); // repair crank due
        vault.adjustForDeviation();
        assertFalse(vault.depositsPaused());
        assertApproxEqAbs(adapter.shortNotionalUsd(), 136_500 * USD, 1e12);
    }

    /// A dust delta needs no order: phase 1 releases in the same
    /// transaction. Finalizing or retrying an unpriced epoch reverts.
    function testBeginDustLiberaNaHora() public {
        _bootstrap();
        vm.expectRevert(BTCDownVaultV2.EpochNotPriced.selector);
        vault.finalizeEpochSettlement(1);
        vm.expectRevert(BTCDownVaultV2.EpochNotPriced.selector);
        vault.retryEpochResize(1);

        vm.warp(block.timestamp + 7 days);
        _refreshPrices(90_000 * PRICE); // flat: target == actual
        vault.beginEpochSettlement(1);
        assertEq(adapter.pendingOrder().orderId, 0);
        assertEq(vault.nextEpochToSettle(), 2);
        (,, bool settled,,,,,) = vault.epochs(1);
        assertTrue(settled);
    }

    /// Struck payout senior to release: alice redeems half the supply,
    /// phase 1 strikes a US$ 45,000 payout at flat BTC, then BTC jumps
    /// to US$ 150,000 before the ladder fills. Total vault value
    /// (US$ 30,000) no longer covers the struck payout, so phase 2
    /// must refuse to release claims it cannot pay
    /// (`InsufficientLiquidity`) and roll back whole — batch stays
    /// priced, payout stays reserved, no claim opens. When BTC
    /// returns to US$ 90,000 the same batch restates past the grace
    /// and alice claims the full struck US$ 45,000.
    function testPayoutTravadoSemLiquidezNaoLiberaERecupera() public {
        _bootstrap();
        vm.startPrank(alice);
        down.approve(address(vault), 450 * USD);
        vault.queueRedemption(450 * USD);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(90_000 * PRICE);
        vault.beginEpochSettlement(1);
        assertEq(vault.totalClaimablePayouts(), 45_000 * USDC6);
        assertGt(adapter.pendingOrder().orderId, 0);

        // Adverse move while the resize rests; escalation fills the
        // reduction at the new mark, realizing most of the loss.
        vm.warp(block.timestamp + 1 hours);
        _refreshPrices(150_000 * PRICE);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.pendingOrder().orderId, 0);
        assertApproxEqAbs(adapter.shortNotionalUsd(), 45_000 * USD, 1e12);
        // NAV is the US$ 15,000 shortfall plus the escalation taker fee.
        assertApproxEqAbs(vault.navUsd(), -int256(15_000 * USD), 50 * USD);

        vm.expectRevert(BTCDownVaultV2.InsufficientLiquidity.selector);
        vault.finalizeEpochSettlement(1);
        // Whole release rolled back: nothing claimable, payout still
        // reserved, cash untouched, batch still priced.
        (bool priced,,,,,) = vault.pendingBatch(1);
        assertTrue(priced);
        assertEq(vault.nextEpochToSettle(), 1);
        assertEq(vault.totalClaimablePayouts(), 45_000 * USDC6);
        assertEq(usdc.balanceOf(address(vault)), 9_000 * USDC6);
        vm.prank(alice);
        vm.expectRevert(BTCDownVaultV2.EpochNotSettled.selector);
        vault.claim(1);

        // Price returns; past the grace the batch restates at the
        // struck price and the payout is funded from margin.
        vm.warp(vault.epochEnd(1) + 24 hours);
        _refreshPrices(90_000 * PRICE);
        vault.restateEpoch(1);
        assertEq(vault.nextEpochToSettle(), 2);
        uint256 aliceBefore = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertEq(usdc.balanceOf(alice) - aliceBefore, 45_000 * USDC6);
        assertEq(vault.totalClaimablePayouts(), 0);
    }
}
