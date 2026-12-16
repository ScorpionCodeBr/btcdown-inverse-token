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

/// @notice Opt-in exit swap (REDESIGN §5, scenario 26): the stablecoin
///         claim stays the default and the default payout asset stays
///         the owner's open sub-decision; `claimInBtc` swaps the payout
///         through an emulated router at the redeemer's cost (100 bps
///         scenario-26 stress impact, set explicitly here).
contract ExitSwapTest is Test {
    MockUSDC internal usdc;
    MockWBTC internal wbtc;
    BTCDown internal down;
    MockOracle internal btcOracle;
    MockOracle internal usdcOracle;
    BTCDownVaultV2 internal vault;
    MockLazyPerpAdapter internal adapter;
    MockExitSwap internal swap;
    address internal alice = address(0xA11CE);
    uint256 internal constant USD = 1e18;
    uint256 internal constant PRICE = 1e8;
    uint256 internal constant USDC6 = 1e6;
    uint256 internal constant BTC8 = 1e8;

    function setUp() public {
        usdc = new MockUSDC();
        wbtc = new MockWBTC();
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
        swap = new MockExitSwap(address(usdc), address(wbtc), address(btcOracle), address(usdcOracle));
        swap.setImpactBps(100); // scenario-26 stress, not a venue quote
        wbtc.mint(address(swap), 10 * BTC8);
        usdc.mint(alice, 1_000_000 * USDC6);
        vm.startPrank(alice);
        usdc.approve(address(vault), type(uint256).max);
        down.approve(address(vault), type(uint256).max);
        vm.stopPrank();
    }

    function _refresh() internal {
        btcOracle.setPrice(90_000 * PRICE);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(90_000 * PRICE);
    }

    /// Bootstrap 90k, then queue a 450 DOWN redemption settling epoch 1
    /// at ~US$ 100.10: payout ~US$ 45,000 of stablecoin.
    function _settledRedemption() internal {
        vm.prank(alice);
        vault.queueDeposit(90_000 * USDC6);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0); // 899.1 DOWN
        vm.prank(alice);
        vault.queueRedemption(450 * USD);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(1);
    }

    /// Unwired router: BTC claim reverts, stablecoin claim (the
    /// unchanged default) still pays.
    function testUnsetRouterStablecoinDefault() public {
        _settledRedemption();
        assertEq(vault.exitSwapQuote(1, alice), 0);
        vm.prank(alice);
        vm.expectRevert(BTCDownVaultV2.ExitSwapNotSet.selector);
        vault.claimInBtc(1, 0);
        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertApproxEqAbs(usdc.balanceOf(alice) - before, 45_000 * USDC6, USDC6);
        assertEq(wbtc.balanceOf(alice), 0);
    }

    /// Opt-in: ~US$ 45,000 at BTC 90k minus 100 bps impact = 0.495 BTC,
    /// borne by the redeemer; the vault NAV does not move on the claim.
    function testClaimInBtcPaysNetOfImpact() public {
        vault.setExitSwap(address(swap), address(wbtc));
        _settledRedemption();
        uint256 quote = vault.exitSwapQuote(1, alice);
        assertApproxEqAbs(quote, 495 * BTC8 / 1000, BTC8 / 1000);
        int256 navBefore = vault.navUsd();
        vm.prank(alice);
        vault.claimInBtc(1, quote);
        assertEq(wbtc.balanceOf(alice), quote);
        assertEq(vault.navUsd(), navBefore);
        assertTrue(vault.claimed(1, alice));
    }

    /// minBtcOut above the quote reverts and does not consume the
    /// claim; a satisfiable bound then succeeds.
    function testSlippageBoundProtectsClaim() public {
        vault.setExitSwap(address(swap), address(wbtc));
        _settledRedemption();
        uint256 quote = vault.exitSwapQuote(1, alice);
        vm.prank(alice);
        vm.expectRevert(
            abi.encodeWithSelector(MockExitSwap.SlippageExceeded.selector, quote, quote + 1)
        );
        vault.claimInBtc(1, quote + 1);
        assertFalse(vault.claimed(1, alice));
        vm.prank(alice);
        vault.claimInBtc(1, quote);
        assertEq(wbtc.balanceOf(alice), quote);
    }

    /// Wiring guards: owner only, zero addresses, 8-decimal BTC token,
    /// locked after the first set.
    function testSetExitSwapGuards() public {
        vm.prank(alice);
        vm.expectRevert();
        vault.setExitSwap(address(swap), address(wbtc));
        vm.expectRevert(BTCDownVaultV2.ZeroAddress.selector);
        vault.setExitSwap(address(0), address(wbtc));
        vm.expectRevert(BTCDownVaultV2.WrongDecimals.selector);
        vault.setExitSwap(address(swap), address(usdc)); // 6 dec, not BTC
        vault.setExitSwap(address(swap), address(wbtc));
        vm.expectRevert(BTCDownVaultV2.ExitSwapAlreadySet.selector);
        vault.setExitSwap(address(swap), address(wbtc));
    }

    /// Emulated venue honesty: stale marks and thin inventory revert
    /// (claim stays open), and a depegged q cuts the BTC out.
    function testVenueStaleInventoryAndDepeg() public {
        vault.setExitSwap(address(swap), address(wbtc));
        _settledRedemption();
        uint256 quote = vault.exitSwapQuote(1, alice);

        usdcOracle.setPrice(87 * PRICE / 100); // scenario-25 depeg
        // The payout units were fixed at the settlement snapshot; a
        // later depeg cannot gross them up beyond the booked reserve.
        // The same units are simply worth 13% less BTC at the swap.
        uint256 depegQuote = vault.exitSwapQuote(1, alice);
        assertApproxEqAbs(depegQuote, quote * 87 / 100, 2);
        usdcOracle.setPrice(1 * PRICE);

        vm.warp(block.timestamp + 1 hours + 1); // marks go stale
        assertEq(vault.exitSwapQuote(1, alice), 0);
        vm.prank(alice);
        vm.expectRevert(MockExitSwap.StalePrice.selector);
        vault.claimInBtc(1, 0);
        assertFalse(vault.claimed(1, alice));
        _refresh();

        // Drain inventory below the quote: swap reverts, claim open,
        // stablecoin default still available afterwards.
        vm.prank(address(swap));
        wbtc.transfer(address(0xdead), 10 * BTC8 - quote + 1);
        vm.prank(alice);
        vm.expectRevert(
            abi.encodeWithSelector(
                MockExitSwap.InsufficientInventory.selector, quote, quote - 1
            )
        );
        vault.claimInBtc(1, 0);
        assertFalse(vault.claimed(1, alice));
        vm.prank(alice);
        vault.claim(1);
    }

    /// Same-epoch deposit + redemption: minted DOWN is delivered as
    /// DOWN while only the payout swaps into BTC.
    function testMixedClaimDeliversDownAndBtc() public {
        vault.setExitSwap(address(swap), address(wbtc));
        vm.prank(alice);
        vault.queueDeposit(90_000 * USDC6);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0);
        vm.startPrank(alice);
        vault.queueDeposit(9_000 * USDC6);
        vault.queueRedemption(90 * USD);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(1);
        uint256 downBefore = down.balanceOf(alice);
        uint256 quote = vault.exitSwapQuote(1, alice);
        assertGt(quote, 0);
        vm.prank(alice);
        vault.claimInBtc(1, quote);
        assertGt(down.balanceOf(alice), downBefore);
        assertEq(wbtc.balanceOf(alice), quote);
    }

    /// Deposit-only epoch: there is no stablecoin payout to swap, so a
    /// BTC claim reverts NoPayoutToSwap without consuming the claim,
    /// and the plain claim still delivers the minted DOWN.
    function testClaimInBtcWithoutPayoutReverts() public {
        vault.setExitSwap(address(swap), address(wbtc));
        vm.prank(alice);
        vault.queueDeposit(90_000 * USDC6);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(0);
        assertEq(vault.exitSwapQuote(0, alice), 0);
        vm.prank(alice);
        vm.expectRevert(BTCDownVaultV2.NoPayoutToSwap.selector);
        vault.claimInBtc(0, 0);
        assertFalse(vault.claimed(0, alice));
        vm.prank(alice);
        vault.claim(0);
        assertGt(down.balanceOf(alice), 0);
        assertEq(wbtc.balanceOf(alice), 0);
    }

    /// Impact guard: an impact at or above 100% would zero (or invert)
    /// every BTC payout, so setImpactBps reverts InvalidImpact and
    /// leaves the configured haircut untouched; 9,999 bps is accepted
    /// and the quote keeps exactly the remaining 1 bp.
    function testInvalidImpactRevertsAndQuoteKeepsRemainder() public {
        assertEq(swap.impactBps(), 100);
        vm.expectRevert(MockExitSwap.InvalidImpact.selector);
        swap.setImpactBps(10_000);
        vm.expectRevert(MockExitSwap.InvalidImpact.selector);
        swap.setImpactBps(25_000);
        assertEq(swap.impactBps(), 100);
        assertEq(swap.quoteBtcOut(90_000 * USDC6), 99_000_000); // 0.99 BTC
        swap.setImpactBps(9_999);
        assertEq(swap.quoteBtcOut(90_000 * USDC6), 10_000); // 0.0001 BTC
        swap.setImpactBps(100);
        assertEq(swap.quoteBtcOut(90_000 * USDC6), 99_000_000);
    }
}
