// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";
import "../contracts/mocks/MockWBTC.sol";
import "../contracts/mocks/MockExitSwap.sol";

/// @title End-to-end acceptance for the USDC / 1x / weekly-batch vault
/// @notice This is the emulated-venue acceptance run for the direction
///         approved on 2026-12-15. It deliberately walks several weekly
///         epochs instead of re-testing one mechanism at a time:
///         bootstrap, an async maker batch after BTC halves, an
///         intra-epoch deviation adjustment, settlement during a
///         stablecoin depeg, the depeg deposit pause, an opt-in BTC
///         exit, and a later epoch after repeg. The fixture enables a
///         50% insurance split and the proposed q < 0.98 deposit-pause
///         threshold explicitly; enabling them here adopts neither
///         parameter as a shipped default. No real venue, mainnet or
///         real money is involved.
contract AcceptanceV2Test is Test {
    MockUSDC internal usdc;
    MockWBTC internal wbtc;
    BTCDown internal down;
    MockOracle internal btcOracle;
    MockOracle internal usdcOracle;
    BTCDownVaultV2 internal vault;
    MockLazyPerpAdapter internal adapter;
    MockExitSwap internal swap;

    address internal alice = address(0xA11CE);
    address internal bob = address(0xB0B);
    address internal carol = address(0xCA401);

    uint256 internal constant USD = 1e18;
    uint256 internal constant PRICE = 1e8;
    uint256 internal constant USDC6 = 1e6;

    function setUp() public {
        usdc = new MockUSDC();
        wbtc = new MockWBTC();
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
            500 // 5% deviation band
        );
        adapter = new MockLazyPerpAdapter(address(vault), 10 * USD, 500);
        adapter.setCollateral(address(usdc));
        adapter.setMarkPrice(90_000 * PRICE);
        vault.setAdapter(address(adapter));
        down.setVault(address(vault));

        swap = new MockExitSwap(
            address(usdc), address(wbtc), address(btcOracle), address(usdcOracle)
        );
        swap.setImpactBps(100); // scenario-26 stress assumption
        wbtc.mint(address(swap), 10 * PRICE);
        vault.setExitSwap(address(swap), address(wbtc));

        // Explicit acceptance-fixture parameters, not adopted defaults.
        vault.setInsuranceSplitBps(5000);
        vault.setDepegPauseThresholdQ(98 * PRICE / 100);

        address[3] memory users = [alice, bob, carol];
        for (uint256 i = 0; i < users.length; i++) {
            usdc.mint(users[i], 1_000_000 * USDC6);
            vm.startPrank(users[i]);
            usdc.approve(address(vault), type(uint256).max);
            down.approve(address(vault), type(uint256).max);
            vm.stopPrank();
        }
    }

    function _refresh(uint256 btc, uint256 q) internal {
        btcOracle.setPrice(btc);
        usdcOracle.setPrice(q);
        adapter.setMarkPrice(btc);
    }

    function _assertReconciled() internal view {
        BTCDownVaultV2.GateState memory gate = vault.gateState();
        assertTrue(gate.accountingPass);
        assertTrue(gate.driftInBand);
        assertEq(gate.pendingOrderId, 0);
        // Within the vault's own 100 bps drift band; the depeg epoch
        // reads about 80 bps over because vault cash marks at q while
        // the emulated venue margin bucket is still par-denominated.
        assertApproxEqAbs(vault.effectiveLeverageBps(), 10_000, 100);
    }

    function _bootstrapTwoUsers() internal {
        vm.prank(alice);
        vault.queueDeposit(90_000 * USDC6);
        vm.prank(bob);
        vault.queueDeposit(10_000 * USDC6);
        assertEq(vault.navUsd(), 0); // escrow is not NAV
        assertEq(down.totalSupply(), 0);

        vm.warp(vault.epochEnd(0));
        _refresh(90_000 * PRICE, PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
        vm.prank(bob);
        vault.claim(0);

        assertEq(down.balanceOf(alice), 8991 * USD / 10);
        assertEq(down.balanceOf(bob), 999 * USD / 10);
        assertEq(vault.insuranceFundUsd(), 50 * USD);
        assertEq(vault.navUsd(), int256(99_950 * USD));
        assertApproxEqAbs(adapter.shortNotionalUsd(), 99_950 * USD, 1e12); // 1x
        _assertReconciled();
    }

    /// Four epochs, three users, every Phase 2 mechanism in sequence.
    /// The acceptance invariant at the end is conservation: no queued
    /// escrow, no unreserved claim, no minted DOWN stranded in the
    /// vault, supply exactly the users' balances, and the actual short
    /// reconciled to the 1x NAV target.
    function testAcceptanceMultiWeekLifecycle() public {
        _bootstrapTwoUsers();

        // Epoch 1: BTC halves. Carol enters and Alice partly exits in
        // the same weekly batch; the resize rests on the maker ladder
        // and claims stay locked until it reconciles.
        vm.prank(carol);
        vault.queueDeposit(15_000 * USDC6);
        vm.prank(alice);
        vault.queueRedemption(90 * USD);
        vm.warp(vault.epochEnd(1));
        _refresh(45_000 * PRICE, PRICE);
        assertApproxEqAbs(vault.downPriceUsd(), 150 * USD, USD / 2);
        vault.beginEpochSettlement(1);
        assertGt(adapter.pendingOrder().orderId, 0);
        vm.prank(carol);
        vm.expectRevert(BTCDownVaultV2.EpochNotSettled.selector);
        vault.claim(1);

        vm.warp(block.timestamp + 1 hours); // batch escalation leash
        _refresh(45_000 * PRICE, PRICE);
        assertTrue(adapter.advanceExecution());
        vault.finalizeEpochSettlement(1);

        uint256 aliceUsdcBefore = usdc.balanceOf(alice);
        vm.prank(carol);
        vault.claim(1);
        vm.prank(alice);
        vault.claim(1);
        assertApproxEqAbs(down.balanceOf(carol), 998 * USD / 10, USD / 10);
        assertApproxEqAbs(
            usdc.balanceOf(alice) - aliceUsdcBefore, 13_493 * USDC6, 2 * USDC6
        );
        assertApproxEqAbs(vault.insuranceFundUsd(), 64 * USD, USD);
        assertEq(vault.totalClaimablePayouts(), 0);
        assertEq(down.balanceOf(address(vault)), 0);
        _assertReconciled();

        // Epoch 2 queue, then BTC rises 6% intra-epoch. The deviation
        // ladder resizes only the hedge: queued flows, supply and the
        // epoch clock do not move.
        vm.prank(bob);
        vault.queueRedemption(50 * USD);
        vm.prank(carol);
        vault.queueDeposit(5_000 * USDC6);
        uint256 supplyBeforeDeviation = down.totalSupply();
        _refresh(47_700 * PRICE, PRICE);
        assertTrue(vault.deviationAdjustmentNeeded());
        vault.beginDeviationAdjustment();
        assertEq(vault.nextEpochToSettle(), 2);
        assertEq(vault.queuedRedemption(2, bob), 50 * USD);
        assertEq(vault.queuedDeposit(2, carol), 5_000 * USDC6);
        assertEq(down.totalSupply(), supplyBeforeDeviation);
        vm.warp(block.timestamp + 2 hours); // deviation escalation leash
        _refresh(47_700 * PRICE, PRICE);
        assertTrue(adapter.advanceExecution());
        vault.finalizeDeviationAdjustment();
        assertEq(vault.lastResizePriceUsd(), 47_700 * PRICE);
        _assertReconciled();

        // Epoch 2 settles during the scenario-25 depeg. Requests queued
        // before the depeg still settle; Bob takes the opt-in BTC exit
        // and bears its stated impact, Carol receives minted DOWN.
        vm.warp(vault.epochEnd(2));
        _refresh(47_700 * PRICE, 87 * PRICE / 100);
        vault.settleEpoch(2);
        uint256 bobQuote = vault.exitSwapQuote(2, bob);
        assertGt(bobQuote, 0);
        uint256 carolDownBefore = down.balanceOf(carol);
        vm.prank(bob);
        vault.claimInBtc(2, bobQuote);
        vm.prank(carol);
        vault.claim(2);
        assertEq(wbtc.balanceOf(bob), bobQuote);
        assertGt(down.balanceOf(carol), carolDownBefore);
        assertEq(vault.totalClaimablePayouts(), 0);
        assertEq(down.balanceOf(address(vault)), 0);
        _assertReconciled();

        // Epoch 3 starts depegged: new deposits pause under the fixture
        // threshold, while redemption queueing and cancellation remain
        // open. After repeg, a deposit queues and settles normally.
        vm.prank(alice);
        vault.queueRedemption(50 * USD);
        vm.prank(alice);
        vault.cancelRedemption(3);
        vm.prank(carol);
        vm.expectRevert(
            abi.encodeWithSelector(
                BTCDownVaultV2.DepegDepositPause.selector,
                87 * PRICE / 100,
                98 * PRICE / 100
            )
        );
        vault.queueDeposit(1_000 * USDC6);

        _refresh(47_700 * PRICE, PRICE);
        vm.prank(carol);
        vault.queueDeposit(1_000 * USDC6);
        vm.warp(vault.epochEnd(3));
        _refresh(47_700 * PRICE, PRICE);
        vault.settleEpoch(3);
        vm.prank(carol);
        vault.claim(3);

        assertEq(vault.nextEpochToSettle(), 4);
        assertEq(vault.totalQueuedDeposits(), 0);
        assertEq(vault.totalClaimablePayouts(), 0);
        assertEq(down.balanceOf(address(vault)), 0);
        assertEq(
            down.totalSupply(),
            down.balanceOf(alice) + down.balanceOf(bob) + down.balanceOf(carol)
        );
        assertGt(vault.insuranceFundUsd(), 64 * USD);
        _assertReconciled();
    }

    /// A settled claim is fixed by the batch snapshot. If q moves after
    /// pricing but before claiming, the depositor must still receive
    /// exactly the DOWN minted for the epoch and the redeemer exactly
    /// the collateral units reserved for the epoch; otherwise claims
    /// can exceed the mint/reserve (or strand value in the vault) and
    /// the reserve accounting can underflow. Claims also remain open
    /// when the q reading later goes stale.
    function testAcceptanceClaimsFixedAtSettlementQ() public {
        vm.prank(alice);
        vault.queueDeposit(90_000 * USDC6);
        vm.warp(vault.epochEnd(0));
        _refresh(90_000 * PRICE, PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);

        vm.prank(bob);
        vault.queueDeposit(15_000 * USDC6);
        vm.prank(alice);
        vault.queueRedemption(90 * USD);
        vm.warp(vault.epochEnd(1));
        _refresh(45_000 * PRICE, PRICE);
        vault.settleEpoch(1);

        uint256 mintedForBob = down.balanceOf(address(vault));
        uint256 reservedForAlice = vault.totalClaimablePayouts();
        uint256 quoteAtPar = vault.exitSwapQuote(1, alice);
        assertGt(mintedForBob, 0);
        assertGt(reservedForAlice, 0);
        assertGt(quoteAtPar, 0);

        // The collateral depegs after the batch price and claim amounts
        // were struck. The fixed payout is now worth less in BTC; it
        // must not gross up into units the vault never reserved.
        _refresh(45_000 * PRICE, 87 * PRICE / 100);
        assertApproxEqAbs(vault.exitSwapQuote(1, alice), quoteAtPar * 87 / 100, 2);

        // Even a stale q cannot trap an already-settled claim.
        vm.warp(block.timestamp + 1 hours + 1);
        uint256 aliceUsdcBefore = usdc.balanceOf(alice);
        vm.prank(bob);
        vault.claim(1);
        vm.prank(alice);
        vault.claim(1);
        assertEq(down.balanceOf(bob), mintedForBob);
        assertEq(usdc.balanceOf(alice) - aliceUsdcBefore, reservedForAlice);
        assertEq(vault.totalClaimablePayouts(), 0);
        assertEq(down.balanceOf(address(vault)), 0);
    }
}
