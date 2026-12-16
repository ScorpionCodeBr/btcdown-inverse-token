// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title Total redemption after a profitable fall (regression)
/// @notice The AI human-use pass and adversarial re-verification
///         (2026-12-15) found that redeeming ALL DOWN after BTC halved
///         could not settle: NAV was US$ 135,000 but only US$ 90,000 of
///         mock tokens existed, because the mock venue credited
///         realized PnL to the margin bucket without any counterparty
///         paying it in tokens. The emulated venue now settles realized
///         PnL/funding/fees in mock tokens against a labelled
///         counterparty, so the margin bucket is token-backed and the
///         full exit pays. This test is that exact flow, plus the
///         mirror loss flow paying the counterparty.
contract TotalRedemptionAfterProfitTest is Test {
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
            1 hours, 0, 100 * USD, 1000, 100, 10 * USD, 500
        );
        adapter = new MockLazyPerpAdapter(address(vault), 10 * USD, 500);
        adapter.setCollateral(address(usdc));
        adapter.setCollateralOracle(address(usdcOracle));
        adapter.setMarkPrice(90_000 * PRICE);
        vault.setAdapter(address(adapter));
        down.setVault(address(vault));
        usdc.mint(alice, 1_000_000 * USDC6);

        vm.startPrank(alice);
        usdc.approve(address(vault), 90_000 * USDC6);
        vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refresh(90_000 * PRICE);
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
        assertEq(down.balanceOf(alice), 900 * USD);
    }

    function _refresh(uint256 btc) internal {
        btcOracle.setPrice(btc);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(btc);
    }

    /// BTC halves (NAV 90k -> 135k, DOWN 100 -> 150), alice redeems
    /// everything: settlement must succeed and pay the full 135,000 —
    /// the 45,000 profit is counterparty money, not new deposits.
    function testTotalRedemptionAfterProfitSettlesAndPays() public {
        vm.startPrank(alice);
        down.approve(address(vault), 900 * USD);
        vault.queueRedemption(900 * USD);
        vm.stopPrank();

        vm.warp(block.timestamp + 7 days);
        _refresh(45_000 * PRICE);
        assertEq(vault.navUsd(), int256(135_000 * USD));
        vault.settleEpoch(1); // reverted ERC20InsufficientBalance before the fix

        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertEq(usdc.balanceOf(alice) - before, 135_000 * USDC6);
        assertEq(down.totalSupply(), 0);
        assertEq(adapter.shortNotionalUsd(), 0);
        // Margin bucket is token-backed: nothing phantom remains.
        assertEq(usdc.balanceOf(address(adapter)), adapter.marginUsd() / 1e12);
    }

    /// Mirror: BTC rises 50% (NAV 90k -> 45k), total redemption pays
    /// 45,000 and the 45,000 loss leaves to the counterparty sink
    /// instead of stranding as phantom margin.
    function testTotalRedemptionAfterLossPaysCounterparty() public {
        vm.startPrank(alice);
        down.approve(address(vault), 900 * USD);
        vault.queueRedemption(900 * USD);
        vm.stopPrank();

        vm.warp(block.timestamp + 7 days);
        _refresh(135_000 * PRICE);
        assertEq(vault.navUsd(), int256(45_000 * USD));
        vault.settleEpoch(1);

        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertEq(usdc.balanceOf(alice) - before, 45_000 * USDC6);
        assertEq(down.totalSupply(), 0);
        assertEq(usdc.balanceOf(adapter.COUNTERPARTY()), 45_000 * USDC6);
        assertEq(usdc.balanceOf(address(adapter)), adapter.marginUsd() / 1e12);
    }
}
