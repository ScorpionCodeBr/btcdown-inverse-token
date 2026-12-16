// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title Preview views (hidden-client UX pass, 2026-12-16)
/// @notice A wallet/user must be able to see what a deposit mints, what
///         a redemption pays and what a claim delivers BEFORE signing,
///         without recomputing NAV/supply, the fee and the collateral
///         mark by hand. Previews priced "right now" are estimates
///         (settlement strikes its own snapshot); claimPreview is exact.
contract PreviewViewsV2Test is Test {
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
            address(usdc),
            address(down),
            address(btcOracle),
            address(usdcOracle),
            1 hours,
            10, // feeBps: shipped 0.10%
            100 * USD,
            1000,
            100,
            10 * USD,
            1000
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

    function _refresh(uint256 btc) internal {
        btcOracle.setPrice(btc);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(btc);
    }

    function _bootstrap() internal {
        vm.startPrank(alice);
        usdc.approve(address(vault), 90_000 * USDC6);
        vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refresh(90_000 * PRICE);
        vault.settleEpoch(0);
    }

    /// Empty vault: preview uses the initial US$ 100 price, fee applied:
    /// 90,000 USDC previews 899.1 DOWN, exactly what the claim pays.
    function testPreviewDepositMatchesBootstrapClaim() public {
        assertEq(vault.previewDeposit(90_000 * USDC6), 8991 * USD / 10, "899.1 DOWN preview");
        assertEq(vault.previewDeposit(0), 0, "zero previews zero");
        _bootstrap();
        (uint256 downAmt, uint256 payout) = vault.claimPreview(0, alice);
        assertEq(downAmt, 8991 * USD / 10, "claimPreview DOWN exact");
        assertEq(payout, 0, "no payout on a deposit claim");
        vm.prank(alice);
        vault.claim(0);
        assertEq(down.balanceOf(alice), downAmt, "claim pays the preview");
        (uint256 d2, uint256 p2) = vault.claimPreview(0, alice);
        assertEq(d2 + p2, 0, "already claimed previews zero");
        (uint256 d3, uint256 p3) = vault.claimPreview(0, bob);
        assertEq(d3 + p3, 0, "nothing queued previews zero");
        (uint256 d4, uint256 p4) = vault.claimPreview(7, alice);
        assertEq(d4 + p4, 0, "unsettled epoch previews zero");
    }

    /// After BTC halves, previews track the live price: redeeming all
    /// 899.1 DOWN previews about US$ 134,831 (the runbook number), and
    /// the settled claim pays the claimPreview to the unit.
    function testPreviewRedemptionAndClaimAfterFall() public {
        _bootstrap();
        vm.prank(alice);
        vault.claim(0);
        _refresh(45_000 * PRICE);
        uint256 preview = vault.previewRedemption(8991 * USD / 10);
        assertApproxEqAbs(preview, 134_865 * USDC6, USDC6, "preview ~134,865 USDC at live price");
        assertEq(vault.previewRedemption(0), 0, "zero previews zero");

        vm.startPrank(alice);
        down.approve(address(vault), 8991 * USD / 10);
        vault.queueRedemption(8991 * USD / 10);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refresh(45_000 * PRICE);
        vault.settleEpoch(1);
        (uint256 downAmt, uint256 payout) = vault.claimPreview(1, alice);
        assertEq(downAmt, 0, "no DOWN on a redemption claim");
        // Estimate, not a promise: settlement resize fees shave ~US$ 34
        // between the live-price preview and the struck payout.
        assertApproxEqAbs(payout, preview, 100 * USDC6, "claim near preview");
        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertEq(usdc.balanceOf(alice) - before, payout, "claim pays the preview");
    }
}
