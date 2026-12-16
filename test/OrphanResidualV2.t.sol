// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title Orphan residual at zero supply (AI re-verification finding A1)
/// @notice A full redemption at an unchanged price pays NAV x (1 - fee)
///         and used to leave the retained fee as orphan NAV with an
///         orphan short still open; the next dust depositor minted at
///         the initial price and captured the whole residual. Zero
///         supply now means no holders: the residual sweeps to the
///         insurance fund in the same batch (the legacy vault's rule),
///         the short closes, and the next cycle starts clean.
contract OrphanResidualV2Test is Test {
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

        vm.startPrank(alice);
        usdc.approve(address(vault), 90_000 * USDC6);
        vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refresh(90_000 * PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
        assertEq(down.balanceOf(alice), 899.1e18); // 10 bps mint fee
    }

    function _refresh(uint256 btc) internal {
        btcOracle.setPrice(btc);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(btc);
    }

    function _queueFullRedemption() internal {
        vm.startPrank(alice);
        down.approve(address(vault), 899.1e18);
        vault.queueRedemption(899.1e18);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refresh(90_000 * PRICE);
    }

    /// The A1 exploit, closed: full exit at an unchanged price pays
    /// 89,910, the retained US$ 90 fee sweeps to insurance, NAV and
    /// short are zero, and bob's dust deposit mints at ~US$ 100, not
    /// at the US$ 190.19 the captured residual used to produce.
    function testResiduoOrfaoVarreParaSeguroENaoEhCapturado() public {
        _queueFullRedemption();
        vault.settleEpoch(1);

        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertApproxEqAbs(usdc.balanceOf(alice) - before, 89_910 * USDC6, 1, "payout 89,910 less floor dust");
        assertEq(down.totalSupply(), 0);
        assertEq(vault.navUsd(), 0, "no holders, no NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "no holders, no short");
        assertApproxEqAbs(vault.insuranceFundUsd(), 90 * USD, 2e12, "retained fee swept to insurance");

        vm.startPrank(bob);
        usdc.approve(address(vault), 100 * USDC6);
        vault.queueDeposit(100 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refresh(90_000 * PRICE);
        vault.settleEpoch(2);
        vm.prank(bob);
        vault.claim(2);
        assertEq(down.balanceOf(bob), 0.999e18);
        assertEq(vault.navUsd(), int256(100 * USD), "new cycle NAV is only bob's money");
        assertApproxEqAbs(vault.downPriceUsd(), 100.1e18, 1e15, "price ~100.10, not 190.19");
        assertApproxEqAbs(vault.insuranceFundUsd(), 90 * USD, 2e12, "insurance untouched by the new cycle");
    }

    /// Same sweep on the async maker path: phase 1 empties the vault,
    /// sweeps the residual and targets a zero short.
    function testResiduoOrfaoVarreNoCaminhoAssincrono() public {
        _queueFullRedemption();
        vault.beginEpochSettlement(1);
        assertEq(down.totalSupply(), 0);
        assertEq(vault.navUsd(), 0);
        assertApproxEqAbs(vault.insuranceFundUsd(), 90 * USD, 2e12);
        vm.warp(block.timestamp + 1 hours); // maker leash expires
        _refresh(90_000 * PRICE);
        assertTrue(adapter.advanceExecution());
        vault.finalizeEpochSettlement(1);
        assertEq(adapter.shortNotionalUsd(), 0);
        // The taker fee on closing the orphan short (4.5 bps of
        // US$ 90,000 = US$ 40.50) lands after the sweep as a negative
        // residual; the next empty settlement absorbs it from
        // insurance instead of leaving debt for a future depositor.
        vm.warp(block.timestamp + 7 days);
        _refresh(90_000 * PRICE);
        vault.settleEpoch(2);
        assertEq(vault.navUsd(), 0);
        assertApproxEqAbs(vault.insuranceFundUsd(), 49.5e18, 2e12);
        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertApproxEqAbs(usdc.balanceOf(alice) - before, 89_910 * USDC6, 1, "payout 89,910 less floor dust");
    }
}
