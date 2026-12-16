// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/interfaces/IExitSwap.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";
import "../contracts/mocks/MockWBTC.sol";

/// @notice Router that pulls the collateral, returns minBtcOut and
///         delivers nothing (AI re-verification finding B2).
contract LyingExitSwap is IExitSwap {
    IERC20 internal collateral;

    constructor(address collateral_) {
        collateral = IERC20(collateral_);
    }

    function quoteBtcOut(uint256) external pure returns (uint256) {
        return 1e8;
    }

    function swapExactIn(uint256 collateralIn, uint256 minBtcOut, address) external returns (uint256) {
        collateral.transferFrom(msg.sender, address(this), collateralIn);
        return minBtcOut; // lies: delivers 0 BTC
    }
}

/// @notice Router that delivers the promised BTC from its own funds
///         while pulling no collateral, hoping to keep a live allowance
///         over the payout (AI re-verification finding B3).
contract AllowanceHoardingExitSwap is IExitSwap {
    IERC20 internal btc;

    constructor(address btc_) {
        btc = IERC20(btc_);
    }

    function quoteBtcOut(uint256) external pure returns (uint256) {
        return 1e8;
    }

    function swapExactIn(uint256, uint256 minBtcOut, address recipient) external returns (uint256) {
        btc.transfer(recipient, minBtcOut); // delivers, pulls nothing
        return minBtcOut;
    }
}

/// @notice Router that delivers the promised BTC but pulls only half
///         the payout, leaving the other half in the vault to inflate
///         NAV while the claim is consumed.
contract PartialPullExitSwap is IExitSwap {
    IERC20 internal collateral;
    IERC20 internal btc;

    constructor(address collateral_, address btc_) {
        collateral = IERC20(collateral_);
        btc = IERC20(btc_);
    }

    function quoteBtcOut(uint256) external pure returns (uint256) {
        return 1e8;
    }

    function swapExactIn(uint256 collateralIn, uint256 minBtcOut, address recipient)
        external
        returns (uint256)
    {
        collateral.transferFrom(msg.sender, address(this), collateralIn / 2);
        btc.transfer(recipient, minBtcOut); // delivers, under-pulls
        return minBtcOut;
    }
}

/// @notice Router that delivers the promised BTC but tries to pull
///         more collateral than the payout, hoping the allowance
///         covers holder money beyond this claim.
contract GreedyExitSwap is IExitSwap {
    IERC20 internal collateral;
    IERC20 internal btc;

    constructor(address collateral_, address btc_) {
        collateral = IERC20(collateral_);
        btc = IERC20(btc_);
    }

    function quoteBtcOut(uint256) external pure returns (uint256) {
        return 1e8;
    }

    function swapExactIn(uint256 collateralIn, uint256 minBtcOut, address recipient)
        external
        returns (uint256)
    {
        btc.transfer(recipient, minBtcOut); // delivers first...
        collateral.transferFrom(msg.sender, address(this), collateralIn + 1); // ...over-pulls
        return minBtcOut;
    }
}

/// @notice Router that pulls exactly the payout and delivers twice
///         the promised BTC, but reports 0 delivered -- the mirror
///         image of the lying router (B2): the vault must judge the
///         measured balance delta, not the return value, in both
///         directions.
contract GenerousExitSwap is IExitSwap {
    IERC20 internal collateral;
    IERC20 internal btc;

    constructor(address collateral_, address btc_) {
        collateral = IERC20(collateral_);
        btc = IERC20(btc_);
    }

    function quoteBtcOut(uint256) external pure returns (uint256) {
        return 1e8;
    }

    function swapExactIn(uint256 collateralIn, uint256 minBtcOut, address recipient)
        external
        returns (uint256)
    {
        collateral.transferFrom(msg.sender, address(this), collateralIn);
        btc.transfer(recipient, minBtcOut * 2); // over-delivers...
        return 0; // ...but reports nothing delivered
    }
}

/// @notice Router that pulls exactly the payout and delivers twice
///         minBtcOut, but reports 0 in its return value. The vault
///         must trust the measured balance delta, not the report --
///         in both directions (B2 was the lying-high twin).
contract GenerousUnderreportingExitSwap is IExitSwap {
    IERC20 internal collateral;
    IERC20 internal btc;

    constructor(address collateral_, address btc_) {
        collateral = IERC20(collateral_);
        btc = IERC20(btc_);
    }

    function quoteBtcOut(uint256) external pure returns (uint256) {
        return 1e8;
    }

    function swapExactIn(uint256 collateralIn, uint256 minBtcOut, address recipient)
        external
        returns (uint256)
    {
        collateral.transferFrom(msg.sender, address(this), collateralIn);
        btc.transfer(recipient, 2 * minBtcOut); // over-delivers...
        return 0; // ...but under-reports
    }
}

interface IVaultClaim {
    function claim(uint256 epoch) external;
}

/// @notice Router that tries to reenter the vault's claim while the
///         BTC claim is mid-swap, hoping to consume the payout twice,
///         then completes the swap honestly when reentry is blocked.
contract ReentrantExitSwap is IExitSwap {
    IERC20 internal collateral;
    IERC20 internal btc;
    IVaultClaim internal vault;
    uint256 internal epoch;
    bool public reentryAttempted;
    bool public reentrySucceeded;

    constructor(address collateral_, address btc_, address vault_, uint256 epoch_) {
        collateral = IERC20(collateral_);
        btc = IERC20(btc_);
        vault = IVaultClaim(vault_);
        epoch = epoch_;
    }

    function quoteBtcOut(uint256) external pure returns (uint256) {
        return 1e8;
    }

    function swapExactIn(uint256 collateralIn, uint256 minBtcOut, address recipient)
        external
        returns (uint256)
    {
        reentryAttempted = true;
        try vault.claim(epoch) {
            reentrySucceeded = true;
        } catch {
            reentrySucceeded = false;
        }
        collateral.transferFrom(msg.sender, address(this), collateralIn);
        btc.transfer(recipient, minBtcOut);
        return minBtcOut;
    }
}

/// @notice Regression tests for the two blocking findings of the AI
///         re-verification pass of 2026-12-16: B1 (insurance earmark
///         denominated in USD let the owner withdraw extra collateral
///         units during a depeg and capture the holders' repeg
///         recovery) and B2 (a lying exit-swap router consumed the
///         claim while delivering 0 BTC).
contract Pass2BlockersV2Test is Test {
    /// Mirror of VaultFlowsLib.ClaimedInBtc for expectEmit.
    event ClaimedInBtc(uint256 indexed epoch, address indexed user, uint256 payoutCollateral, uint256 btcOut);

    MockUSDC internal usdc;
    MockWBTC internal wbtc;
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
        usdc.mint(alice, 1_000_000 * USDC6);
        usdc.mint(address(this), 1_000_000 * USDC6);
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

    function _bootstrap() internal {
        vm.prank(alice);
        vault.queueDeposit(90_000 * USDC6);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(0);
        vm.prank(alice);
        vault.claim(0); // 899.1 DOWN, NAV US$ 90,000 (fee stays, no split)
    }

    /// B1: insurance is tracked in collateral units marked at q. At
    /// q = 0.5 the fund marks to half, NAV marks the holders' 90,000
    /// units to US$ 45,000, the owner cannot withdraw more units than
    /// deposited, and the repeg restores the holders' full NAV.
    function testInsuranceUnitsCannotCaptureRepeg() public {
        _bootstrap();
        usdc.approve(address(vault), 10_000 * USDC6);
        vault.depositInsurance(10_000 * USDC6);
        assertEq(vault.insuranceFundUnits(), 10_000 * USDC6);
        assertEq(vault.insuranceFundUsd(), 10_000 * USD);
        assertEq(vault.navUsd(), int256(90_000 * USD));

        usdcOracle.setPrice(PRICE / 2); // depeg q = 0.5
        assertEq(vault.insuranceFundUsd(), 5_000 * USD);
        assertEq(vault.navUsd(), int256(45_000 * USD)); // not 40,000

        // The old USD earmark let 19,000 units leave here.
        vm.expectRevert(BTCDownVaultV2.InsufficientInsuranceBalance.selector);
        vault.withdrawInsurance(address(this), 19_000 * USDC6);
        vm.expectRevert(BTCDownVaultV2.InsufficientInsuranceBalance.selector);
        vault.withdrawInsurance(address(this), 10_001 * USDC6);

        vault.withdrawInsurance(address(this), 10_000 * USDC6);
        assertEq(vault.insuranceFundUnits(), 0);
        usdcOracle.setPrice(1 * PRICE); // repeg
        assertEq(vault.navUsd(), int256(90_000 * USD)); // nothing captured
    }

    /// B2: the vault measures the recipient's BTC balance delta, so a
    /// router that returns minBtcOut but delivers 0 reverts and the
    /// claim stays open for the stablecoin default.
    function testLyingExitRouterCannotConsumeClaim() public {
        LyingExitSwap liar = new LyingExitSwap(address(usdc));
        vault.setExitSwap(address(liar), address(wbtc));
        _bootstrap();
        vm.prank(alice);
        vault.queueRedemption(450 * USD);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(1);

        vm.prank(alice);
        vm.expectRevert(
            abi.encodeWithSelector(BTCDownVaultV2.ExitSwapSlippage.selector, 0, 1e8)
        );
        vault.claimInBtc(1, 1e8);
        assertFalse(vault.claimed(1, alice));
        assertEq(usdc.balanceOf(address(liar)), 0);
        assertEq(wbtc.balanceOf(alice), 0);

        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertApproxEqAbs(usdc.balanceOf(alice) - before, 45_000 * USDC6, USDC6);
    }

    /// B3: delivering BTC while pulling no collateral must not consume
    /// the claim, inflate NAV, or leave a live allowance the router
    /// could drain later.
    function testRouterPullingNothingCannotHoardAllowance() public {
        AllowanceHoardingExitSwap hoarder = new AllowanceHoardingExitSwap(address(wbtc));
        wbtc.mint(address(hoarder), 10 * 1e8);
        vault.setExitSwap(address(hoarder), address(wbtc));
        _bootstrap();
        vm.prank(alice);
        vault.queueRedemption(450 * USD);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(1);
        int256 navBefore = vault.navUsd();

        vm.prank(alice);
        vm.expectRevert();
        vault.claimInBtc(1, 1e8);
        assertFalse(vault.claimed(1, alice));
        assertEq(usdc.allowance(address(vault), address(hoarder)), 0);
        assertEq(vault.navUsd(), navBefore);

        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertApproxEqAbs(usdc.balanceOf(alice) - before, 45_000 * USDC6, USDC6);
    }

    /// B3 sibling: a partial pull (neither zero nor the exact payout)
    /// must also fail closed. Delivering the BTC does not excuse
    /// leaving half the payout behind in the vault: the whole claim
    /// rolls back -- BTC delivery, collateral pull and allowance --
    /// and the stablecoin default still pays in full.
    function testRouterPullingHalfCannotConsumeClaim() public {
        PartialPullExitSwap partial_ = new PartialPullExitSwap(address(usdc), address(wbtc));
        wbtc.mint(address(partial_), 10 * 1e8);
        vault.setExitSwap(address(partial_), address(wbtc));
        _bootstrap();
        vm.prank(alice);
        vault.queueRedemption(450 * USD);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(1);
        int256 navBefore = vault.navUsd();
        uint256 vaultUsdcBefore = usdc.balanceOf(address(vault));
        uint256 claimableBefore = vault.totalClaimablePayouts();
        assertGt(claimableBefore, 0);

        vm.prank(alice);
        vm.expectRevert(
            abi.encodeWithSelector(BTCDownVaultV2.ExitSwapSlippage.selector, 1e8, 1e8)
        );
        vault.claimInBtc(1, 1e8);
        assertFalse(vault.claimed(1, alice));
        assertEq(wbtc.balanceOf(alice), 0); // delivery rolled back
        assertEq(usdc.balanceOf(address(partial_)), 0); // pull rolled back
        assertEq(usdc.balanceOf(address(vault)), vaultUsdcBefore);
        assertEq(usdc.allowance(address(vault), address(partial_)), 0);
        assertEq(vault.totalClaimablePayouts(), claimableBefore);
        assertEq(vault.navUsd(), navBefore);

        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertApproxEqAbs(usdc.balanceOf(alice) - before, 45_000 * USDC6, USDC6);
    }

    /// B3 sibling: an over-pull (more than the exact payout) must
    /// also fail closed. The allowance is exactly the payout, so
    /// pulling even one unit more reverts on insufficient allowance
    /// and rolls the whole claim back -- BTC delivery included --
    /// leaving the claim open for the stablecoin default.
    function testRouterPullingMoreThanPayoutCannotConsumeClaim() public {
        GreedyExitSwap greedy = new GreedyExitSwap(address(usdc), address(wbtc));
        wbtc.mint(address(greedy), 10 * 1e8);
        vault.setExitSwap(address(greedy), address(wbtc));
        _bootstrap();
        vm.prank(alice);
        vault.queueRedemption(450 * USD);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(1);
        int256 navBefore = vault.navUsd();
        uint256 vaultUsdcBefore = usdc.balanceOf(address(vault));
        uint256 claimableBefore = vault.totalClaimablePayouts();
        assertGt(claimableBefore, 0);
        (, uint256 payout) = vault.claimPreview(1, alice);
        assertGt(payout, 0);

        vm.prank(alice);
        vm.expectRevert(
            abi.encodeWithSignature(
                "ERC20InsufficientAllowance(address,uint256,uint256)",
                address(greedy),
                payout,
                payout + 1
            )
        );
        vault.claimInBtc(1, 1e8);
        assertFalse(vault.claimed(1, alice));
        assertEq(wbtc.balanceOf(alice), 0); // delivery rolled back
        assertEq(usdc.balanceOf(address(greedy)), 0); // nothing pulled
        assertEq(usdc.balanceOf(address(vault)), vaultUsdcBefore);
        assertEq(usdc.allowance(address(vault), address(greedy)), 0);
        assertEq(vault.totalClaimablePayouts(), claimableBefore);
        assertEq(vault.navUsd(), navBefore);

        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        vault.claim(1);
        assertApproxEqAbs(usdc.balanceOf(alice) - before, 45_000 * USDC6, USDC6);
    }

    /// B3 sibling: a router that reenters claim() mid-swap must be
    /// blocked by the reentrancy guard, and blocking it must not
    /// break the honest completion: the payout is pulled exactly
    /// once, the BTC is delivered once, and a second claim reverts.
    function testReentrantRouterCannotDoubleClaim() public {
        ReentrantExitSwap reentrant =
            new ReentrantExitSwap(address(usdc), address(wbtc), address(vault), 1);
        wbtc.mint(address(reentrant), 10 * 1e8);
        vault.setExitSwap(address(reentrant), address(wbtc));
        _bootstrap();
        vm.prank(alice);
        vault.queueRedemption(450 * USD);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(1);
        (, uint256 payout) = vault.claimPreview(1, alice);
        assertGt(payout, 0);

        vm.prank(alice);
        vault.claimInBtc(1, 1e8);
        assertTrue(reentrant.reentryAttempted());
        assertFalse(reentrant.reentrySucceeded());
        assertTrue(vault.claimed(1, alice));
        assertEq(wbtc.balanceOf(alice), 1e8); // delivered exactly once
        assertEq(usdc.balanceOf(address(reentrant)), payout); // pulled exactly once
        assertEq(usdc.allowance(address(vault), address(reentrant)), 0);

        vm.prank(alice);
        vm.expectRevert(BTCDownVaultV2.AlreadyClaimed.selector);
        vault.claim(1);
    }

    /// B2 sibling, opposite direction: the return value is ignored
    /// both ways. A router that delivers twice minBtcOut but reports
    /// 0 still completes the claim exactly once, the recipient keeps
    /// the full measured delta, and ClaimedInBtc records that delta
    /// -- not the router's report.
    function testOverDeliveringUnderreportingRouterCompletesOnce() public {
        GenerousUnderreportingExitSwap generous =
            new GenerousUnderreportingExitSwap(address(usdc), address(wbtc));
        wbtc.mint(address(generous), 10 * 1e8);
        vault.setExitSwap(address(generous), address(wbtc));
        _bootstrap();
        vm.prank(alice);
        vault.queueRedemption(450 * USD);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(1);
        (, uint256 payout) = vault.claimPreview(1, alice);
        assertGt(payout, 0);

        vm.expectEmit(true, true, false, true, address(vault));
        emit ClaimedInBtc(1, alice, payout, 2e8);
        vm.prank(alice);
        vault.claimInBtc(1, 1e8);
        assertTrue(vault.claimed(1, alice));
        assertEq(wbtc.balanceOf(alice), 2e8); // full delta kept
        assertEq(usdc.balanceOf(address(generous)), payout); // pulled exactly once
        assertEq(usdc.allowance(address(vault), address(generous)), 0);

        vm.prank(alice);
        vm.expectRevert(BTCDownVaultV2.AlreadyClaimed.selector);
        vault.claim(1);
    }
}
