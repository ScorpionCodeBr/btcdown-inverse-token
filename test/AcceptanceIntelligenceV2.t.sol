// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title Multi-week acceptance with the opt-in intelligence enabled
/// @notice Walks the shipped opt-in state machine (`docs/INTELLIGENCE.md`)
///         through seven weekly epochs against the emulated venue, with
///         real user flows between batches — the mechanisms were pinned
///         one at a time in `test/IntelligenceV2.t.sol`; this run pins
///         that they compose: take-profit steps on a gradual fall, the
///         weekly batch resizing to the cut exposure instead of
///         restoring 1x, funding of both signs in the NAV, the reversal
///         stop banking the fall profit through a V, a deposit settling
///         while exposure is zero without reopening the short, quiet
///         sideways cranks, and the 4-week time re-entry at a batch.
///         The thresholds are the simulation's `combined_persistent`
///         candidate supplied explicitly by the owner in this fixture;
///         enabling them here adopts nothing — the vault ships disabled
///         with no default thresholds, and pure weekly -1x stays the
///         default promise. No real venue, mainnet or real money.
contract AcceptanceIntelligenceV2Test is Test {
    MockUSDC internal usdc;
    BTCDown internal down;
    MockOracle internal btcOracle;
    MockOracle internal usdcOracle;
    BTCDownVaultV2 internal vault;
    MockLazyPerpAdapter internal adapter;

    address internal alice = address(0xA11CE);
    address internal bob = address(0xB0B);
    address internal carol = address(0xCA401);

    uint256 internal constant USD = 1e18;
    uint256 internal constant PRICE = 1e8;
    uint256 internal constant USDC6 = 1e6;

    function setUp() public {
        usdc = new MockUSDC();
        down = new BTCDown();
        btcOracle = new MockOracle(90_000 * PRICE);
        usdcOracle = new MockOracle(1 * PRICE);
        vault = new BTCDownVaultV2(
            address(usdc),
            address(down),
            address(btcOracle),
            address(usdcOracle),
            1 hours, // cutoff
            10, // 0.10% mint/redemption fee
            100 * USD, // initial DOWN price
            1000, // 10% cash buffer
            100, // 100 bps drift band
            10 * USD, // dust
            500 // 5% deviation band (shipped; 10% proposal not adopted)
        );
        adapter = new MockLazyPerpAdapter(address(vault), 10 * USD, 500);
        adapter.setCollateral(address(usdc));
        adapter.setCollateralOracle(address(usdcOracle));
        adapter.setMarkPrice(90_000 * PRICE);
        vault.setAdapter(address(adapter));
        down.setVault(address(vault));

        address[3] memory users = [alice, bob, carol];
        for (uint256 i = 0; i < users.length; i++) {
            usdc.mint(users[i], 1_000_000 * USDC6);
            vm.startPrank(users[i]);
            usdc.approve(address(vault), type(uint256).max);
            down.approve(address(vault), type(uint256).max);
            vm.stopPrank();
        }
    }

    function _refresh(uint256 btc) internal {
        btcOracle.setPrice(btc);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(btc);
    }

    /// The simulation's `combined` candidate, owner-supplied.
    function _params() internal pure returns (BTCDownVaultV2.IntelligenceParams memory) {
        return BTCDownVaultV2.IntelligenceParams({
            tp1FallBps: 1000,
            tp1ExposureBps: 7500,
            tp2FallBps: 2000,
            tp2ExposureBps: 5000,
            tp3FallBps: 3000,
            tp3ExposureBps: 2500,
            adverse1RiseBps: 1000,
            adverse1ExposureBps: 5000,
            adverse2RiseBps: 2000,
            adverse2ExposureBps: 0,
            reversalMinFallBps: 1000,
            reversal1ReboundBps: 750,
            reversal1ExposureBps: 5000,
            reversal2ReboundBps: 1500,
            reversal2ExposureBps: 0,
            reentryDropBps: 200,
            reentryWeeks: 4
        });
    }

    function _assertReconciledToExposure() internal view {
        BTCDownVaultV2.GateState memory gate = vault.gateState();
        assertTrue(gate.accountingPass);
        assertTrue(gate.driftInBand);
        assertEq(gate.pendingOrderId, 0);
        // Within US$ 10 of target: pending maker fees move the NAV a
        // few dollars between pricing the resize and reconciling it,
        // far inside the vault's own 100 bps drift band.
        assertApproxEqAbs(
            adapter.shortNotionalUsd(), vault.targetShortNotionalUsd(), 10 * USD
        );
        assertApproxEqAbs(
            vault.effectiveLeverageBps(), vault.exposureBps(), 100
        );
    }

    function testAcceptanceIntelligenceMultiWeekLifecycle() public {
        // Epoch 0 bootstrap, intelligence still off: pure weekly -1x.
        vm.prank(alice);
        vault.queueDeposit(90_000 * USDC6);
        vm.prank(bob);
        vault.queueDeposit(10_000 * USDC6);
        vm.warp(vault.epochEnd(0));
        _refresh(90_000 * PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
        vm.prank(bob);
        vault.claim(0);
        assertFalse(vault.intelligenceEnabled());
        assertApproxEqAbs(adapter.shortNotionalUsd(), uint256(vault.navUsd()), USD);
        uint256 startDownPrice = vault.downPriceUsd();

        // Owner enables the opt-in mode with explicit thresholds.
        vault.enableIntelligence(_params());
        assertEq(vault.exposureBps(), 10_000);

        // Week 1: BTC -10%. Carol queues in, Alice queues partly out,
        // then the async intelligence crank rests the take-profit
        // resize on the maker ladder; the hedge catches up at finalize.
        vm.prank(carol);
        vault.queueDeposit(15_000 * USDC6);
        vm.prank(alice);
        vault.queueRedemption(90 * USD);
        _refresh(81_000 * PRICE);
        vault.beginIntelligenceAdjustment();
        assertEq(vault.exposureBps(), 7500);
        assertGt(adapter.pendingOrder().orderId, 0);
        vm.warp(block.timestamp + 2 hours); // deviation escalation leash
        _refresh(81_000 * PRICE);
        assertTrue(adapter.advanceExecution());
        vault.finalizeIntelligenceAdjustment();
        _assertReconciledToExposure();

        // Epoch 1 batch (async maker): settles the queued flows and
        // resizes to the cut 0.75 exposure — it does not restore 1x.
        vm.warp(vault.epochEnd(1));
        _refresh(81_000 * PRICE);
        vault.beginEpochSettlement(1);
        vm.warp(block.timestamp + 1 hours); // batch escalation leash
        _refresh(81_000 * PRICE);
        assertTrue(adapter.advanceExecution());
        vault.finalizeEpochSettlement(1);
        vm.prank(carol);
        vault.claim(1);
        uint256 aliceUsdcBefore = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertGt(usdc.balanceOf(alice), aliceUsdcBefore);
        assertGt(down.balanceOf(carol), 0);
        assertEq(vault.exposureBps(), 7500);
        assertEq(vault.totalClaimablePayouts(), 0);
        assertEq(down.balanceOf(address(vault)), 0);
        _assertReconciledToExposure();

        // Week 2: BTC -20% from the peak. Funding received by the
        // short enters the NAV; the sync crank cuts to 0.50.
        adapter.accrueFunding(int256(200 * USD));
        int256 navBeforeFundingCredit = vault.navUsd();
        adapter.creditFunding(); // bucket move only
        assertEq(vault.navUsd(), navBeforeFundingCredit);
        _refresh(72_000 * PRICE);
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 5000);
        _assertReconciledToExposure();
        int256 navAtTrough = vault.navUsd();

        // Epoch 2: Bob redeems at the trough price; exposure holds.
        vm.prank(bob);
        vault.queueRedemption(50 * USD);
        vm.warp(vault.epochEnd(2));
        _refresh(72_000 * PRICE);
        vault.settleEpoch(2);
        vm.prank(bob);
        vault.claim(2);
        assertEq(vault.exposureBps(), 5000);
        assertEq(vault.totalClaimablePayouts(), 0);
        _assertReconciledToExposure();

        // Week 3: V reversal, +15% off the trough. Funding now costs
        // the short; the reversal stop zeroes exposure and banks the
        // fall profit — DOWN is worth more than at the start even
        // though BTC has recovered most of the fall.
        adapter.accrueFunding(-int256(100 * USD));
        _refresh(82_800 * PRICE);
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 0);
        assertEq(adapter.shortNotionalUsd(), 0);
        assertGt(vault.downPriceUsd(), startDownPrice);
        assertLt(vault.navUsd(), navAtTrough); // rebound gave some back

        // Epoch 3: Carol deposits while exposure is zero. The batch
        // prices her in at the banked NAV and does not reopen a short.
        vm.prank(carol);
        vault.queueDeposit(5_000 * USDC6);
        vm.warp(vault.epochEnd(3));
        _refresh(82_800 * PRICE);
        vault.settleEpoch(3);
        vm.prank(carol);
        vault.claim(3);
        assertEq(vault.exposureBps(), 0);
        assertEq(adapter.shortNotionalUsd(), 0);
        _assertReconciledToExposure();

        // Sideways: +-5% cranks move anchors, trade nothing.
        _refresh(86_940 * PRICE);
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 0);
        assertEq(adapter.shortSizeBtc(), 0);
        _refresh(78_660 * PRICE);
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 0);
        assertEq(adapter.shortSizeBtc(), 0);

        // Epochs 4-5: still inside the 4-week re-entry window.
        for (uint256 epoch = 4; epoch <= 5; epoch++) {
            vm.warp(vault.epochEnd(epoch));
            _refresh(82_800 * PRICE);
            vault.settleEpoch(epoch);
            assertEq(vault.exposureBps(), 0);
            assertEq(adapter.shortNotionalUsd(), 0);
        }

        // Epoch 6: exactly 4 weeks after the reversal cut (struck at
        // the epoch-2 batch instant), the batch starts a fresh cycle
        // at 1x from the current price.
        vm.warp(vault.epochEnd(6));
        _refresh(82_800 * PRICE);
        vault.settleEpoch(6);
        assertEq(vault.exposureBps(), 10_000);
        assertEq(vault.cycleEntryPriceUsd(), 82_800 * PRICE);
        _assertReconciledToExposure();

        // Conservation at the end of the walk.
        assertEq(vault.nextEpochToSettle(), 7);
        assertEq(vault.totalQueuedDeposits(), 0);
        assertEq(vault.totalClaimablePayouts(), 0);
        assertEq(down.balanceOf(address(vault)), 0);
        assertEq(
            down.totalSupply(),
            down.balanceOf(alice) + down.balanceOf(bob) + down.balanceOf(carol)
        );
        assertGt(vault.downPriceUsd(), startDownPrice);
    }
}
