// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @notice Depeg deposit pause (REDESIGN §4): mechanism implemented,
///         threshold ships disabled (0) because the value is the
///         owner's open sub-decision. Tests enable the proposed
///         q < 0.98 starting value explicitly; nothing here adopts it.
contract DepegDepositPauseTest is Test {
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
            1 hours, 10, 100 * USD, 1000, 100, 10 * USD, 500
        );
        adapter = new MockLazyPerpAdapter(address(vault), 10 * USD, 500);
        adapter.setCollateral(address(usdc));
        adapter.setCollateralOracle(address(usdcOracle));
        adapter.setMarkPrice(90_000 * PRICE);
        vault.setAdapter(address(adapter));
        down.setVault(address(vault));
        usdc.mint(alice, 1_000_000 * USDC6);
        vm.prank(alice);
        usdc.approve(address(vault), type(uint256).max);
    }

    function _bootstrap() internal {
        vm.prank(alice);
        vault.queueDeposit(90_000 * USDC6);
        vm.warp(block.timestamp + 7 days);
        btcOracle.setPrice(90_000 * PRICE);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(90_000 * PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
    }

    /// Default 0 = disabled: even at the scenario-25 depeg (q = 0.87)
    /// deposits queue, because no threshold was decided yet.
    function testDefaultDisabledDepositsQueueDuringDepeg() public {
        assertEq(vault.depegPauseThresholdQ(), 0);
        usdcOracle.setPrice(87 * PRICE / 100);
        assertFalse(vault.depegDepositPauseActive());
        vm.prank(alice);
        vault.queueDeposit(1_000 * USDC6);
        assertEq(vault.queuedDeposit(0, alice), 1_000 * USDC6);
    }

    /// Enabled at the proposed 0.98: below pauses, exactly at resumes.
    function testEnabledThresholdBoundary() public {
        vault.setDepegPauseThresholdQ(98 * PRICE / 100);
        usdcOracle.setPrice(87 * PRICE / 100); // scenario 25
        assertTrue(vault.depegDepositPauseActive());
        vm.prank(alice);
        vm.expectRevert(
            abi.encodeWithSelector(
                BTCDownVaultV2.DepegDepositPause.selector, 87 * PRICE / 100, 98 * PRICE / 100
            )
        );
        vault.queueDeposit(1_000 * USDC6);

        usdcOracle.setPrice(98 * PRICE / 100 - 1); // one tick below
        assertTrue(vault.depegDepositPauseActive());
        usdcOracle.setPrice(98 * PRICE / 100); // exactly at: resume
        assertFalse(vault.depegDepositPauseActive());
        vm.prank(alice);
        vault.queueDeposit(1_000 * USDC6);
        assertEq(vault.queuedDeposit(0, alice), 1_000 * USDC6);
    }

    /// Redemptions and cancellations never pause on depeg; only new
    /// deposit queueing does.
    function testRedemptionAndCancelNeverPause() public {
        _bootstrap();
        vault.setDepegPauseThresholdQ(98 * PRICE / 100);
        vm.prank(alice);
        vault.queueDeposit(1_000 * USDC6); // queued before the depeg
        usdcOracle.setPrice(87 * PRICE / 100);

        vm.prank(alice);
        vault.cancelDeposit(1); // exit from the queue stays open
        assertEq(vault.queuedDeposit(1, alice), 0);

        vm.startPrank(alice);
        down.approve(address(vault), type(uint256).max);
        vault.queueRedemption(100 * USD); // redemption queueing open
        vm.stopPrank();
        assertEq(vault.queuedRedemption(1, alice), 100 * USD);

        vm.prank(alice);
        vm.expectRevert(
            abi.encodeWithSelector(
                BTCDownVaultV2.DepegDepositPause.selector, 87 * PRICE / 100, 98 * PRICE / 100
            )
        );
        vault.queueDeposit(1_000 * USDC6);
    }

    /// Enabled threshold + stale q: new money does not enter on an
    /// unverifiable peg; a fresh q at par reopens queueing.
    function testStaleCollateralPricePauses() public {
        vault.setDepegPauseThresholdQ(98 * PRICE / 100);
        vm.warp(block.timestamp + 1 hours + 1);
        assertTrue(vault.depegDepositPauseActive()); // q = 1 but stale
        vm.prank(alice);
        vm.expectRevert(
            abi.encodeWithSelector(
                BTCDownVaultV2.DepegDepositPause.selector, PRICE, 98 * PRICE / 100
            )
        );
        vault.queueDeposit(1_000 * USDC6);

        usdcOracle.setPrice(1 * PRICE); // fresh again
        assertFalse(vault.depegDepositPauseActive());
        vm.prank(alice);
        vault.queueDeposit(1_000 * USDC6);
    }

    function testThresholdGuardsAndDisable() public {
        vm.expectRevert(BTCDownVaultV2.InvalidDepegThreshold.selector);
        vault.setDepegPauseThresholdQ(PRICE + 1); // above the peg
        vm.prank(alice);
        vm.expectRevert();
        vault.setDepegPauseThresholdQ(98 * PRICE / 100); // owner only

        vault.setDepegPauseThresholdQ(98 * PRICE / 100);
        usdcOracle.setPrice(87 * PRICE / 100);
        assertTrue(vault.depegDepositPauseActive());
        vault.setDepegPauseThresholdQ(0); // owner disables again
        assertFalse(vault.depegDepositPauseActive());
        vm.prank(alice);
        vault.queueDeposit(1_000 * USDC6);
    }
}
