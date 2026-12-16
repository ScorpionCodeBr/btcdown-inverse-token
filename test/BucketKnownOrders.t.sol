// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @notice Bucket-sum and known-orders accounting checks
///         (RECONCILIATION_GATE §2) against the emulated venue: the
///         margin bucket the NAV consumes must agree with the venue's
///         independent collateral-balance read, and a resting order
///         must be the one this vault placed — an unknown order or a
///         bucket gap pauses pricing and release, never prices through.
///         Fixture: NAV US$ 90,000 bootstrap at BTC US$ 90,000.
contract BucketKnownOrdersTest is Test {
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
            1 hours, 10, 100 * USD, 1000, 100, 10 * USD, 500
        );
        adapter = new MockLazyPerpAdapter(address(vault), 10 * USD, 500);
        adapter.setCollateral(address(usdc));
        adapter.setCollateralOracle(address(usdcOracle));
        adapter.setMarkPrice(90_000 * PRICE);
        vault.setAdapter(address(adapter));
        down.setVault(address(vault));
        usdc.mint(alice, 1_000_000 * USDC6);
        usdc.mint(bob, 1_000_000 * USDC6);
        vm.prank(alice);
        usdc.approve(address(vault), type(uint256).max);
        vm.prank(bob);
        usdc.approve(address(vault), type(uint256).max);
    }

    function _refresh() internal {
        btcOracle.setPrice(90_000 * PRICE);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(90_000 * PRICE);
    }

    function _bootstrap() internal {
        vm.prank(alice);
        vault.queueDeposit(90_000 * USDC6);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(0);
    }

    /// A venue collateral read US$ 100 below the margin bucket (manual
    /// withdrawal / venue adjustment) blocks the next pricing with the
    /// specific error, reads as a failing gate verdict, and settlement
    /// recovers once the reads agree again.
    function testBucketGapBlocksPricingAndRecovers() public {
        _bootstrap();
        adapter.skewCollateralBucket(-int256(100 * USD));
        BTCDownVaultV2.GateState memory g = vault.gateState();
        assertFalse(g.accountingPass);
        assertEq(g.bucketDiffUsd, 100 * USD);
        assertEq(g.marginUsd - g.collateralBucketUsd, 100 * USD);

        vm.warp(block.timestamp + 7 days);
        _refresh();
        vm.expectRevert(
            abi.encodeWithSelector(
                BTCDownVaultV2.BucketSumMismatch.selector, g.marginUsd, g.collateralBucketUsd
            )
        );
        vault.settleEpoch(1);

        adapter.skewCollateralBucket(int256(100 * USD));
        vault.settleEpoch(1); // reads agree: pricing resumes
        assertEq(vault.nextEpochToSettle(), 2);
    }

    /// A gap inside the max(US$ 1, 1 bp of NAV) rounding tolerance
    /// (US$ 5 against a US$ 9 tolerance on the US$ 90,000 NAV) prices.
    function testBucketGapWithinTolerancePrices() public {
        _bootstrap();
        adapter.skewCollateralBucket(-int256(5 * USD));
        assertTrue(vault.gateState().accountingPass);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(1);
        assertEq(vault.nextEpochToSettle(), 2);
    }

    /// Venue-reported PnL diverging from size * (entry - mark) beyond
    /// the max(US$ 1, 1 bp of NAV) tolerance blocks pricing with
    /// AccountingMismatch — the NAV must never price through a PnL
    /// read the position itself contradicts. Inside the tolerance it
    /// prices; once the reads agree again settlement recovers.
    function testReportedPnlGapBlocksPricingAndRecovers() public {
        _bootstrap();
        adapter.skewReportedPnl(int256(5 * USD)); // within ~US$ 9 tolerance
        assertTrue(vault.gateState().accountingPass);

        adapter.skewReportedPnl(int256(95 * USD)); // US$ 100 total gap
        BTCDownVaultV2.GateState memory g = vault.gateState();
        assertFalse(g.accountingPass);
        assertEq(g.pnlReportedUsd - g.pnlImpliedUsd, int256(100 * USD));
        assertLt(g.pnlToleranceUsd, 100 * USD);
        assertEq(g.bucketDiffUsd, 0); // bucket reads still agree

        vm.warp(block.timestamp + 7 days);
        _refresh();
        vm.expectRevert(BTCDownVaultV2.AccountingMismatch.selector);
        vault.settleEpoch(1);

        adapter.skewReportedPnl(-int256(100 * USD));
        vault.settleEpoch(1); // reads agree: pricing resumes
        assertEq(vault.nextEpochToSettle(), 2);
    }

    /// Queued escrow is in neither bucket (§2): queueing a deposit
    /// moves neither margin nor the collateral read, and the gate
    /// still passes with the escrow sitting in the vault.
    function testQueuedEscrowOutsideBuckets() public {
        _bootstrap();
        uint256 marginBefore = adapter.marginUsd();
        vm.prank(bob);
        vault.queueDeposit(15_000 * USDC6);
        BTCDownVaultV2.GateState memory g = vault.gateState();
        assertEq(g.marginUsd, marginBefore);
        assertEq(g.bucketDiffUsd, 0);
        assertTrue(g.accountingPass);
    }

    /// An order the vault never placed is a mismatch, not pending:
    /// pricing reverts UnknownOrder with both ids, the view flags it,
    /// and dropping the order at the venue restores settlement.
    function testUnknownOrderBlocksPricingAndRecovers() public {
        _bootstrap();
        uint256 unknownId = adapter.injectUnknownOrder();
        BTCDownVaultV2.GateState memory g = vault.gateState();
        assertFalse(g.knownOrder);
        assertFalse(g.accountingPass);
        assertEq(g.pendingOrderId, unknownId);
        assertEq(g.expectedOrderId, 0);

        vm.warp(block.timestamp + 7 days);
        _refresh();
        vm.expectRevert(
            abi.encodeWithSelector(BTCDownVaultV2.UnknownOrder.selector, unknownId, uint256(0))
        );
        vault.settleEpoch(1);

        adapter.dropPendingOrder();
        vault.settleEpoch(1);
        assertEq(vault.nextEpochToSettle(), 2);
    }

    /// The vault's own resting maker order is known: the view says so
    /// (accounting still fails while it rests — pending is not
    /// filled), finalize waits with PendingOrderExists, and after the
    /// fill the expected id clears so no stale id can pass as known.
    function testOwnMakerOrderIsKnownAndClears() public {
        _bootstrap();
        vm.prank(bob);
        vault.queueDeposit(15_000 * USDC6);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.beginEpochSettlement(1);
        uint256 pendingId = adapter.pendingOrder().orderId;
        assertGt(pendingId, 0);
        assertEq(vault.expectedOrderId(), pendingId);
        BTCDownVaultV2.GateState memory g = vault.gateState();
        assertTrue(g.knownOrder);
        assertFalse(g.accountingPass); // resting order: not yet filled
        vm.expectRevert(BTCDownVaultV2.PendingOrderExists.selector);
        vault.finalizeEpochSettlement(1);

        adapter.setMakerFillBpsOnAdvance(10_000);
        adapter.advanceExecution();
        assertEq(adapter.pendingOrder().orderId, 0);
        vault.finalizeEpochSettlement(1);
        assertEq(vault.expectedOrderId(), 0);
        assertTrue(vault.gateState().knownOrder);
    }

    /// A bucket gap appearing while the ladder rests blocks release
    /// exactly as it blocks pricing (§2); release proceeds once the
    /// venue reads agree again.
    function testBucketGapBlocksAsyncRelease() public {
        _bootstrap();
        vm.prank(bob);
        vault.queueDeposit(15_000 * USDC6);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.beginEpochSettlement(1);
        adapter.setMakerFillBpsOnAdvance(10_000);
        adapter.advanceExecution();

        adapter.skewCollateralBucket(-int256(100 * USD));
        vm.expectRevert(
            abi.encodeWithSelector(
                BTCDownVaultV2.BucketSumMismatch.selector,
                adapter.marginUsd(),
                adapter.collateralBucketUsd()
            )
        );
        vault.finalizeEpochSettlement(1);

        adapter.skewCollateralBucket(int256(100 * USD));
        vault.finalizeEpochSettlement(1);
        assertEq(vault.nextEpochToSettle(), 2);
    }
}
