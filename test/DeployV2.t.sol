// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";
import "../script/DeployV2.s.sol";

/// @title DeployV2 script tests (Foundry)
/// @notice The adopted USDC / 1x / weekly-batch design had no deploy path:
///         script/Deploy.s.sol still wires the superseded wBTC / 2x /
///         daily vault. These tests run DeployV2.run() for real and pin
///         (a) the zero-config local wiring and shipped defaults,
///         (b) that the council-adopted parameters land (10% band,
///         depeg pause q<0.98, 25% insurance split, stablecoin payout,
///         stop-only intelligence thresholds enable over the hedge), (c) a first weekly
///         epoch end to end through the deployed contracts, and (d) the
///         local-chain allowlist guard. Env vars are V2_-prefixed so this file cannot
///         race test/Deploy.t.sol, and all scenarios run sequentially in
///         one function because the script reads process env.
///         Run with: forge test --match-contract DeployV2Test
contract DeployV2Test is Test {
    address internal user = address(0xBEEF);

    uint256 internal constant USD = 1e18;
    uint256 internal constant PRICE = 1e8;
    uint256 internal constant USDC6 = 1e6;

    function _setEnv(
        address collateral,
        address btcOracle,
        address collateralOracle,
        string memory deviationBandBps
    ) internal {
        vm.setEnv("V2_COLLATERAL", vm.toString(collateral));
        vm.setEnv("V2_BTC_ORACLE", vm.toString(btcOracle));
        vm.setEnv("V2_COLLATERAL_ORACLE", vm.toString(collateralOracle));
        vm.setEnv("V2_INITIAL_BTC_PRICE_USD", "90000");
        vm.setEnv("V2_CUTOFF_SECONDS", "3600");
        vm.setEnv("V2_FEE_BPS", "10");
        vm.setEnv("V2_INITIAL_DOWN_PRICE_USD", "100");
        vm.setEnv("V2_CASH_BUFFER_BPS", "1000");
        vm.setEnv("V2_DRIFT_BAND_BPS", "100");
        vm.setEnv("V2_DUST_USD", "10");
        vm.setEnv("V2_DEVIATION_BAND_BPS", deviationBandBps);
        vm.setEnv("V2_MAINTENANCE_BPS", "500");
        vm.setEnv("V2_DEPEG_PAUSE_Q", "98000000");
        vm.setEnv("V2_INSURANCE_SPLIT_BPS", "2500");
    }

    function testDeployV2Script() public {
        _cenarioLocalZeroConfigPrimeiraEpoca();
        _cenarioContratosExistentes();
        _cenarioMainnetProibida();
    }

    /// @notice Zero-config local deploy, then epoch 0 end to end:
    ///         US$ 100,000 queued, settled at the epoch end with BTC
    ///         unchanged. Fee 10 bps, 25% of it to insurance: 999 DOWN
    ///         are minted (99,900 / 100), NAV is US$ 99,975 (US$ 25 of
    ///         the US$ 100 fee earmarked to insurance) and the short
    ///         targets 1x of NAV.
    function _cenarioLocalZeroConfigPrimeiraEpoca() internal {
        _setEnv(address(0), address(0), address(0), "1000");
        DeployV2.Deployed memory d = new DeployV2().run();

        BTCDown down = BTCDown(d.down);
        BTCDownVaultV2 vault = BTCDownVaultV2(d.vault);
        MockLazyPerpAdapter adapter = MockLazyPerpAdapter(d.adapter);
        MockUSDC usdc = MockUSDC(d.collateral);

        assertEq(down.vault(), d.vault, "DOWN must point at the V2 vault");
        assertEq(address(vault.collateral()), d.collateral, "collateral");
        assertEq(usdc.decimals(), 6, "collateral is 6-decimal");
        assertEq(address(vault.down()), d.down, "vault DOWN");
        assertEq(address(vault.btcOracle()), d.btcOracle, "BTC oracle");
        assertEq(address(vault.collateralOracle()), d.collateralOracle, "q oracle");
        assertEq(address(vault.adapter()), d.adapter, "adapter wired");
        assertEq(adapter.vault(), d.vault, "adapter must point at the vault");

        // Shipped/calibrated defaults, not proposals.
        assertEq(vault.cutoffSeconds(), 1 hours, "cutoff");
        assertEq(vault.feeBps(), 10, "fee 0.10%");
        assertEq(vault.initialPriceUsd(), 100 * USD, "initial DOWN price");
        assertEq(vault.cashBufferBps(), 1000, "cash buffer 10%");
        assertEq(vault.driftBandBps(), 100, "drift band 100 bps");
        assertEq(vault.dustUsd(), 10 * USD, "dust US$ 10");
        assertEq(vault.deviationBandBps(), 1000, "council-adopted deviation band 10%");
        assertEq(adapter.maintenanceBps(), 500, "emulated maintenance");

        // Council-adopted parameters land on the vault (OWNER_DECISIONS).
        assertEq(vault.insuranceSplitBps(), 2500, "insurance split 25% of fees");
        assertEq(vault.depegPauseThresholdQ(), 98_000_000, "depeg pause q<0.98");
        assertEq(address(vault.exitSwap()), address(0), "exit swap unset");

        usdc.mint(user, 100_000 * USDC6);
        vm.startPrank(user);
        usdc.approve(d.vault, type(uint256).max);
        vault.queueDeposit(100_000 * USDC6);
        vm.stopPrank();
        assertEq(vault.navUsd(), 0, "queued escrow is not NAV");

        vm.warp(vault.epochEnd(0));
        // Price/mark hooks are operator-only (finding A4): the deployer
        // under broadcast operates the emulated venue, nobody else.
        vm.prank(MockOracle(d.btcOracle).owner());
        MockOracle(d.btcOracle).setPrice(90_000 * PRICE);
        vm.prank(MockOracle(d.collateralOracle).owner());
        MockOracle(d.collateralOracle).setPrice(PRICE);
        vm.prank(adapter.operator());
        adapter.setMarkPrice(90_000 * PRICE);
        vault.settleEpoch(0);

        vm.prank(user);
        vault.claim(0);
        assertEq(down.balanceOf(user), 999 * USD, "999 DOWN after the 0.10% fee");
        assertEq(vault.navUsd(), int256(99_975 * USD), "25% of fee to insurance");
        assertEq(vault.insuranceFundUsd(), 25 * USD, "insurance earmark");
        assertApproxEqAbs(adapter.shortNotionalUsd(), 99_975 * USD, 1e12, "short at 1x NAV");
        assertTrue(vault.gateState().accountingPass, "gate accounting passes");
        assertTrue(vault.gateState().driftInBand, "gate drift in band");

        // Council-adopted stop-only thresholds enable over the live hedge.
        BTCDownVaultV2.IntelligenceParams memory ip = vault.adoptedIntelligenceParams();
        assertEq(ip.tp1ExposureBps, 10_000, "no take-profit cut");
        assertEq(ip.adverse1RiseBps, 1000, "adverse +10%");
        assertEq(ip.adverse2ExposureBps, 0, "adverse +20% exits");
        assertEq(ip.reversal1ReboundBps, 750, "rebound +7.5%");
        vm.prank(vault.owner());
        vault.enableIntelligence(ip);
        assertTrue(vault.intelligenceEnabled(), "intelligence enabled");
        assertEq(vault.exposureBps(), 10_000, "starts at 1x");
    }

    /// @notice Supplied collateral/oracles are used as-is (no mocks
    ///         deployed over them) and an explicit parameter override
    ///         lands on the vault.
    function _cenarioContratosExistentes() internal {
        MockUSDC usdc = new MockUSDC();
        MockOracle btcOracle = new MockOracle(90_000 * PRICE);
        MockOracle qOracle = new MockOracle(PRICE);
        _setEnv(address(usdc), address(btcOracle), address(qOracle), "750");
        DeployV2.Deployed memory d = new DeployV2().run();

        assertEq(d.collateral, address(usdc), "supplied collateral kept");
        assertEq(d.btcOracle, address(btcOracle), "supplied BTC oracle kept");
        assertEq(d.collateralOracle, address(qOracle), "supplied q oracle kept");
        assertEq(
            BTCDownVaultV2(d.vault).deviationBandBps(),
            750,
            "explicit operator override lands"
        );
    }

    /// @notice The emulated adapter must never custody real money: the
    ///         script deploys only on local chains (allowlist, finding
    ///         A4) — mainnets and public testnets alike revert.
    function _cenarioMainnetProibida() internal {
        _setEnv(address(0), address(0), address(0), "500");
        DeployV2 deploy = new DeployV2();
        uint256[4] memory publicChains = [uint256(1), 42161, 11155111, 8453];
        for (uint256 i = 0; i < publicChains.length; i++) {
            vm.chainId(publicChains[i]);
            vm.expectRevert(
                abi.encodeWithSelector(DeployV2.LocalChainOnly.selector, publicChains[i])
            );
            deploy.run();
        }
        assertTrue(deploy.isLocalChain(31337), "anvil allowed");
        assertTrue(deploy.isLocalChain(1337), "hardhat/ganache allowed");
        assertFalse(deploy.isLocalChain(11155111), "public testnet refused");
        vm.chainId(31337);
    }
}
