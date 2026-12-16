// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @notice Insurance fund in the V2 vault: fee split earmarked outside
///         the NAV identity, top-ups mint nothing, withdrawals cannot
///         touch holder money. Fee 10 bps, split 50% in the fixture.
contract InsuranceFundV2Test is Test {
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
    }

    function _bootstrap() internal {
        vault.setInsuranceSplitBps(5000); // 50% of fees to insurance
        vm.startPrank(alice);
        usdc.approve(address(vault), 90_000 * USDC6);
        vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        btcOracle.setPrice(90_000 * PRICE);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(90_000 * PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
    }

    /// Deposit US$ 90,000 at 10 bps fee: fee US$ 90, half (US$ 45) to
    /// insurance, minted 899.1 DOWN, NAV 89,955 = 90,000 - 45 earmark.
    function testFeeSplitEarmarkedOutsideNav() public {
        _bootstrap();
        assertEq(vault.insuranceFundUsd(), 45 * USD);
        assertEq(down.balanceOf(alice), 8991 * USD / 10);
        assertEq(vault.navUsd(), int256(89_955 * USD));
        assertEq(adapter.shortNotionalUsd(), 89_955 * USD); // 1x of NAV ex-insurance
        // Insurance held as vault cash on top of the 10% buffer.
        assertEq(usdc.balanceOf(address(vault)), 9040 * USDC6 + 500_000);
    }

    function testTopUpMintsNothingAndKeepsNav() public {
        _bootstrap();
        int256 navBefore = vault.navUsd();
        vm.startPrank(alice);
        usdc.approve(address(vault), 1_000 * USDC6);
        vault.depositInsurance(1_000 * USDC6);
        vm.stopPrank();
        assertEq(vault.insuranceFundUsd(), 1_045 * USD);
        assertEq(vault.navUsd(), navBefore);
        assertEq(down.totalSupply(), 8991 * USD / 10);
    }

    function testWithdrawCappedAtEarmarkAndFreeCash() public {
        _bootstrap();
        vm.expectRevert(BTCDownVaultV2.InsufficientInsuranceBalance.selector);
        vault.withdrawInsurance(alice, 46 * USDC6); // earmark is US$ 45
        vm.expectRevert(BTCDownVaultV2.ZeroAddress.selector);
        vault.withdrawInsurance(address(0), 1 * USDC6);
        uint256 before = usdc.balanceOf(alice);
        vault.withdrawInsurance(alice, 45 * USDC6);
        assertEq(usdc.balanceOf(alice), before + 45 * USDC6);
        assertEq(vault.insuranceFundUsd(), 0);
        assertEq(vault.navUsd(), int256(89_955 * USD)); // holder NAV untouched
    }

    /// Seniority by design (RISKS §0, last non-blocking finding of the
    /// AI passes): the earmark sits outside NAV, so a terminal wipe
    /// (BTC +100% in the epoch) zeroes holder NAV without touching the
    /// insurance earmark — it does not auto-top-up the shortfall, and
    /// the owner can still withdraw exactly the earmark afterwards.
    function testSeguroSeniorSobreviveAoNavTerminal() public {
        _bootstrap();
        vm.startPrank(alice);
        usdc.approve(address(vault), 1_000 * USDC6);
        vault.depositInsurance(1_000 * USDC6);
        vm.stopPrank();
        assertEq(vault.insuranceFundUsd(), 1_045 * USD);
        vm.warp(block.timestamp + 7 days);
        btcOracle.setPrice(180_000 * PRICE);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(180_000 * PRICE);
        assertEq(vault.navUsd(), 0); // holders wiped, earmark untouched
        assertEq(vault.insuranceFundUsd(), 1_045 * USD);
        vault.settleEpoch(1);
        assertEq(vault.navUsd(), 0);
        assertEq(adapter.shortNotionalUsd(), 0);
        assertEq(vault.insuranceFundUsd(), 1_045 * USD);
        uint256 before = usdc.balanceOf(alice);
        vault.withdrawInsurance(alice, 1_045 * USDC6);
        assertEq(usdc.balanceOf(alice) - before, 1_045 * USDC6);
        assertEq(vault.insuranceFundUsd(), 0);
        assertEq(vault.navUsd(), 0); // withdrawal creates no holder value
    }

    /// Sibling path of the terminal-settle sweep: `emergencyClose`
    /// also tops margin up from cash (earmark included) before
    /// `closeAll`, so the residual-margin sweep must bring the
    /// earmark back to vault cash — otherwise `withdrawInsurance`
    /// reverts with the earmark stranded in adapter margin while
    /// holder NAV sits intact.
    function testSeguroSacavelAposEmergencyClose() public {
        _bootstrap();
        vm.startPrank(alice);
        usdc.approve(address(vault), 1_000 * USDC6);
        vault.depositInsurance(1_000 * USDC6);
        vm.stopPrank();
        assertEq(vault.insuranceFundUsd(), 1_045 * USD);
        vault.emergencyClose();
        assertTrue(vault.emergencyClosed());
        assertEq(adapter.shortNotionalUsd(), 0);
        assertEq(vault.navUsd(), int256(89_955 * USD)); // holders intact
        assertEq(vault.insuranceFundUsd(), 1_045 * USD);
        uint256 before = usdc.balanceOf(alice);
        vault.withdrawInsurance(alice, 1_045 * USDC6);
        assertEq(usdc.balanceOf(alice) - before, 1_045 * USDC6);
        assertEq(vault.insuranceFundUsd(), 0);
        assertEq(vault.navUsd(), int256(89_955 * USD));
    }

    function testSplitGuardsAndDefaultZero() public {
        assertEq(vault.insuranceSplitBps(), 0); // uncalibrated default
        vm.expectRevert(BTCDownVaultV2.InvalidInsuranceSplit.selector);
        vault.setInsuranceSplitBps(10_001);
        vm.prank(alice);
        vm.expectRevert();
        vault.setInsuranceSplitBps(5000); // owner only
        vm.expectRevert(BTCDownVaultV2.ZeroAmount.selector);
        vault.depositInsurance(0);
    }
}
