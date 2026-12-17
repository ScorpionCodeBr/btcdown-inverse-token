// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/interfaces/ILazyPerpAdapter.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title MockLazyPerpAdapter tests (Foundry)
/// @notice Pins the lazy-settlement semantics of `docs/LAZY_SETTLEMENT.md`
///         §§1–3 and §6 against the mock: NAV invariance under pure bucket
///         moves (funding credit, partial-decrease realization, fee
///         deduction), delta computed from the actual notional, dust
///         no-op, and the emergency close settling funding exactly once.
///         Fixtures are the spec's §3 worked examples (NAV US$ 90,000,
///         short 1 BTC opened at BTC US$ 90,000, 1x target).
///         Run with: forge test
contract MockLazyPerpAdapterTest is Test {
    /// Mirror of the adapter event for expectEmit (same signature).
    event InsolventCloseWriteDown(uint256 writeDownUsd, uint256 marginBeforeUsd);

    MockLazyPerpAdapter internal adapter;

    address internal vaultAddr = address(0xBEEF);
    uint256 internal constant USD = 1e18;
    uint256 internal constant PRICE = 1e8;

    function setUp() public {
        // Dust US$ 10, maintenance 5% of notional (mock parameters, stated).
        adapter = new MockLazyPerpAdapter(vaultAddr, 10 * USD, 500);
        adapter.depositMargin(90_000 * USD);
        adapter.setMarkPrice(90_000 * PRICE);
        vm.prank(vaultAddr);
        adapter.resizeShort(90_000 * USD); // open 1 BTC short at 90,000 (1x)
    }

    /// @dev The NAV identity of the spec §1, read from the buckets. Vault
    ///      cash is zero in these fixtures, so margin is the whole
    ///      collateral bucket.
    function _navUsd() internal view returns (int256) {
        (uint256 mark,) = adapter.markPrice();
        return int256(adapter.marginUsd()) + adapter.unrealizedPnlUsd(mark) + adapter.accruedFundingUsd()
            - int256(adapter.pendingFeesUsd());
    }

    function testAberturaUmBtcUmX() public view {
        assertEq(adapter.shortSizeBtc(), 1 * USD);
        assertEq(adapter.entryPrice(), 90_000 * PRICE);
        assertEq(adapter.shortNotionalUsd(), 90_000 * USD);
        assertEq(_navUsd(), int256(90_000 * USD));
        // PnL cross-check of spec §2: size * (entry - mark) == unrealized.
        (uint256 mark,) = adapter.markPrice();
        int256 crossCheck = (int256(adapter.shortSizeBtc()) * (int256(adapter.entryPrice()) - int256(mark))) / 1e8;
        assertEq(crossCheck, adapter.unrealizedPnlUsd(mark));
    }

    /// Spec §3, BTC halves: resize up trades only the +US$ 90,000 delta,
    /// entry re-weights to US$ 60,000, unrealized PnL stays +US$ 45,000,
    /// nothing is realized and the NAV stays US$ 135,000.
    function testQueda50ResizeSoDeltaSemRealizar() public {
        adapter.setMarkPrice(45_000 * PRICE);
        assertEq(adapter.unrealizedPnlUsd(45_000 * PRICE), int256(45_000 * USD));
        assertEq(adapter.shortNotionalUsd(), 45_000 * USD);
        assertEq(_navUsd(), int256(135_000 * USD));

        vm.prank(vaultAddr);
        uint256 orderId = adapter.resizeShort(135_000 * USD);
        assertGt(orderId, 0);
        assertEq(adapter.shortSizeBtc(), 3 * USD);
        assertEq(adapter.entryPrice(), 60_000 * PRICE);
        assertEq(adapter.unrealizedPnlUsd(45_000 * PRICE), int256(45_000 * USD));
        assertEq(adapter.marginUsd(), 90_000 * USD); // nothing realized
        assertEq(adapter.shortNotionalUsd(), 135_000 * USD);
        assertEq(_navUsd(), int256(135_000 * USD));
    }

    /// Spec §3, BTC rises 50%: resize down closes 2/3, realized -US$ 30,000
    /// moves to margin (90,000 -> 60,000), the remaining 1/3 BTC keeps the
    /// US$ 90,000 entry and -US$ 15,000 unrealized, NAV stays US$ 45,000.
    function testAlta50ResizeRealizaProRata() public {
        adapter.setMarkPrice(135_000 * PRICE);
        assertEq(adapter.unrealizedPnlUsd(135_000 * PRICE), -int256(45_000 * USD));
        assertEq(_navUsd(), int256(45_000 * USD));

        vm.prank(vaultAddr);
        adapter.resizeShort(45_000 * USD);
        assertApproxEqAbs(adapter.shortSizeBtc(), USD / 3, 1e12);
        assertEq(adapter.entryPrice(), 90_000 * PRICE); // remainder unchanged
        assertApproxEqAbs(adapter.marginUsd(), 60_000 * USD, 1e12);
        assertApproxEqAbs(adapter.unrealizedPnlUsd(135_000 * PRICE), -int256(15_000 * USD), 1e12);
        assertApproxEqAbs(_navUsd(), int256(45_000 * USD), 1e12);
    }

    /// Spec §§1/3: +US$ 900 funding reads NAV US$ 90,900 on accrual and the
    /// same US$ 90,900 after the venue credits it to margin — credited
    /// funding is never also reported as accrued (double-count guard).
    function testFundingCreditadoNaoContaDuasVezes() public {
        adapter.accrueFunding(int256(900 * USD));
        assertEq(_navUsd(), int256(90_900 * USD));
        adapter.creditFunding();
        assertEq(adapter.marginUsd(), 90_900 * USD);
        assertEq(adapter.accruedFundingUsd(), 0);
        assertEq(_navUsd(), int256(90_900 * USD));
    }

    /// Spec §1: a pending fee lowers the NAV once; deducting it from margin
    /// moves buckets and does not lower the NAV a second time.
    function testTaxaDeduzidaNaoContaDuasVezes() public {
        adapter.addPendingFee(100 * USD);
        assertEq(_navUsd(), int256(89_900 * USD));
        adapter.deductPendingFee();
        assertEq(adapter.marginUsd(), 89_900 * USD);
        assertEq(adapter.pendingFeesUsd(), 0);
        assertEq(_navUsd(), int256(89_900 * USD));
    }

    /// Spec §3: a delta within the dust threshold is success with no order.
    function testDeltaDustEhNoOp() public {
        vm.prank(vaultAddr);
        uint256 orderId = adapter.resizeShort(90_005 * USD); // delta US$ 5 <= dust US$ 10
        assertEq(orderId, 0);
        assertEq(adapter.shortSizeBtc(), 1 * USD);
        assertEq(adapter.pendingOrder().orderId, 0);
    }

    /// Spec §§3/5: after a partial move toward the target, the next resize
    /// recomputes the delta from the actual notional, not the old target.
    function testDeltaRecalculadoDoNocionalReal() public {
        adapter.setMarkPrice(45_000 * PRICE); // actual notional now 45,000
        vm.prank(vaultAddr);
        adapter.resizeShort(90_000 * USD); // partial: adds 1 BTC at 45,000
        assertEq(adapter.shortSizeBtc(), 2 * USD);
        assertEq(adapter.entryPrice(), 67_500 * PRICE);
        vm.prank(vaultAddr);
        adapter.resizeShort(135_000 * USD); // delta from actual 90,000
        assertEq(adapter.shortSizeBtc(), 3 * USD);
        assertEq(adapter.entryPrice(), 60_000 * PRICE);
        assertEq(_navUsd(), int256(135_000 * USD));
    }

    /// Spec §§3/6: emergency close realizes PnL and funding exactly once,
    /// deducts pending fees, zeroes the buckets, and is idempotent.
    function testCloseAllLiquidaUmaVezSo() public {
        adapter.setMarkPrice(45_000 * PRICE);
        adapter.accrueFunding(int256(900 * USD));
        adapter.addPendingFee(100 * USD);
        assertEq(_navUsd(), int256(135_800 * USD));

        vm.prank(vaultAddr);
        (int256 pnl, int256 funding) = adapter.closeAll();
        assertEq(pnl, int256(45_000 * USD));
        assertEq(funding, int256(900 * USD));
        assertEq(adapter.marginUsd(), 135_800 * USD);
        assertEq(adapter.shortSizeBtc(), 0);
        assertEq(adapter.entryPrice(), 0);
        assertEq(adapter.accruedFundingUsd(), 0);
        assertEq(adapter.pendingFeesUsd(), 0);
        assertEq(_navUsd(), int256(135_800 * USD));

        vm.prank(vaultAddr);
        (int256 pnl2, int256 funding2) = adapter.closeAll();
        assertEq(pnl2, 0);
        assertEq(funding2, 0);
        assertEq(adapter.marginUsd(), 135_800 * USD);
    }

    /// Insolvent close (AI re-verification non-blocking finding,
    /// 2026-12-16): funding owed past the margin (NAV -US$ 10,000) used
    /// to revert `InsufficientMargin`, leaving the short open in a dead
    /// vault to "revive" on a later fall. The close now caps the cash
    /// settlement at the posted margin, writes down the US$ 10,000
    /// excess with an event, returns the full funding truthfully, and
    /// terminates: size/funding/fees zero, margin zero, idempotent,
    /// and a later -50% fall revives nothing.
    function testCloseAllInsolventePorFundingTerminaComWriteDown() public {
        adapter.accrueFunding(-int256(100_000 * USD));
        assertEq(_navUsd(), -int256(10_000 * USD));

        vm.expectEmit(false, false, false, true, address(adapter));
        emit InsolventCloseWriteDown(10_000 * USD, 90_000 * USD);
        vm.prank(vaultAddr);
        (int256 pnl, int256 funding) = adapter.closeAll();
        assertEq(pnl, 0);
        assertEq(funding, -int256(100_000 * USD)); // full amount, not capped
        assertEq(adapter.marginUsd(), 0);
        assertEq(adapter.collateralBucketUsd(), 0);
        assertEq(adapter.shortSizeBtc(), 0);
        assertEq(adapter.accruedFundingUsd(), 0);
        assertEq(_navUsd(), 0);

        adapter.setMarkPrice(45_000 * PRICE); // no revival of a dead vault
        assertEq(_navUsd(), 0);
        vm.prank(vaultAddr);
        (int256 pnl2, int256 funding2) = adapter.closeAll();
        assertEq(pnl2, 0);
        assertEq(funding2, 0);
        assertEq(adapter.marginUsd(), 0);
    }

    /// Same terminality on a price jump: BTC +110% in one move makes the
    /// 1x short owe US$ 99,000 against US$ 90,000 margin; the emergency
    /// close writes down US$ 9,000 instead of reverting whole.
    function testCloseAllInsolventePorSaltoDePrecoTermina() public {
        adapter.setMarkPrice(189_000 * PRICE); // +110% from 90,000
        assertEq(_navUsd(), -int256(9_000 * USD));

        vm.expectEmit(false, false, false, true, address(adapter));
        emit InsolventCloseWriteDown(9_000 * USD, 90_000 * USD);
        vm.prank(vaultAddr);
        (int256 pnl, int256 funding) = adapter.closeAll();
        assertEq(pnl, -int256(99_000 * USD));
        assertEq(funding, 0);
        assertEq(adapter.marginUsd(), 0);
        assertEq(adapter.shortSizeBtc(), 0);
        assertEq(_navUsd(), 0);
    }

    /// Available margin reads maintenance, not the NAV (spec §§2/4):
    /// equity US$ 90,000, maintenance 5% of US$ 90,000 = US$ 4,500.
    function testMargemDisponivelDescontaManutencao() public view {
        assertEq(adapter.availableMarginUsd(), 85_500 * USD);
    }

    function testSomenteVaultRedimensionaEFecha() public {
        vm.expectRevert(MockLazyPerpAdapter.OnlyVault.selector);
        adapter.resizeShort(45_000 * USD);
        vm.expectRevert(MockLazyPerpAdapter.OnlyVault.selector);
        adapter.closeAll();
    }

    function testConstrutorComEnderecoZeroReverte() public {
        vm.expectRevert(MockLazyPerpAdapter.ZeroAddress.selector);
        new MockLazyPerpAdapter(address(0), 10 * USD, 500);
    }

    /// Margin cash guards (post-v1.0 hardening): before the collateral
    /// token is wired, deposit/withdraw of margin revert
    /// `CollateralNotSet` instead of moving phantom units; once wired,
    /// withdrawing above `availableMarginUsd` reverts
    /// `WithdrawAboveAvailable` and moves nothing, while withdrawing
    /// exactly the available amount returns every unit to the vault.
    function testSaqueMargemAcimaDoDisponivelReverte() public {
        MockLazyPerpAdapter fresh = new MockLazyPerpAdapter(vaultAddr, 10 * USD, 500);
        vm.startPrank(vaultAddr);
        vm.expectRevert(MockLazyPerpAdapter.CollateralNotSet.selector);
        fresh.depositMarginUsd(90_000 * USD);
        vm.expectRevert(MockLazyPerpAdapter.CollateralNotSet.selector);
        fresh.withdrawMarginUsd(90_000 * USD);
        vm.stopPrank();

        MockUSDC usdc = new MockUSDC();
        fresh.setCollateral(address(usdc));
        usdc.mint(vaultAddr, 90_000 * 1e6);
        vm.startPrank(vaultAddr);
        usdc.approve(address(fresh), 90_000 * 1e6);
        fresh.depositMarginUsd(90_000 * USD);
        assertEq(fresh.marginUsd(), 90_000 * USD);
        assertEq(fresh.availableMarginUsd(), 90_000 * USD); // no short, no maintenance
        assertEq(usdc.balanceOf(vaultAddr), 0);

        vm.expectRevert(MockLazyPerpAdapter.WithdrawAboveAvailable.selector);
        fresh.withdrawMarginUsd(90_001 * USD);
        assertEq(fresh.marginUsd(), 90_000 * USD); // nothing moved
        assertEq(usdc.balanceOf(vaultAddr), 0);

        fresh.withdrawMarginUsd(90_000 * USD);
        vm.stopPrank();
        assertEq(fresh.marginUsd(), 0);
        assertEq(usdc.balanceOf(vaultAddr), 90_000 * 1e6);
    }

    /// Zero-mark guards (post-v1.0 hardening): with a maker order open, a
    /// venue outage reporting mark 0 must not panic `pendingOrder()` —
    /// the vault gate/crank read it every pass — and both write paths
    /// refuse to trade at a zero mark (`ZeroMarkPrice`), moving nothing.
    /// Once a real mark returns, the pending size is reported again.
    function testMarkZeroNaoTravaPendingOrderNemNegocia() public {
        vm.prank(vaultAddr);
        uint256 id = adapter.placeMakerResize(180_000 * USD, true);
        assertGt(id, 0);
        assertGt(adapter.pendingOrder().sizeBtc, 0);

        adapter.setMarkPrice(0);
        ILazyPerpAdapter.PendingOrder memory pending = adapter.pendingOrder();
        assertEq(pending.orderId, id); // still readable, no div-by-zero panic
        assertEq(pending.sizeBtc, 0);

        vm.startPrank(vaultAddr);
        vm.expectRevert(MockLazyPerpAdapter.ZeroMarkPrice.selector);
        adapter.resizeShort(45_000 * USD);
        vm.expectRevert(MockLazyPerpAdapter.ZeroMarkPrice.selector);
        adapter.placeMakerResize(45_000 * USD, false);
        vm.stopPrank();
        assertEq(adapter.shortSizeBtc(), 1 * USD); // nothing traded
        assertEq(adapter.marginUsd(), 90_000 * USD);

        adapter.setMarkPrice(90_000 * PRICE);
        assertGt(adapter.pendingOrder().sizeBtc, 0); // size reported again
    }

    /// Partial bucket moves past the margin fail closed (post-v1.0
    /// hardening): only the full insolvent close caps at the posted
    /// margin with a write-down; a funding credit, a fee deduction or a
    /// bucket skew that would take margin/bucket below zero reverts
    /// `InsufficientMargin` and moves nothing — the accrued/pending
    /// amounts survive for a later, covered settlement. The exact-
    /// margin boundary settles to zero.
    function testMovimentoParcialAlemDaMargemReverteSemMover() public {
        // Funding owed past the margin: credit reverts, accrual survives;
        // once covered to exactly the margin, the credit zeroes it.
        adapter.accrueFunding(-int256(100_000 * USD));
        vm.expectRevert(MockLazyPerpAdapter.InsufficientMargin.selector);
        adapter.creditFunding();
        assertEq(adapter.marginUsd(), 90_000 * USD);
        assertEq(adapter.collateralBucketUsd(), 90_000 * USD);
        assertEq(adapter.accruedFundingUsd(), -int256(100_000 * USD));
        adapter.accrueFunding(int256(10_000 * USD));
        adapter.creditFunding();
        assertEq(adapter.marginUsd(), 0);
        assertEq(adapter.collateralBucketUsd(), 0);
        assertEq(adapter.accruedFundingUsd(), 0);
    }

    function testTaxaAlemDaMargemReverteSemMover() public {
        adapter.addPendingFee(90_001 * USD);
        vm.expectRevert(MockLazyPerpAdapter.InsufficientMargin.selector);
        adapter.deductPendingFee();
        assertEq(adapter.marginUsd(), 90_000 * USD);
        assertEq(adapter.pendingFeesUsd(), 90_001 * USD); // survives
    }

    function testBucketAbaixoDaMargemBloqueiaDeducaoERecupera() public {
        // Skew below zero reverts; a bucket read below the margin makes
        // even a margin-covered fee deduction revert whole (margin
        // untouched), and restoring the bucket lets it settle.
        vm.expectRevert(MockLazyPerpAdapter.InsufficientMargin.selector);
        adapter.skewCollateralBucket(-int256(90_001 * USD));
        assertEq(adapter.collateralBucketUsd(), 90_000 * USD);
        adapter.skewCollateralBucket(-int256(80_000 * USD));
        assertEq(adapter.collateralBucketUsd(), 10_000 * USD);
        adapter.addPendingFee(20_000 * USD);
        vm.expectRevert(MockLazyPerpAdapter.InsufficientMargin.selector);
        adapter.deductPendingFee();
        assertEq(adapter.marginUsd(), 90_000 * USD); // rolled back
        assertEq(adapter.pendingFeesUsd(), 20_000 * USD);
        adapter.skewCollateralBucket(int256(80_000 * USD));
        adapter.deductPendingFee();
        assertEq(adapter.marginUsd(), 70_000 * USD);
        assertEq(adapter.collateralBucketUsd(), 70_000 * USD);
        assertEq(adapter.pendingFeesUsd(), 0);
    }

    /// @notice The fill-fraction hooks clamp at 10,000 bps: a venue can
    ///         fill less than the delta, never more. Unclamped, a 250%
    ///         resize hook would trade 2.5x the delta and overshoot the
    ///         1x target notional the vault priced, and a 250% maker
    ///         crank would blow past the resting order's target. The
    ///         taker-slippage hook is deliberately NOT clamped: values
    ///         above the 10 bps cap must stay representable so the
    ///         escalation path can refuse them (covered in
    ///         MakerExecution.t.sol); this test pins that asymmetry too.
    function testHooksDeFillClampamEmCemPorCento() public {
        adapter.setResizeFillBps(25_000);
        assertEq(adapter.resizeFillBps(), 10_000);
        vm.prank(vaultAddr);
        adapter.resizeShort(180_000 * USD);
        // Exactly the target: unclamped 250% of the +US$ 90,000 delta
        // would have landed at US$ 315,000.
        assertEq(adapter.shortNotionalUsd(), 180_000 * USD);

        adapter.setMakerFillBpsOnAdvance(25_000);
        assertEq(adapter.makerFillBpsOnAdvance(), 10_000);
        vm.prank(vaultAddr);
        adapter.placeMakerResize(171_000 * USD, true);
        adapter.advanceExecution();
        // One crank fills the whole -US$ 9,000 remainder at the resting
        // limit (2 bps off the mark, so within the US$ 10 dust band of
        // the target) and completes the order; it never overshoots.
        assertEq(adapter.pendingOrder().orderId, 0);
        assertApproxEqAbs(adapter.shortNotionalUsd(), 171_000 * USD, 10 * USD);

        adapter.setTakerSlippageBps(500);
        assertEq(adapter.takerSlippageBps(), 500); // not clamped, by design
    }
}
