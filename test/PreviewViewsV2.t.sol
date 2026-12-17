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

    /// queueEpoch() is the runbook view a user reads before signing:
    /// it must announce the epoch the request actually lands in, with
    /// the rollover exactly at the cutoff second (anti-gaming: a
    /// request inside the cutoff hour is never priced in the closing
    /// epoch), and rejoin currentEpoch() once that epoch opens.
    function testQueueEpochAnunciaEpocaDoPedidoNaFronteiraDoCutoff() public {
        assertEq(vault.currentEpoch(), 0, "epoch 0 open");
        assertEq(vault.queueEpoch(), 0, "queue lands in epoch 0");

        uint256 cutoffAt = vault.epochEnd(0) - vault.cutoffSeconds();
        vm.warp(cutoffAt - 1);
        assertEq(vault.queueEpoch(), 0, "one second before cutoff still epoch 0");

        vm.warp(cutoffAt);
        assertEq(vault.currentEpoch(), 0, "epoch 0 still closing");
        assertEq(vault.queueEpoch(), 1, "at the cutoff second the queue rolls to epoch 1");

        vm.startPrank(alice);
        usdc.approve(address(vault), 1_000 * USDC6);
        uint256 landed = vault.queueDeposit(1_000 * USDC6);
        vm.stopPrank();
        assertEq(landed, 1, "deposit lands in the announced epoch");
        assertEq(vault.queuedDeposit(1, alice), 1_000 * USDC6, "escrow booked in epoch 1");
        assertEq(vault.queuedDeposit(0, alice), 0, "nothing priced in the closing epoch");

        vm.warp(vault.epochEnd(0));
        assertEq(vault.currentEpoch(), 1, "epoch 1 open");
        assertEq(vault.queueEpoch(), 1, "queue rejoins the open epoch");
    }

    /// Published constants and the epoch anchor are what integrators and
    /// the runbook read to schedule around the weekly batch; pin them so a
    /// silent edit cannot move the epoch length, the 1% oracle pause, the
    /// 0.1% fee cap or the anchor the epochs count from.
    function testConstantesPublicadasEAnchorDaEpoca() public {
        assertEq(vault.EPOCH_LENGTH(), 7 days, "weekly batch epoch");
        assertEq(vault.MAX_DIVERGENCE_BPS(), 100, "oracle pause above 1% divergence");
        assertEq(vault.MAX_FEE_BPS(), 10, "fee cap 0.1%, top of the 0.05%-0.1% band");
        assertEq(vault.MAX_PRICE_AGE(), 1 hours, "oracle price max age");
        assertEq(vault.RESTATEMENT_GRACE(), 24 hours, "restatement grace");

        uint256 anchor = vault.anchor();
        assertEq(anchor, block.timestamp, "anchor is the deploy second");
        assertEq(vault.epochEnd(0), anchor + vault.EPOCH_LENGTH(), "epoch 0 ends one week after anchor");
        assertEq(vault.currentEpoch(), 0, "epoch 0 at anchor");

        vm.warp(anchor + vault.EPOCH_LENGTH() - 1);
        assertEq(vault.currentEpoch(), 0, "last second of epoch 0");
        vm.warp(anchor + vault.EPOCH_LENGTH());
        assertEq(vault.currentEpoch(), 1, "epoch 1 opens exactly at anchor + EPOCH_LENGTH");
    }

    /// The adopted stop-only thresholds (docs/OWNER_DECISIONS.md #1) are
    /// the product's earn-in-the-fall / stop-in-the-rise rule. Only four
    /// of the seventeen fields were ever asserted, so a silent edit to
    /// the reversal exit, the minimum fall, the re-entry drop or the
    /// 4-week clock would ship unnoticed. Pin every field to the
    /// recorded decision.
    function testParametrosAdotadosTravadosCampoACampo() public view {
        BTCDownVaultV2.IntelligenceParams memory p = vault.adoptedIntelligenceParams();
        // No take-profit cut: falls of 10/20/30% keep full 1x exposure.
        assertEq(p.tp1FallBps, 1000, "tp1 fall 10%");
        assertEq(p.tp1ExposureBps, 10_000, "tp1 cuts nothing");
        assertEq(p.tp2FallBps, 2000, "tp2 fall 20%");
        assertEq(p.tp2ExposureBps, 10_000, "tp2 cuts nothing");
        assertEq(p.tp3FallBps, 3000, "tp3 fall 30%");
        assertEq(p.tp3ExposureBps, 10_000, "tp3 cuts nothing");
        // Adverse rise from entry: +10% halves, +20% exits.
        assertEq(p.adverse1RiseBps, 1000, "adverse1 +10%");
        assertEq(p.adverse1ExposureBps, 5000, "adverse1 to 50%");
        assertEq(p.adverse2RiseBps, 2000, "adverse2 +20%");
        assertEq(p.adverse2ExposureBps, 0, "adverse2 exits");
        // Rebound from the trough, only after a fall of at least 10%.
        assertEq(p.reversalMinFallBps, 1000, "reversal needs >=10% fall first");
        assertEq(p.reversal1ReboundBps, 750, "rebound1 +7.5%");
        assertEq(p.reversal1ExposureBps, 5000, "rebound1 to 50%");
        assertEq(p.reversal2ReboundBps, 1500, "rebound2 +15%");
        assertEq(p.reversal2ExposureBps, 0, "rebound2 exits");
        // Re-entry: 2% below the reversal-cut trough, or 4 weeks.
        assertEq(p.reentryDropBps, 200, "trend resumption 2% below trough");
        assertEq(p.reentryWeeks, 4, "4-week time re-entry");
    }
}
