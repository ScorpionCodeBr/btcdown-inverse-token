// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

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
}
