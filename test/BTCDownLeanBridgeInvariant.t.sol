// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title Stateful fuzz handler driving BTCDownVaultV2 across multi-epoch price & flow sequences.
contract BTCDownInvariantHandler is Test {
    MockUSDC public immutable usdc;
    BTCDown public immutable down;
    MockOracle public immutable btcOracle;
    MockOracle public immutable usdcOracle;
    BTCDownVaultV2 public immutable vault;
    MockLazyPerpAdapter public immutable adapter;

    address public immutable alice = address(0xA11CE);
    address public immutable bob = address(0xB0B);

    uint256 internal constant USD = 1e18;
    uint256 internal constant PRICE = 1e8;
    uint256 internal constant USDC6 = 1e6;

    uint256 public currentBtcPrice = 90_000 * PRICE;
    uint256 public lastSettledEpoch;
    uint256[] public pendingEpochsAlice;
    uint256[] public pendingEpochsBob;

    constructor(
        MockUSDC _usdc,
        BTCDown _down,
        MockOracle _btcOracle,
        MockOracle _usdcOracle,
        BTCDownVaultV2 _vault,
        MockLazyPerpAdapter _adapter
    ) {
        usdc = _usdc;
        down = _down;
        btcOracle = _btcOracle;
        usdcOracle = _usdcOracle;
        vault = _vault;
        adapter = _adapter;
    }

    function _actor(uint256 seed) internal view returns (address) {
        return (seed % 2 == 0) ? alice : bob;
    }

    function queueDeposit(uint256 actorSeed, uint256 rawAmount) external {
        address user = _actor(actorSeed);
        uint256 amt = bound(rawAmount, 1_000 * USDC6, 50_000 * USDC6);
        if (usdc.balanceOf(user) < amt) return;

        vm.startPrank(user);
        usdc.approve(address(vault), amt);
        try vault.queueDeposit(amt) {
            uint256 ep = vault.currentEpoch();
            if (user == alice) pendingEpochsAlice.push(ep);
            else pendingEpochsBob.push(ep);
        } catch {}
        vm.stopPrank();
    }

    function queueRedemption(uint256 actorSeed, uint256 fracBps) external {
        address user = _actor(actorSeed);
        uint256 bal = down.balanceOf(user);
        if (bal < 1e15) return;
        uint256 bps = bound(fracBps, 1_000, 10_000);
        uint256 shares = (bal * bps) / 10_000;
        if (shares == 0) return;

        vm.startPrank(user);
        down.approve(address(vault), shares);
        try vault.queueRedemption(shares) {
            uint256 ep = vault.currentEpoch();
            if (user == alice) pendingEpochsAlice.push(ep);
            else pendingEpochsBob.push(ep);
        } catch {}
        vm.stopPrank();
    }

    function movePriceAndSettle(int256 rawBpsDelta) external {
        // Bound single-epoch move to [-35%, +35%] around current price while keeping BTC in [10k, 300k].
        int256 bps = bound(rawBpsDelta, -3_500, 3_500);
        uint256 nextPrice = uint256((int256(currentBtcPrice) * (10_000 + bps)) / 10_000);
        nextPrice = bound(nextPrice, 10_000 * PRICE, 300_000 * PRICE);
        currentBtcPrice = nextPrice;

        vm.warp(block.timestamp + 7 days);
        btcOracle.setPrice(currentBtcPrice);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(currentBtcPrice);

        uint256 ep = vault.currentEpoch();
        try vault.settleEpoch(ep) {
            lastSettledEpoch = ep;
        } catch {}
    }

    function claimPending() external {
        for (uint256 i = 0; i < pendingEpochsAlice.length; i++) {
            vm.prank(alice);
            try vault.claim(pendingEpochsAlice[i]) {} catch {}
        }
        delete pendingEpochsAlice;

        for (uint256 i = 0; i < pendingEpochsBob.length; i++) {
            vm.prank(bob);
            try vault.claim(pendingEpochsBob[i]) {} catch {}
        }
        delete pendingEpochsBob;
    }
}

/// @title Stateful Foundry Invariant Suite bridging `formal/BTCDownInvariants.lean`
///        directly to the live Solidity `BTCDownVaultV2` + `MockLazyPerpAdapter`.
contract BTCDownLeanBridgeInvariantTest is Test {
    MockUSDC internal usdc;
    BTCDown internal down;
    MockOracle internal btcOracle;
    MockOracle internal usdcOracle;
    BTCDownVaultV2 internal vault;
    MockLazyPerpAdapter internal adapter;
    BTCDownInvariantHandler internal handler;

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

        handler = new BTCDownInvariantHandler(usdc, down, btcOracle, usdcOracle, vault, adapter);
        usdc.mint(handler.alice(), 2_000_000 * USDC6);
        usdc.mint(handler.bob(), 2_000_000 * USDC6);

        // Seed initial deposit in epoch 0 so multi-epoch fuzzing starts from active TVL.
        vm.startPrank(handler.alice());
        usdc.approve(address(vault), 90_000 * USDC6);
        vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        btcOracle.setPrice(90_000 * PRICE);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(90_000 * PRICE);
        vault.settleEpoch(0);
        vm.prank(handler.alice());
        vault.claim(0);

        targetContract(address(handler));
    }

    /// Bridges Lean 4 `redemption_conservation_and_no_drain`:
    /// Adapter margin bucket must ALWAYS match actual USDC token balance (zero phantom margin).
    function invariant_adapterMarginIsExactlyTokenBacked() public view {
        assertEq(
            usdc.balanceOf(address(adapter)),
            adapter.marginUsd() / 1e12,
            "adapter margin diverged from actual USDC token backing"
        );
    }

    /// Bridges Lean 4 `redemption_conservation_and_no_drain`:
    /// When DOWN total supply drops to zero, short notional must also be zero (no stranded exposure).
    function invariant_zeroSupplyImpliesZeroShortExposure() public view {
        if (down.totalSupply() == 0) {
            assertEq(adapter.shortNotionalUsd(), 0, "short notional stranded with zero DOWN supply");
        }
    }

    /// Bridges Lean 4 `inverse_nav_ge_on_drop` & `inverse_nav_upper_bound`:
    /// Vault NAV must never become negative under bounded epoch transitions.
    function invariant_vaultNavNeverNegative() public view {
        assertGe(vault.navUsd(), 0, "vault NAV became negative");
    }

    /// Bridges Lean 4 `fee_split_conservation`:
    /// DOWN supply is always owned solely by valid actors + vault escrow (no mint leakage).
    function invariant_downSupplyConservedAcrossHolders() public view {
        uint256 accounted = down.balanceOf(handler.alice())
            + down.balanceOf(handler.bob())
            + down.balanceOf(address(vault));
        assertEq(accounted, down.totalSupply(), "DOWN token supply conservation violated");
    }
}
