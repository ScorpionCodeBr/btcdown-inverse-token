// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title Permissionless mock hooks (AI re-verification finding A4)
/// @notice The emulated venue's hooks move NAV (funding, margin, mark,
///         fill fractions, bucket skew) and the mock oracles set the
///         prices the vault settles at. While they were permissionless,
///         any account could inflate NAV, redeem against the victim's
///         collateral and leave the remainder short (executed in the
///         2026-12-15 re-verification: accrueFunding(+10,000) on a
///         100,000 vault, attacker redeemed 10,988.99). Hooks are now
///         operator-only (adapter deployer) and MockOracle.setPrice is
///         deployer-only; DeployV2 additionally refuses every non-local
///         chain (see test/DeployV2.t.sol). The operator path itself
///         must keep working — it is how the local emulation runs.
contract PermissionlessHooksV2Test is Test {
    MockUSDC internal usdc;
    BTCDown internal down;
    MockOracle internal btcOracle;
    MockOracle internal usdcOracle;
    BTCDownVaultV2 internal vault;
    MockLazyPerpAdapter internal adapter;

    address internal alice = address(0xA11CE);
    address internal attacker = address(0xBAD);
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
        usdc.mint(attacker, 1_000_000 * USDC6);

        // Alice 90,000 + attacker 10,000 in epoch 0 (the A4 setup).
        vm.startPrank(alice);
        usdc.approve(address(vault), 90_000 * USDC6);
        vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.startPrank(attacker);
        usdc.approve(address(vault), 10_000 * USDC6);
        vault.queueDeposit(10_000 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refresh(90_000 * PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
        vm.prank(attacker);
        vault.claim(0);
        assertEq(vault.navUsd(), int256(100_000 * USD)); // fee retained in NAV, no insurance split in this fixture
    }

    function _refresh(uint256 btc) internal {
        btcOracle.setPrice(btc);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(btc);
    }

    /// The A4 exploit itself: inflating NAV through the funding hook
    /// before redeeming must revert, and NAV must not move.
    function testAtacanteNaoInflaNavViaFunding() public {
        vm.startPrank(attacker);
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.accrueFunding(int256(10_000 * USD));
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.depositMargin(1_000_000 * USD);
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.setMarkPrice(45_000 * PRICE);
        vm.stopPrank();
        assertEq(vault.navUsd(), int256(100_000 * USD), "NAV unmoved by attacker");
    }

    /// Every remaining NAV/venue hook refuses a third party.
    function testTodosHooksRecusamTerceiro() public {
        vm.startPrank(attacker);
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.setCollateral(address(usdc));
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.setCollateralOracle(address(usdcOracle));
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.setResizeFillBps(0);
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.setMakerFillBpsOnAdvance(10_000);
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.setTakerSlippageBps(500);
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.skewCollateralBucket(int256(10_000 * USD));
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.injectUnknownOrder();
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.dropPendingOrder();
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.creditFunding();
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.addPendingFee(10_000 * USD);
        vm.expectRevert(MockLazyPerpAdapter.OnlyOperator.selector);
        adapter.deductPendingFee();
        vm.expectRevert(MockOracle.OnlyOwner.selector);
        btcOracle.setPrice(45_000 * PRICE);
        vm.expectRevert(MockOracle.OnlyOwner.selector);
        usdcOracle.setPrice(2 * PRICE);
        vm.stopPrank();
    }

    /// The operator (deployer) still runs the emulated venue: funding
    /// accrual/credit and price moves work, NAV moves by the funding.
    function testOperadorContinuaOperandoVenue() public {
        assertEq(adapter.operator(), address(this));
        assertEq(btcOracle.owner(), address(this));
        adapter.accrueFunding(int256(1_000 * USD));
        assertEq(vault.navUsd(), int256(101_000 * USD));
        adapter.creditFunding();
        assertEq(vault.navUsd(), int256(101_000 * USD), "credit is a bucket move");
        _refresh(45_000 * PRICE);
        // Short 100,000 notional at 90k halves: +50,000 unrealized.
        assertApproxEqAbs(vault.navUsd(), int256(151_000 * USD), 1e13); // size rounding dust
    }
}
