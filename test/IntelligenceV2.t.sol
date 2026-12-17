// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockExitSwap.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";
import "../contracts/mocks/MockWBTC.sol";

/// @title Intelligence state machine tests (Foundry)
/// @notice Pins the opt-in win-in-the-fall / stop-in-the-rise machine
///         (`docs/INTELLIGENCE.md`) against the measured
///         `combined_persistent` rules: disabled by default (pure
///         weekly -1x), quiet inside the band, take-profit steps on
///         the fall, adverse/reversal stops on the rise, state
///         persisting across weekly batches, trend and time re-entry.
///         The thresholds used here are the simulation's candidate
///         values passed explicitly by the owner — the vault ships
///         none. Run with: forge test
contract IntelligenceV2Test is Test {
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
            address(usdc),
            address(down),
            address(btcOracle),
            address(usdcOracle),
            1 hours,
            0,
            100 * USD,
            1000,
            100,
            10 * USD,
            500
        );
        adapter = new MockLazyPerpAdapter(address(vault), 10 * USD, 500);
        adapter.setCollateral(address(usdc));
        adapter.setCollateralOracle(address(usdcOracle));
        adapter.setMarkPrice(90_000 * PRICE);
        vault.setAdapter(address(adapter));
        down.setVault(address(vault));
        usdc.mint(alice, 1_000_000 * USDC6);
        // Bootstrap epoch 0: US$ 90,000 in, 900 DOWN, 1x short at 90k.
        vm.startPrank(alice);
        usdc.approve(address(vault), 90_000 * USDC6);
        vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(90_000 * PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
        assertEq(adapter.shortNotionalUsd(), 90_000 * USD);
    }

    function _refreshPrices(uint256 btc) internal {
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

    function _enable() internal {
        _refreshPrices(90_000 * PRICE);
        vault.enableIntelligence(_params());
        assertTrue(vault.intelligenceEnabled());
        assertEq(vault.exposureBps(), 10_000);
        assertEq(vault.cycleEntryPriceUsd(), 90_000 * PRICE);
    }

    function testDesligadaPorPadraoECrankReverte() public {
        assertFalse(vault.intelligenceEnabled());
        assertEq(vault.exposureBps(), 10_000);
        assertEq(vault.targetShortNotionalUsd(), 90_000 * USD); // pure -1x
        vm.expectRevert(BTCDownVaultV2.IntelligenceNotEnabled.selector);
        vault.crankIntelligence();
        vm.expectRevert(BTCDownVaultV2.IntelligenceNotEnabled.selector);
        vault.disableIntelligence();
    }

    function testHabilitarExigeDonoEParametrosValidos() public {
        _refreshPrices(90_000 * PRICE);
        vm.prank(alice);
        vm.expectRevert();
        vault.enableIntelligence(_params());
        BTCDownVaultV2.IntelligenceParams memory bad = _params();
        bad.tp2FallBps = 500; // steps must increase
        vm.expectRevert(BTCDownVaultV2.InvalidIntelligenceParams.selector);
        vault.enableIntelligence(bad);
        bad = _params();
        bad.reentryWeeks = 0;
        vm.expectRevert(BTCDownVaultV2.InvalidIntelligenceParams.selector);
        vault.enableIntelligence(bad);
    }

    /// Quiet band: +-5% moves anchors, trades nothing (size unchanged).
    function testQuietudeNoLateral() public {
        _enable();
        uint256 size = adapter.shortSizeBtc();
        _refreshPrices(85_500 * PRICE); // -5%
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 10_000);
        assertEq(adapter.shortSizeBtc(), size);
        assertEq(vault.cycleTroughPriceUsd(), 85_500 * PRICE);
        _refreshPrices(94_500 * PRICE); // +5% from entry
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 10_000);
        assertEq(adapter.shortSizeBtc(), size);
        assertEq(vault.cyclePeakPriceUsd(), 94_500 * PRICE);
    }

    /// Take-profit steps on the fall: -10% -> 0.75, -20% -> 0.50,
    /// with the actual short resized to exposure * NAV each time.
    function testTakeProfitEmDegrausNaQueda() public {
        _enable();
        _refreshPrices(81_000 * PRICE); // -10% from peak; NAV 99,000
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 7500);
        assertApproxEqAbs(vault.targetShortNotionalUsd(), 74_250 * USD, 1e12);
        assertApproxEqAbs(adapter.shortNotionalUsd(), 74_250 * USD, 1e12);
        assertEq(vault.notionalDriftBps(), 0);
        // Gate leverage reads against NAV, not the scaled target.
        assertApproxEqAbs(vault.gateState().effectiveLeverageBps, 7500, 2);
        assertTrue(vault.gateState().driftInBand);

        _refreshPrices(72_000 * PRICE); // -20% from peak
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 5000);
        assertApproxEqAbs(adapter.shortNotionalUsd(), vault.targetShortNotionalUsd(), 1e12);
    }

    /// Reversal stop: after a -20% fall, +7.5% rebound holds 0.50 and
    /// +15% rebound zeroes the short, banking the fall profit.
    function testStopDeReversaoZeraShort() public {
        _enable();
        _refreshPrices(72_000 * PRICE);
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 5000);
        int256 navAtTrough = vault.navUsd();
        _refreshPrices(77_400 * PRICE); // trough +7.5%
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 5000);
        // The 0.50 reversal step does not cut below the take-profit
        // level already in force, so no cut trough is recorded yet —
        // exactly as simulated.
        assertEq(vault.reversalCutTroughUsd(), 0);
        _refreshPrices(82_800 * PRICE); // trough +15%
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 0);
        assertEq(adapter.shortNotionalUsd(), 0);
        // Profit banked: NAV stays well above the 90,000 start even
        // though BTC recovered most of the fall.
        assertGt(vault.navUsd(), 90_000 * int256(USD));
        assertLt(vault.navUsd(), navAtTrough);
    }

    /// Adverse stop on a straight rise: +10% -> 0.50, +20% -> 0.
    function testStopAdversoNaSubida() public {
        _enable();
        _refreshPrices(99_000 * PRICE);
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 5000);
        _refreshPrices(108_000 * PRICE);
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 0);
        assertEq(adapter.shortNotionalUsd(), 0);
    }

    /// State persists across the weekly batch: a cut exposure is not
    /// restored to 1x by settlement.
    function testEstadoPersisteEntreLotes() public {
        _enable();
        _refreshPrices(81_000 * PRICE);
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 7500);
        vm.warp(block.timestamp + 7 days);
        _refreshPrices(81_000 * PRICE);
        vault.settleEpoch(1);
        assertEq(vault.exposureBps(), 7500);
        assertApproxEqAbs(adapter.shortNotionalUsd(), vault.targetShortNotionalUsd(), 1e12);
        assertApproxEqAbs(vault.effectiveLeverageBps(), 7500, 2);
    }

    /// Time re-entry: 4 weeks after the cut, a weekly batch starts a
    /// fresh cycle at 1x.
    function testReentradaPorTempoNoLote() public {
        _enable();
        _refreshPrices(81_000 * PRICE);
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 7500);
        for (uint256 epoch = 1; epoch <= 4; epoch++) {
            vm.warp(block.timestamp + 7 days);
            _refreshPrices(81_000 * PRICE);
            vault.settleEpoch(epoch);
            if (epoch < 4) assertEq(vault.exposureBps(), 7500);
        }
        assertEq(vault.exposureBps(), 10_000);
        assertEq(vault.cycleEntryPriceUsd(), 81_000 * PRICE);
        assertApproxEqAbs(adapter.shortNotionalUsd(), vault.navUsd() > 0 ? uint256(vault.navUsd()) : 0, 1e12);
    }

    /// Trend resumption: reversal cut at 0.50, then a new trough 2%
    /// below the cut trough restores the take-profit level 0.75.
    function testReentradaPorTendencia() public {
        _enable();
        _refreshPrices(81_000 * PRICE); // -10%: TP 0.75
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 7500);
        _refreshPrices(87_075 * PRICE); // trough +7.5%: reversal 0.50
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 5000);
        assertEq(vault.reversalCutTroughUsd(), 81_000 * PRICE);
        _refreshPrices(79_380 * PRICE); // cut trough -2%: resume
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 7500);
        assertEq(vault.reversalCutTroughUsd(), 0);
        assertApproxEqAbs(adapter.shortNotionalUsd(), vault.targetShortNotionalUsd(), 1e12);
    }

    /// Disabling below 1x makes the deviation crank due at once and it
    /// restores the pure -1x target.
    function testDesligarRestauraUmX() public {
        _enable();
        _refreshPrices(81_000 * PRICE);
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 7500);
        vault.disableIntelligence();
        assertFalse(vault.intelligenceEnabled());
        assertEq(vault.exposureBps(), 10_000);
        assertTrue(vault.exposureRestorePending());
        assertTrue(vault.deviationAdjustmentNeeded());
        vault.adjustForDeviation();
        assertFalse(vault.exposureRestorePending());
        assertApproxEqAbs(adapter.shortNotionalUsd(), uint256(vault.navUsd()), 1e12);
    }

    /// Operator timestamps and the payout token view, never read by a
    /// test before: lastResizeAt stamps the bootstrap settlement (and
    /// moves on a resize), lastExposureCutAt is 0 until the first cut,
    /// stamps that cut, survives a quiet crank and resets on disable
    /// (the time re-entry clock reads it), and payoutBtc is unset
    /// until setExitSwap wires the router.
    function testCarimbosDeResizeECorteEPayoutBtc() public {
        assertEq(vault.lastResizeAt(), block.timestamp, "bootstrap settle stamps lastResizeAt");
        assertEq(vault.lastExposureCutAt(), 0, "no cut yet");
        assertEq(address(vault.payoutBtc()), address(0), "no payout BTC wired");

        _enable();
        assertEq(vault.lastExposureCutAt(), 0, "enabling is not a cut");

        vm.warp(block.timestamp + 1 days);
        _refreshPrices(85_500 * PRICE); // -5%: quiet band, no cut
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 10_000);
        assertEq(vault.lastExposureCutAt(), 0, "quiet crank stamps no cut");

        vm.warp(block.timestamp + 1 days);
        _refreshPrices(81_000 * PRICE); // -10%: take-profit cut to 0.75
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 7500);
        assertEq(vault.lastExposureCutAt(), block.timestamp, "cut stamps its second");
        assertEq(vault.lastResizeAt(), block.timestamp, "cut resize stamps lastResizeAt");

        uint256 cutAt = vault.lastExposureCutAt();
        vm.warp(block.timestamp + 1 days);
        _refreshPrices(81_000 * PRICE); // flat: no deeper cut
        vault.crankIntelligence();
        assertEq(vault.lastExposureCutAt(), cutAt, "no new cut, stamp holds");

        vault.disableIntelligence();
        assertEq(vault.lastExposureCutAt(), 0, "disable clears the cut stamp");

        MockWBTC wbtc = new MockWBTC();
        MockExitSwap swap =
            new MockExitSwap(address(usdc), address(wbtc), address(btcOracle), address(usdcOracle));
        vault.setExitSwap(address(swap), address(wbtc));
        assertEq(address(vault.payoutBtc()), address(wbtc), "payout BTC wired with the router");
        assertEq(address(vault.exitSwap()), address(swap), "router view agrees");
    }

    /// Emergency close ends the cycle; nothing stale survives.
    function testEmergencyCloseResetaInteligencia() public {
        _enable();
        _refreshPrices(81_000 * PRICE);
        vault.crankIntelligence();
        assertEq(vault.exposureBps(), 7500);
        vault.emergencyClose();
        assertFalse(vault.intelligenceEnabled());
        assertEq(vault.exposureBps(), 10_000);
        assertEq(adapter.shortNotionalUsd(), 0);
    }

    /// Async path: the take-profit step rests on the maker ladder
    /// (deviation leash), exposure steps at once, the hedge catches
    /// up only at finalize, and every other resize owner waits.
    function testInteligenciaAssincronaExemplo() public {
        _enable();
        _refreshPrices(81_000 * PRICE); // -10%: TP1 -> 75% of NAV 99k
        vault.beginIntelligenceAdjustment();
        (bool active, uint256 trigger, uint256 before, uint256 after_, uint256 target,) =
            vault.pendingIntelligence();
        assertTrue(active);
        assertEq(trigger, 81_000 * PRICE);
        assertEq(before, 10_000);
        assertEq(after_, 7500);
        assertEq(target, 74_250 * USD);
        assertEq(vault.exposureBps(), 7500); // state stepped
        assertEq(adapter.shortNotionalUsd(), 81_000 * USD); // hedge not yet
        assertGt(adapter.pendingOrder().orderId, 0);
        assertFalse(vault.deviationAdjustmentNeeded()); // finalize owns it

        vm.expectRevert(BTCDownVaultV2.IntelligenceAdjustmentPending.selector);
        vault.beginIntelligenceAdjustment();
        vm.expectRevert(BTCDownVaultV2.IntelligenceAdjustmentPending.selector);
        vault.crankIntelligence();
        vm.expectRevert(BTCDownVaultV2.IntelligenceAdjustmentPending.selector);
        vault.adjustForDeviation();
        vm.expectRevert(BTCDownVaultV2.IntelligenceAdjustmentPending.selector);
        vault.disableIntelligence();
        vm.expectRevert(BTCDownVaultV2.PendingOrderExists.selector);
        vault.finalizeIntelligenceAdjustment();

        vm.warp(block.timestamp + 2 hours); // deviation escalation leash
        _refreshPrices(81_000 * PRICE);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.pendingOrder().orderId, 0);
        vault.finalizeIntelligenceAdjustment();
        (bool stillActive,,,,,) = vault.pendingIntelligence();
        assertFalse(stillActive);
        assertApproxEqAbs(adapter.shortNotionalUsd(), 74_250 * USD, 1e12);
        assertEq(vault.lastResizePriceUsd(), 81_000 * PRICE);
    }

    /// Quiet inside the band: begin places nothing and leaves no
    /// pending record; finalize/retry with nothing pending revert.
    function testInteligenciaAssincronaQuietudeEGuardas() public {
        vm.expectRevert(BTCDownVaultV2.IntelligenceNotEnabled.selector);
        vault.beginIntelligenceAdjustment();
        vm.expectRevert(BTCDownVaultV2.NoIntelligenceAdjustmentPending.selector);
        vault.finalizeIntelligenceAdjustment();
        vm.expectRevert(BTCDownVaultV2.NoIntelligenceAdjustmentPending.selector);
        vault.retryIntelligenceResize();
        _enable();
        _refreshPrices(85_500 * PRICE); // -5%: inside the quiet band
        vault.beginIntelligenceAdjustment();
        (bool active,,,,,) = vault.pendingIntelligence();
        assertFalse(active);
        assertEq(adapter.pendingOrder().orderId, 0);
        assertEq(vault.exposureBps(), 10_000);
    }

    /// Ladder cancelled unfilled (slippage cap): finalize reverts on
    /// drift, the stepped exposure stands, retry re-targets and fills.
    function testInteligenciaSemFillRetryFinaliza() public {
        _enable();
        adapter.setTakerSlippageBps(11); // above the 10 bps cap
        _refreshPrices(81_000 * PRICE);
        vault.beginIntelligenceAdjustment();
        vm.warp(block.timestamp + 2 hours);
        _refreshPrices(81_000 * PRICE);
        assertTrue(adapter.advanceExecution());
        assertEq(adapter.pendingOrder().orderId, 0);
        assertEq(adapter.shortNotionalUsd(), 81_000 * USD); // reported drift
        vm.expectRevert(BTCDownVaultV2.DriftTooHigh.selector);
        vault.finalizeIntelligenceAdjustment();
        assertEq(vault.exposureBps(), 7500);

        adapter.setTakerSlippageBps(0);
        vault.retryIntelligenceResize();
        assertGt(adapter.pendingOrder().orderId, 0);
        vm.warp(block.timestamp + 2 hours);
        _refreshPrices(81_000 * PRICE);
        assertTrue(adapter.advanceExecution());
        vault.finalizeIntelligenceAdjustment();
        assertApproxEqAbs(adapter.shortNotionalUsd(), 74_250 * USD, 1e12);
    }

    /// One owner of the resize: a batch cannot price over a pending
    /// intelligence adjustment, and emergency close clears it.
    function testLoteEsperaInteligenciaEEmergenciaLimpa() public {
        _enable();
        _refreshPrices(81_000 * PRICE);
        vault.beginIntelligenceAdjustment();
        vm.warp(vault.epochEnd(1));
        _refreshPrices(81_000 * PRICE);
        vm.expectRevert(BTCDownVaultV2.IntelligenceAdjustmentPending.selector);
        vault.settleEpoch(1);
        vm.expectRevert(BTCDownVaultV2.IntelligenceAdjustmentPending.selector);
        vault.beginEpochSettlement(1);

        vault.emergencyClose(); // owner; cancels resting order
        (bool active,,,,,) = vault.pendingIntelligence();
        assertFalse(active);
        assertFalse(vault.intelligenceEnabled());
        vm.expectRevert(BTCDownVaultV2.NoIntelligenceAdjustmentPending.selector);
        vault.finalizeIntelligenceAdjustment();
    }

    /// The two parameter views are what an operator reads to audit the
    /// thresholds in force, yet no test ever read them: a transposed
    /// field in either tuple would silently misreport the stop
    /// ladder. Enable with every field distinct and read both views
    /// back field by field; before enabling they read zero (nothing
    /// in force), and re-enabling with new values replaces them.
    function testViewsDeParametrosReportamLimiaresVigentes() public {
        assertEq(_cutSum(), 0);
        assertEq(_reversalSum(), 0);

        _refreshPrices(90_000 * PRICE);
        vault.enableIntelligence(BTCDownVaultV2.IntelligenceParams({
            tp1FallBps: 111, tp1ExposureBps: 9001,
            tp2FallBps: 222, tp2ExposureBps: 8002,
            tp3FallBps: 333, tp3ExposureBps: 7003,
            adverse1RiseBps: 444, adverse1ExposureBps: 6004,
            adverse2RiseBps: 555, adverse2ExposureBps: 5005,
            reversalMinFallBps: 666,
            reversal1ReboundBps: 777, reversal1ExposureBps: 4006,
            reversal2ReboundBps: 888, reversal2ExposureBps: 3007,
            reentryDropBps: 999, reentryWeeks: 5
        }));
        _assertCutView();
        _assertReversalView();

        // Re-enabling replaces the reported thresholds wholesale.
        vault.disableIntelligence();
        _enable();
        (uint256 tp1,,,,,,,,,) = vault.intelligenceCutParams();
        assertEq(tp1, 1000); // _params() tp1FallBps, not the stale 111
        uint256 reentryWks;
        (,,,,,, reentryWks) = vault.intelligenceReversalParams();
        assertEq(reentryWks, _params().reentryWeeks);
    }

    function _cutSum() internal view returns (uint256 total) {
        uint256 x; uint256 y;
        (x, y,,,,,,,,) = vault.intelligenceCutParams(); total += x + y;
        (,, x, y,,,,,,) = vault.intelligenceCutParams(); total += x + y;
        (,,,, x, y,,,,) = vault.intelligenceCutParams(); total += x + y;
        (,,,,,, x, y,,) = vault.intelligenceCutParams(); total += x + y;
        (,,,,,,,, x, y) = vault.intelligenceCutParams(); total += x + y;
    }

    function _reversalSum() internal view returns (uint256) {
        (uint256 a, uint256 b, uint256 c, uint256 d, uint256 e,
         uint256 f, uint256 g) = vault.intelligenceReversalParams();
        return a + b + c + d + e + f + g;
    }

    function _assertCutView() internal view {
        uint256 x; uint256 y;
        (x, y,,,,,,,,) = vault.intelligenceCutParams();
        assertEq(x, 111); assertEq(y, 9001);
        (,, x, y,,,,,,) = vault.intelligenceCutParams();
        assertEq(x, 222); assertEq(y, 8002);
        (,,,, x, y,,,,) = vault.intelligenceCutParams();
        assertEq(x, 333); assertEq(y, 7003);
        (,,,,,, x, y,,) = vault.intelligenceCutParams();
        assertEq(x, 444); assertEq(y, 6004);
        (,,,,,,,, x, y) = vault.intelligenceCutParams();
        assertEq(x, 555); assertEq(y, 5005);
    }

    function _assertReversalView() internal view {
        (uint256 a, uint256 b, uint256 c, uint256 d, uint256 e,
         uint256 f, uint256 g) = vault.intelligenceReversalParams();
        assertEq(a, 666); assertEq(b, 777); assertEq(c, 4006);
        assertEq(d, 888); assertEq(e, 3007);
        assertEq(f, 999); assertEq(g, 5);
    }
}
