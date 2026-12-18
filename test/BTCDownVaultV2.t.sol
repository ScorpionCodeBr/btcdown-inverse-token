// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/interfaces/IOracle.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title BTCDownVaultV2 tests (Foundry)
/// @notice Pins the Phase 2 accounting (`docs/REDESIGN_USDC_1X.md`) and
///         weekly batch (`docs/WEEKLY_BATCH.md`) against their worked
///         examples: NAV US$ 90,000 / 900 DOWN at US$ 100, BTC halving to
///         US$ 45,000 gives NAV US$ 135,000 / DOWN US$ 150, and the batch
///         with US$ 15,000 deposits + 90 DOWN redemptions nets to supply
///         910, NAV US$ 136,500, resize delta +US$ 91,500. Fees are 0 in
///         the fixture so the spec numbers hold exactly; the fee path has
///         its own test. Run with: forge test
contract BTCDownVaultV2Test is Test {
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
        usdcOracle = new MockOracle(1 * PRICE); // q = US$ 1
        vault = new BTCDownVaultV2(
            address(usdc),
            address(down),
            address(btcOracle),
            address(usdcOracle),
            1 hours, // cutoff
            0, // feeBps: spec worked example is fee-free
            100 * USD, // initial DOWN price
            1000, // cash buffer 10% of NAV
            100, // drift band 100 bps
            10 * USD, // dust
            500 // deviation band 5% (WEEKLY_BATCH §3 starting parameter)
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

    /// @dev Epoch 0 bootstrap: alice deposits US$ 90,000, settles at the
    ///      initial US$ 100 price, claims 900 DOWN; the short opens at the
    ///      1x target and 90% of the cash posts as margin.
    function _bootstrap() internal {
        vm.startPrank(alice);
        usdc.approve(address(vault), 90_000 * USDC6);
        vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        // Queued escrow is not NAV and nothing has minted yet.
        assertEq(vault.navUsd(), 0);
        assertEq(down.totalSupply(), 0);
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(90_000 * PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
        assertEq(down.balanceOf(alice), 900 * USD);
        assertEq(vault.navUsd(), int256(90_000 * USD));
        assertEq(vault.downPriceUsd(), 100 * USD);
        assertEq(adapter.shortNotionalUsd(), 90_000 * USD);
        assertEq(adapter.marginUsd(), 81_000 * USD);
        assertEq(usdc.balanceOf(address(vault)), 9_000 * USDC6);
        assertTrue(vault.hedgeActive());
        assertEq(vault.lastResizePriceUsd(), 90_000 * PRICE);
        assertFalse(vault.deviationAdjustmentNeeded());
    }

    function testBootstrapEpoch0() public {
        _bootstrap();
    }

    /// WEEKLY_BATCH §2 worked example, end to end.
    function testLoteSemanalExemploDaSpec() public {
        _bootstrap();
        // Epoch 1: bob deposits US$ 15,000, alice redeems 90 DOWN.
        vm.startPrank(bob);
        usdc.approve(address(vault), 15_000 * USDC6);
        vault.queueDeposit(15_000 * USDC6);
        vm.stopPrank();
        vm.startPrank(alice);
        down.approve(address(vault), 90 * USD);
        vault.queueRedemption(90 * USD);
        vm.stopPrank();
        // Escrow segregation: queued USDC is not NAV, queued DOWN is supply.
        assertEq(vault.navUsd(), int256(90_000 * USD));
        assertEq(down.totalSupply(), 900 * USD);

        // BTC halves during the week; settle at the snapshot.
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(45_000 * PRICE);
        assertEq(vault.navUsd(), int256(135_000 * USD));
        assertEq(vault.downPriceUsd(), 150 * USD);
        vault.settleEpoch(1);

        assertEq(down.totalSupply(), 910 * USD);
        // Resize size/entry rounding leaves sub-microdollar dust in NAV.
        assertApproxEqAbs(vault.navUsd(), int256(136_500 * USD), 1e12);
        assertApproxEqAbs(vault.downPriceUsd(), 150 * USD, 1e12);
        assertApproxEqAbs(adapter.shortNotionalUsd(), 136_500 * USD, 1e12); // delta +91,500
        assertEq(vault.notionalDriftBps(), 0);

        vm.prank(bob);
        vault.claim(1);
        assertEq(down.balanceOf(bob), 100 * USD); // 15,000 / 150
        uint256 aliceBefore = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertEq(usdc.balanceOf(alice) - aliceBefore, 13_500 * USDC6); // 90 * 150
        // Cash buffer restored to 10% of NAV from margin.
        assertApproxEqAbs(usdc.balanceOf(address(vault)), 13_650 * USDC6, 2);
    }

    /// BTC rises 50%: NAV US$ 45,000, DOWN US$ 50 (REDESIGN §3), and a net
    /// redemption beyond vault cash draws on available margin (LAZY §4).
    function testAlta50EResgateLiquidoViaMargem() public {
        _bootstrap();
        vm.startPrank(alice);
        down.approve(address(vault), 450 * USD);
        vault.queueRedemption(450 * USD);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(135_000 * PRICE);
        assertEq(vault.navUsd(), int256(45_000 * USD));
        assertEq(vault.downPriceUsd(), 50 * USD);
        vault.settleEpoch(1); // payout 450*50 = 22,500 > 9,000 cash
        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertEq(usdc.balanceOf(alice) - before, 22_500 * USDC6);
        assertEq(down.totalSupply(), 450 * USD);
        assertApproxEqAbs(vault.navUsd(), int256(22_500 * USD), 1e12); // resize dust
        assertApproxEqAbs(adapter.shortNotionalUsd(), 22_500 * USD, 1e12);
    }


    /// Deviation trigger (WEEKLY_BATCH §3): exactly +5% is not enough;
    /// +6% lets anyone resize only the delta back to the 1x target
    /// intra-epoch, without settling queued flows or moving the epoch.
    /// NAV 90,000 -> 84,600, actual notional 95,400 -> target 84,600.
    function testDesvioIntraEpochNaoLiquidaFila() public {
        _bootstrap();
        // Queue both flow types in epoch 1; the crank must not touch them.
        vm.startPrank(bob);
        usdc.approve(address(vault), 15_000 * USDC6);
        vault.queueDeposit(15_000 * USDC6);
        vm.stopPrank();
        vm.startPrank(alice);
        down.approve(address(vault), 90 * USD);
        vault.queueRedemption(90 * USD);
        vm.stopPrank();

        _refreshPrices(94_500 * PRICE); // exactly +5%: strict band, not due
        assertFalse(vault.deviationAdjustmentNeeded());
        vm.expectRevert(BTCDownVaultV2.DeviationNotTriggered.selector);
        vault.adjustForDeviation();

        _refreshPrices(95_400 * PRICE); // +6%
        assertTrue(vault.deviationAdjustmentNeeded());
        assertEq(vault.navUsd(), int256(84_600 * USD)); // escrow excluded
        assertEq(adapter.shortNotionalUsd(), 95_400 * USD);
        uint256 epochBefore = vault.currentEpoch();
        vm.prank(bob); // permissionless crank, caller receives no value
        vault.adjustForDeviation();

        assertApproxEqAbs(adapter.shortNotionalUsd(), 84_600 * USD, 1e12);
        assertApproxEqAbs(vault.navUsd(), int256(84_600 * USD), 1e12);
        assertEq(vault.notionalDriftBps(), 0);
        assertEq(vault.lastResizePriceUsd(), 95_400 * PRICE);
        assertFalse(vault.deviationAdjustmentNeeded());
        // Queue, supply and epoch clock untouched.
        assertEq(vault.currentEpoch(), epochBefore);
        assertEq(vault.nextEpochToSettle(), 1);
        assertEq(vault.queuedDeposit(1, bob), 15_000 * USDC6);
        assertEq(vault.queuedRedemption(1, alice), 90 * USD);
        assertEq(down.totalSupply(), 900 * USD);
        // Immediate second crank: reference moved, band not crossed again.
        vm.expectRevert(BTCDownVaultV2.DeviationNotTriggered.selector);
        vault.adjustForDeviation();
    }

    /// Deviation on the way down increases the short to the grown NAV:
    /// BTC -6% => NAV 95,400, actual 84,600, delta +10,800.
    function testDesvioParaBaixoAumentaShort() public {
        _bootstrap();
        _refreshPrices(84_600 * PRICE);
        assertTrue(vault.deviationAdjustmentNeeded());
        vault.adjustForDeviation();
        assertApproxEqAbs(adapter.shortNotionalUsd(), 95_400 * USD, 1e12);
        assertApproxEqAbs(vault.navUsd(), int256(95_400 * USD), 1e12);
        assertEq(vault.lastResizePriceUsd(), 84_600 * PRICE);
    }

    /// Stale prices read as not due and the crank reverts through the
    /// accounting gate; an emergency-closed hedge is never reopened by
    /// the permissionless crank.
    function testDesvioObsoletoEEmergenciaNaoReabre() public {
        _bootstrap();
        _refreshPrices(95_400 * PRICE);
        vm.warp(block.timestamp + 2 hours); // prices now stale
        assertFalse(vault.deviationAdjustmentNeeded());
        vm.expectRevert(BTCDownVaultV2.StalePrice.selector);
        vault.adjustForDeviation();
        assertEq(vault.lastResizePriceUsd(), 90_000 * PRICE); // retry keeps reference

        _refreshPrices(95_400 * PRICE);
        vault.emergencyClose();
        assertFalse(vault.hedgeActive());
        assertEq(adapter.shortNotionalUsd(), 0);
        assertFalse(vault.deviationAdjustmentNeeded());
        vm.expectRevert(BTCDownVaultV2.HedgeInactive.selector);
        vault.adjustForDeviation();
        assertEq(adapter.shortNotionalUsd(), 0);
    }

    /// A2 (AI re-verification): an emergency close survives the weekly
    /// settlement — a permissionless settle of an empty epoch prices at
    /// the unhedged NAV and targets a zero short; only the owner's
    /// resumeHedge lets the next settlement reopen.
    function testEmergenciaSobreviveAoSettleSemanal() public {
        _bootstrap();
        vault.emergencyClose();
        assertTrue(vault.emergencyClosed());
        assertEq(adapter.shortNotionalUsd(), 0);
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(90_000 * PRICE);
        vm.prank(bob); // permissionless crank
        vault.settleEpoch(1);
        assertEq(adapter.shortNotionalUsd(), 0, "settle must not reopen");
        assertFalse(vault.hedgeActive());
        assertTrue(vault.emergencyClosed());
        // Only the owner resumes; the next settlement reopens at target.
        vm.prank(bob);
        vm.expectRevert();
        vault.resumeHedge();
        vault.resumeHedge();
        assertFalse(vault.emergencyClosed());
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(90_000 * PRICE);
        vault.settleEpoch(2);
        assertEq(adapter.shortNotionalUsd(), 90_000 * USD);
        assertTrue(vault.hedgeActive());
    }

    /// Cutoff: a request inside the last hour rolls to the next epoch and
    /// cancellation after the cutoff reverts.
    function testCutoffRolaEpochEBloqueiaCancelamento() public {
        _bootstrap();
        vm.warp(block.timestamp + 7 days - 30 minutes); // inside epoch 1 cutoff
        vm.startPrank(bob);
        usdc.approve(address(vault), 1_000 * USDC6);
        uint256 epoch = vault.queueDeposit(1_000 * USDC6);
        vm.stopPrank();
        assertEq(epoch, 2);
        vm.prank(bob);
        vm.expectRevert(BTCDownVaultV2.CutoffPassed.selector);
        vault.cancelDeposit(1);
        // Cancelling the epoch-2 request before its cutoff refunds escrow.
        uint256 before = usdc.balanceOf(bob);
        vm.prank(bob);
        vault.cancelDeposit(2);
        assertEq(usdc.balanceOf(bob) - before, 1_000 * USDC6);
    }

    /// Redemption cancellation mirrors deposits: free before the
    /// cutoff (escrowed DOWN returns, a second cancel reverts
    /// NothingQueued), firm after it — the escrow stays in the vault
    /// and the redemption settles and pays at the epoch price.
    function testCancelamentoResgateAntesEDepoisDoCutoff() public {
        _bootstrap();
        vm.startPrank(alice);
        down.approve(address(vault), 90 * USD);
        uint256 epoch = vault.queueRedemption(90 * USD);
        vm.stopPrank();
        assertEq(epoch, 1);
        assertEq(down.balanceOf(alice), 810 * USD);
        assertEq(down.balanceOf(address(vault)), 90 * USD);

        // Before the cutoff: cancel returns the escrowed DOWN whole.
        vm.prank(alice);
        vault.cancelRedemption(1);
        assertEq(down.balanceOf(alice), 900 * USD);
        assertEq(down.balanceOf(address(vault)), 0);
        vm.prank(alice);
        vm.expectRevert(BTCDownVaultV2.NothingQueued.selector);
        vault.cancelRedemption(1);

        // Re-queue, then enter the cutoff hour: the request is firm.
        vm.startPrank(alice);
        down.approve(address(vault), 90 * USD);
        vault.queueRedemption(90 * USD);
        vm.stopPrank();
        vm.warp(vault.epochEnd(1) - 30 minutes);
        vm.prank(alice);
        vm.expectRevert(BTCDownVaultV2.CutoffPassed.selector);
        vault.cancelRedemption(1);
        assertEq(down.balanceOf(address(vault)), 90 * USD);

        // It settles at the unchanged US$ 100 price and pays in full.
        vm.warp(vault.epochEnd(1));
        _refreshPrices(90_000 * PRICE);
        vault.settleEpoch(1);
        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertEq(usdc.balanceOf(alice) - before, 9_000 * USDC6);
        assertEq(down.totalSupply(), 810 * USD);
    }

    /// Double claim: a settled epoch pays each user exactly once — the
    /// second claim reverts AlreadyClaimed on both legs (minted DOWN
    /// and redemption payout) without moving any balance, and a user
    /// who queued nothing in the epoch reverts NothingQueued.
    function testClaimDuploReverteSemMoverSaldo() public {
        _bootstrap(); // alice already claimed epoch 0 (900 DOWN)
        vm.prank(alice);
        vm.expectRevert(BTCDownVaultV2.AlreadyClaimed.selector);
        vault.claim(0);
        assertEq(down.balanceOf(alice), 900 * USD);
        vm.prank(bob); // queued nothing in epoch 0
        vm.expectRevert(BTCDownVaultV2.NothingQueued.selector);
        vault.claim(0);

        // Redemption leg: epoch 1 pays 90 DOWN * US$ 100 once only.
        vm.startPrank(alice);
        down.approve(address(vault), 90 * USD);
        vault.queueRedemption(90 * USD);
        vm.stopPrank();
        vm.warp(vault.epochEnd(1));
        _refreshPrices(90_000 * PRICE);
        vault.settleEpoch(1);
        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertEq(usdc.balanceOf(alice) - before, 9_000 * USDC6);
        assertEq(vault.totalClaimablePayouts(), 0);
        vm.prank(alice);
        vm.expectRevert(BTCDownVaultV2.AlreadyClaimed.selector);
        vault.claim(1);
        assertEq(usdc.balanceOf(alice) - before, 9_000 * USDC6);
        assertEq(down.totalSupply(), 810 * USD);
    }

    /// Epoch order/timing guards: neither the synchronous settle nor
    /// the async begin may price a future epoch or the current epoch
    /// before it ends — a permissionless crank cannot merge epochs or
    /// strike an early batch price. State is untouched by the reverts
    /// and the same epoch settles normally once it has ended.
    function testSettleForaDeOrdemOuAntesDoFimReverte() public {
        _bootstrap(); // epoch 0 settled; nextEpochToSettle == 1
        assertEq(vault.nextEpochToSettle(), 1);
        // Future epoch, even though epoch 1 has not ended either:
        // order is checked before timing.
        vm.expectRevert(BTCDownVaultV2.EpochOutOfOrder.selector);
        vault.settleEpoch(2);
        vm.expectRevert(BTCDownVaultV2.EpochOutOfOrder.selector);
        vault.beginEpochSettlement(2);
        // Current epoch before its end.
        vm.expectRevert(BTCDownVaultV2.EpochNotEnded.selector);
        vault.settleEpoch(1);
        vm.expectRevert(BTCDownVaultV2.EpochNotEnded.selector);
        vault.beginEpochSettlement(1);
        // Nothing moved: no epoch priced, NAV/supply/short intact.
        assertEq(vault.nextEpochToSettle(), 1);
        assertEq(vault.navUsd(), int256(90_000 * USD));
        assertEq(down.totalSupply(), 900 * USD);
        assertEq(adapter.shortNotionalUsd(), 90_000 * USD);
        // At the epoch end the same crank succeeds.
        vm.warp(vault.epochEnd(1));
        _refreshPrices(90_000 * PRICE);
        vault.settleEpoch(1);
        assertEq(vault.nextEpochToSettle(), 2);
    }

    /// Stale oracle at epoch end: settlement aborts, escrow stays, retry
    /// with fresh prices prices at the actual snapshot.
    function testOraculoObsoletoAbortaERetenta() public {
        _bootstrap();
        vm.warp(block.timestamp + 7 days + 2 hours);
        vm.expectRevert(BTCDownVaultV2.StalePrice.selector);
        vault.settleEpoch(1);
        _refreshPrices(90_000 * PRICE);
        vault.settleEpoch(1);
        assertEq(vault.nextEpochToSettle(), 2);
    }

    /// Mark divergent from the oracle by >1% pauses pricing (item 5 gate).
    function testMarkDivergentePausaPreco() public {
        _bootstrap();
        vm.warp(block.timestamp + 7 days);
        btcOracle.setPrice(90_000 * PRICE);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(92_000 * PRICE); // +2.2% vs oracle
        vm.expectRevert(BTCDownVaultV2.PriceDivergence.selector);
        vault.settleEpoch(1);
    }

    /// Terminal NAV (BTC doubles): deposits refund in full, queued DOWN
    /// burns against a zero residual, nobody mints into a dead vault.
    function testNavTerminalReembolsaDepositos() public {
        _bootstrap();
        vm.startPrank(bob);
        usdc.approve(address(vault), 5_000 * USDC6);
        vault.queueDeposit(5_000 * USDC6);
        vm.stopPrank();
        vm.startPrank(alice);
        down.approve(address(vault), 900 * USD);
        vault.queueRedemption(900 * USD);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(180_000 * PRICE);
        assertEq(vault.navUsd(), 0);
        vault.settleEpoch(1);
        uint256 before = usdc.balanceOf(bob);
        vm.prank(bob);
        vault.claim(1);
        assertEq(usdc.balanceOf(bob) - before, 5_000 * USDC6);
        assertEq(down.totalSupply(), 0);
        assertEq(adapter.shortNotionalUsd(), 0);
    }

    /// Depeg marking (REDESIGN §4, scenario 25): q = 0.87 with BTC flat
    /// marks cash AND venue margin down together — both are the same
    /// collateral units at the same q: NAV = 90,000*0.87 = 78,300.
    function testDepegMarcaCaixa() public {
        _bootstrap();
        usdcOracle.setPrice(87_000_000); // q = 0.87
        assertEq(vault.cashUsd(), int256(7_830 * USD));
        assertEq(adapter.marginUsd(), 70_470 * USD); // 81,000 units * 0.87
        assertEq(vault.navUsd(), int256(78_300 * USD));
    }

    /// Constructor guards: 8-decimal collateral and fee above the band
    /// revert; adapter locks after the first set.
    function testGuardasDoConstrutorEAdapter() public {
        MockOracle o = new MockOracle(1 * PRICE);
        vm.expectRevert(BTCDownVaultV2.FeeTooHigh.selector);
        new BTCDownVaultV2(address(usdc), address(down), address(o), address(o), 1 hours, 11, 100 * USD, 1000, 100, 10 * USD, 500);
        vm.expectRevert(BTCDownVaultV2.AdapterAlreadySet.selector);
        vault.setAdapter(address(adapter));
        // Either oracle answering in other than 8 decimals reverts:
        // prices are read as 1e8-scaled, so a miswired feed must fail
        // at deployment, not misprice by orders of magnitude.
        OraculoV2DecimaisErrados wrong = new OraculoV2DecimaisErrados();
        vm.expectRevert(BTCDownVaultV2.WrongDecimals.selector);
        new BTCDownVaultV2(address(usdc), address(down), address(wrong), address(o), 1 hours, 0, 100 * USD, 1000, 100, 10 * USD, 500);
        vm.expectRevert(BTCDownVaultV2.WrongDecimals.selector);
        new BTCDownVaultV2(address(usdc), address(down), address(o), address(wrong), 1 hours, 0, 100 * USD, 1000, 100, 10 * USD, 500);
    }

    /// Fee path: 0.1% mint fee stays in the vault, so 90,000 mints
    /// 899.1 DOWN at the initial price and the price rises above US$ 100.
    function testTaxaDeMintFicaNoVault() public {
        BTCDown down2 = new BTCDown();
        BTCDownVaultV2 vault2 = new BTCDownVaultV2(
            address(usdc), address(down2), address(btcOracle), address(usdcOracle),
            1 hours, 10, 100 * USD, 1000, 100, 10 * USD, 500
        );
        MockLazyPerpAdapter adapter2 = new MockLazyPerpAdapter(address(vault2), 10 * USD, 500);
        adapter2.setCollateral(address(usdc));
        adapter2.setCollateralOracle(address(usdcOracle));
        adapter2.setMarkPrice(90_000 * PRICE);
        vault2.setAdapter(address(adapter2));
        down2.setVault(address(vault2));
        vm.startPrank(alice);
        usdc.approve(address(vault2), 90_000 * USDC6);
        vault2.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(90_000 * PRICE);
        adapter2.setMarkPrice(90_000 * PRICE);
        vault2.settleEpoch(0);
        vm.prank(alice);
        vault2.claim(0);
        assertEq(down2.balanceOf(alice), 8991 * USD / 10);
        assertEq(vault2.navUsd(), int256(90_000 * USD));
        assertGt(vault2.downPriceUsd(), 100 * USD);
    }

    /// @dev Epoch 1 of the WEEKLY_BATCH example with a half-filled resize
    ///      (RECONCILIATION_GATE §3): target US$ 136,500, actual after the
    ///      resize US$ 90,750, drift 3,352 bps — release must not happen.
    function _halfFilledEpoch1() internal {
        _bootstrap();
        vm.startPrank(bob);
        usdc.approve(address(vault), 15_000 * USDC6);
        vault.queueDeposit(15_000 * USDC6);
        vm.stopPrank();
        vm.startPrank(alice);
        down.approve(address(vault), 90 * USD);
        vault.queueRedemption(90 * USD);
        vm.stopPrank();
        adapter.setResizeFillBps(5000); // venue fills only half the delta
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(45_000 * PRICE);
    }

    /// Restatement (§4): the half-filled batch cannot release, cannot
    /// restate before the 24h grace, then releases at the struck price
    /// with deposits paused and redemptions still queueable; the first
    /// in-band resize clears the pause automatically.
    function testRestatementLiberaEPausaDepositos() public {
        _halfFilledEpoch1();
        vm.expectRevert(BTCDownVaultV2.DriftTooHigh.selector);
        vault.settleEpoch(1);
        vm.expectRevert(BTCDownVaultV2.RestatementTooEarly.selector);
        vault.restateEpoch(1);

        vm.warp(block.timestamp + 24 hours);
        _refreshPrices(45_000 * PRICE);
        vault.restateEpoch(1);

        (,, bool settled,, bool restated,,,) = vault.epochs(1);
        assertTrue(settled);
        assertTrue(restated);
        assertTrue(vault.depositsPaused());
        assertApproxEqAbs(adapter.shortNotionalUsd(), 90_750 * USD, 1e12);
        assertEq(vault.notionalDriftBps(), -3351); // signed: under-hedged
        assertApproxEqAbs(vault.effectiveLeverageBps(), 6648, 1);
        // Claims release at the struck US$ 150 price, unchanged.
        vm.prank(bob);
        vault.claim(1);
        assertEq(down.balanceOf(bob), 100 * USD);
        uint256 aliceBefore = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertEq(usdc.balanceOf(alice) - aliceBefore, 13_500 * USDC6);
        // New deposits pause; redemption queueing never does.
        vm.startPrank(bob);
        usdc.approve(address(vault), 1_000 * USDC6);
        vm.expectRevert(BTCDownVaultV2.DepositsPaused.selector);
        vault.queueDeposit(1_000 * USDC6);
        vm.stopPrank();
        vm.startPrank(alice);
        down.approve(address(vault), 90 * USD);
        vault.queueRedemption(90 * USD);
        vm.stopPrank();

        // Venue recovers: the repair crank lands in band and the pause
        // clears itself, with no manual unpause.
        adapter.setResizeFillBps(10_000);
        assertTrue(vault.deviationAdjustmentNeeded());
        vault.adjustForDeviation();
        assertFalse(vault.depositsPaused());
        assertApproxEqAbs(adapter.shortNotionalUsd(), 136_500 * USD, 1e12);
        vm.startPrank(bob);
        vault.queueDeposit(1_000 * USDC6);
        vm.stopPrank();
    }

    /// Restatement is never available through an accounting mismatch,
    /// at any time (§4): a divergent mark blocks it exactly like a
    /// normal settlement, and escrow stays locked.
    function testRestatementBloqueadoPorMismatch() public {
        _halfFilledEpoch1();
        vm.warp(block.timestamp + 24 hours);
        btcOracle.setPrice(45_000 * PRICE);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(46_000 * PRICE); // +2.2% vs oracle
        vm.expectRevert(BTCDownVaultV2.PriceDivergence.selector);
        vault.restateEpoch(1);
        (,, bool settled,,,,,) = vault.epochs(1);
        assertFalse(settled);
        assertEq(vault.nextEpochToSettle(), 1);
    }

    /// While deposits are paused, a redemption-only batch still settles
    /// at the restated NAV (§4): 90 DOWN at US$ 150 pays US$ 13,500 even
    /// though its resize also half-fills and needs its own restatement.
    function testResgateLiquidaDurantePausa() public {
        _halfFilledEpoch1();
        vm.warp(block.timestamp + 24 hours);
        _refreshPrices(45_000 * PRICE);
        vault.restateEpoch(1);
        vm.prank(bob);
        vault.claim(1);
        vm.prank(alice);
        vault.claim(1);

        // Epoch 2: alice redeems 90 of her remaining 810 DOWN.
        vm.startPrank(alice);
        down.approve(address(vault), 90 * USD);
        uint256 epoch = vault.queueRedemption(90 * USD);
        vm.stopPrank();
        assertEq(epoch, 2);
        vm.warp(vault.epochEnd(2));
        _refreshPrices(45_000 * PRICE);
        vm.expectRevert(BTCDownVaultV2.DriftTooHigh.selector);
        vault.settleEpoch(2); // resize still half-fills
        vm.warp(block.timestamp + 24 hours);
        _refreshPrices(45_000 * PRICE);
        vault.restateEpoch(2);
        assertTrue(vault.depositsPaused()); // still off target, still paused
        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(2);
        // Sub-microdollar resize dust can shave 1 unit off the payout.
        assertApproxEqAbs(usdc.balanceOf(alice) - before, 13_500 * USDC6, 2);
        assertEq(down.totalSupply(), 820 * USD);
    }

    /// Constructor guard never exercised before: a deviation band of 0
    /// (adjust on any tick) or >= 100% (never adjust) would silently
    /// disable the weekly-batch deviation intelligence, so deployment
    /// must revert; the widest sane band (99.99%) still deploys.
    function testBandaDesvioInvalidaReverteNoConstrutor() public {
        uint256[2] memory bad = [uint256(0), uint256(10_000)];
        for (uint256 i = 0; i < bad.length; i++) {
            vm.expectRevert(BTCDownVaultV2.InvalidDeviationBand.selector);
            new BTCDownVaultV2(
                address(usdc), address(down), address(btcOracle), address(usdcOracle),
                1 hours, 0, 100 * USD, 1000, 100, 10 * USD, bad[i]
            );
        }
        BTCDownVaultV2 wide = new BTCDownVaultV2(
            address(usdc), address(down), address(btcOracle), address(usdcOracle),
            1 hours, 0, 100 * USD, 1000, 100, 10 * USD, 9_999
        );
        assertEq(wide.deviationBandBps(), 9_999);
    }

    /// AdapterNotSet was never exercised: a vault deployed but not yet
    /// wired to its perp adapter must refuse both settlement paths
    /// (sync and async phase 1) without touching the queued escrow,
    /// and wiring the adapter afterwards must unblock the same epoch
    /// so depositors are never stranded by a late wiring step.
    function testSemAdapterSettleReverteEEscrowSobrevive() public {
        BTCDown down2 = new BTCDown();
        BTCDownVaultV2 bare = new BTCDownVaultV2(
            address(usdc), address(down2), address(btcOracle), address(usdcOracle),
            1 hours, 0, 100 * USD, 1000, 100, 10 * USD, 500
        );
        down2.setVault(address(bare));
        vm.startPrank(alice);
        usdc.approve(address(bare), 90_000 * USDC6);
        bare.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(90_000 * PRICE);

        vm.expectRevert(BTCDownVaultV2.AdapterNotSet.selector);
        bare.settleEpoch(0);
        vm.expectRevert(BTCDownVaultV2.AdapterNotSet.selector);
        bare.beginEpochSettlement(0);
        // Escrow untouched, nothing minted, epoch still next to settle.
        assertEq(usdc.balanceOf(address(bare)), 90_000 * USDC6);
        assertEq(down2.totalSupply(), 0);
        assertEq(bare.nextEpochToSettle(), 0);

        // Late wiring unblocks the very same epoch end to end.
        MockLazyPerpAdapter adapter2 = new MockLazyPerpAdapter(address(bare), 10 * USD, 500);
        adapter2.setCollateral(address(usdc));
        adapter2.setCollateralOracle(address(usdcOracle));
        adapter2.setMarkPrice(90_000 * PRICE);
        bare.setAdapter(address(adapter2));
        bare.settleEpoch(0);
        vm.prank(alice);
        bare.claim(0);
        assertEq(down2.balanceOf(alice), 900 * USD);
        assertEq(bare.navUsd(), int256(90_000 * USD));
        assertEq(adapter2.shortNotionalUsd(), 90_000 * USD);
    }
}

/// @notice Oracle answering with 18 decimals: the V2 vault must reject
///         it in either oracle slot, not read its price as 1e8-scaled.
contract OraculoV2DecimaisErrados is IOracle {
    function getPrice() external view returns (uint256 price, uint256 updatedAt) {
        return (90_000 * 1e18, block.timestamp);
    }

    function decimals() external pure returns (uint8) {
        return 18;
    }

    function isFresh(uint256) external pure returns (bool) {
        return true;
    }
}
