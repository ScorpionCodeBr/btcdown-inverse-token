// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title Depeg phantom-NAV regression (AI re-verification finding A3)
/// @notice Bootstrap while the collateral trades at q = 0.5: a deposit of
///         90,000 units is worth US$ 45,000 marked, and the NAV after
///         settlement must read US$ 45,000 — not the US$ 65,250 phantom
///         the par-unit margin transfer used to credit (cash marked at
///         q, margin credited at par, the un-pulled units counted in
///         both buckets). Margin is tracked in collateral units and
///         marked at the same q as vault cash, so posting margin is a
///         bucket move at any q and a later depeg marks both down.
contract DepegPhantomNavTest is Test {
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
            10, // 0.10% mint/redemption fee, as in the AI pass
            100 * USD,
            1000, // 10% cash buffer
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
    }

    function _refresh(uint256 q) internal {
        btcOracle.setPrice(90_000 * PRICE);
        usdcOracle.setPrice(q);
        adapter.setMarkPrice(90_000 * PRICE);
    }

    /// Bootstrap at q = 0.5 (depeg pause threshold left disabled, as in
    /// the AI pass): 90,000 units marked US$ 45,000 mint 449.55 DOWN and
    /// the post-settle NAV is the marked deposit, DOWN ~US$ 100.10.
    function testBootstrapEmDepegSemNavFantasma() public {
        _refresh(PRICE / 2); // q = 0.5
        vm.startPrank(alice);
        usdc.approve(address(vault), 90_000 * USDC6);
        vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();

        vm.warp(vault.epochEnd(0));
        _refresh(PRICE / 2);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);

        assertEq(down.balanceOf(alice), 44955 * USD / 100); // 449.55 DOWN
        assertEq(vault.navUsd(), int256(45_000 * USD)); // not 65,250
        assertApproxEqAbs(vault.downPriceUsd(), 1001 * USD / 10, USD / 100);
        // 10% buffer stays as cash (9,000 units), 81,000 units post as
        // margin; both marked at q, short targets the marked NAV.
        assertEq(usdc.balanceOf(address(vault)), 9_000 * USDC6);
        assertEq(usdc.balanceOf(address(adapter)), 81_000 * USDC6);
        assertEq(adapter.marginUsd(), 40_500 * USD);
        assertEq(adapter.shortNotionalUsd(), 45_000 * USD);
        assertTrue(vault.gateState().accountingPass);
    }

    /// Full redemption in the same depeg pays the marked value in units
    /// (~89,910 of the 90,000 deposited, fees retained/swept), never a
    /// phantom-inflated amount, and leaves no orphan NAV or short.
    function testResgateTotalEmDepegPagaValorMarcado() public {
        testBootstrapEmDepegSemNavFantasma();

        vm.startPrank(alice);
        down.approve(address(vault), type(uint256).max);
        vault.queueRedemption(down.balanceOf(alice));
        vm.stopPrank();

        vm.warp(vault.epochEnd(1));
        _refresh(PRICE / 2);
        uint256 before = usdc.balanceOf(alice);
        vault.settleEpoch(1);
        vm.prank(alice);
        vault.claim(1);

        // NAV US$ 45,000 less the 0.10% redemption fee, paid in units at
        // q = 0.5: 44,955 / 0.5 = 89,910 units.
        assertApproxEqAbs(usdc.balanceOf(alice) - before, 89_910 * USDC6, 2 * USDC6);
        assertEq(down.totalSupply(), 0);
        assertEq(adapter.shortNotionalUsd(), 0);
        assertApproxEqAbs(vault.navUsd(), int256(0), USD);
    }

    /// Depeg after a par bootstrap marks margin down with cash
    /// (scenario 25): NAV 90,000 at q = 1 reads 78,300 at q = 0.87,
    /// and the next weekly settle resizes the short to the marked NAV.
    function testDepegPosteriorMarcaMargemECaixa() public {
        _refresh(PRICE);
        vm.startPrank(alice);
        usdc.approve(address(vault), 90_000 * USDC6);
        vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.warp(vault.epochEnd(0));
        _refresh(PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
        assertEq(vault.navUsd(), int256(90_000 * USD));

        _refresh(87 * PRICE / 100); // q = 0.87, BTC flat
        assertEq(vault.navUsd(), int256(78_300 * USD));

        vm.warp(vault.epochEnd(1));
        _refresh(87 * PRICE / 100);
        vault.settleEpoch(1);
        assertApproxEqAbs(adapter.shortNotionalUsd(), 78_300 * USD, USD);
        assertTrue(vault.gateState().accountingPass);
        assertTrue(vault.gateState().driftInBand);
    }
}
