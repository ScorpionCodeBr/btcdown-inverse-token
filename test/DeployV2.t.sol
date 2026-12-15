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
///         (b) that recorded owner sub-decisions stay unset (insurance
///         split, depeg-pause threshold, exit swap) and the proposed
///         10% deviation band is not silently adopted, (c) a first weekly
///         epoch end to end through the deployed contracts, and (d) the
///         mainnet guard. Env vars are V2_-prefixed so this file cannot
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
    }

    function testDeployV2Script() public {
        _cenarioLocalZeroConfigPrimeiraEpoca();
        _cenarioContratosExistentes();
        _cenarioMainnetProibida();
    }

    /// @notice Zero-config local deploy, then epoch 0 end to end:
    ///         US$ 100,000 queued, settled at the epoch end with BTC
    ///         unchanged. Fee 10 bps with no insurance split stays in
    ///         the NAV, so 999 DOWN are minted (99,900 / 100), the NAV
    ///         is US$ 100,000 and the short targets 1x of it.
    function _cenarioLocalZeroConfigPrimeiraEpoca() internal {
        _setEnv(address(0), address(0), address(0), "500");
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
        assertEq(vault.deviationBandBps(), 500, "deviation band stays 5%, not proposed 10%");
        assertEq(adapter.maintenanceBps(), 500, "emulated maintenance");

        // Recorded sub-decisions stay unset: a deploy adopts none of them.
        assertEq(vault.insuranceSplitBps(), 0, "insurance split unset");
        assertEq(vault.depegPauseThresholdQ(), 0, "depeg pause disabled");
        assertEq(address(vault.exitSwap()), address(0), "exit swap unset");

        usdc.mint(user, 100_000 * USDC6);
        vm.startPrank(user);
        usdc.approve(d.vault, type(uint256).max);
        vault.queueDeposit(100_000 * USDC6);
        vm.stopPrank();
        assertEq(vault.navUsd(), 0, "queued escrow is not NAV");

        vm.warp(vault.epochEnd(0));
        MockOracle(d.btcOracle).setPrice(90_000 * PRICE);
        MockOracle(d.collateralOracle).setPrice(PRICE);
        adapter.setMarkPrice(90_000 * PRICE);
        vault.settleEpoch(0);

        vm.prank(user);
        vault.claim(0);
        assertEq(down.balanceOf(user), 999 * USD, "999 DOWN after the 0.10% fee");
        assertEq(vault.navUsd(), int256(100_000 * USD), "fee stays in NAV, no split");
        assertApproxEqAbs(adapter.shortNotionalUsd(), 100_000 * USD, 1e12, "short at 1x NAV");
        assertTrue(vault.gateState().accountingPass, "gate accounting passes");
        assertTrue(vault.gateState().driftInBand, "gate drift in band");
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
    ///         script reverts on Ethereum mainnet and Arbitrum One.
    function _cenarioMainnetProibida() internal {
        _setEnv(address(0), address(0), address(0), "500");
        DeployV2 deploy = new DeployV2();
        vm.chainId(1);
        vm.expectRevert(abi.encodeWithSelector(DeployV2.MainnetForbidden.selector, 1));
        deploy.run();
        vm.chainId(42161);
        vm.expectRevert(abi.encodeWithSelector(DeployV2.MainnetForbidden.selector, 42161));
        deploy.run();
        vm.chainId(31337);
    }
}
