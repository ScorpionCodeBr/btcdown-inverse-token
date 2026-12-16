// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Script.sol";
import "forge-std/console.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title Local/emulated deploy of the adopted BTCDOWN redesign
/// @notice USDC collateral (6 decimals), 1x short target, weekly batching.
///         This is the operational package for the emulated venue only:
///         the perp adapter deployed here is MockLazyPerpAdapter, so the
///         result must never custody real money. It deploys ONLY on
///         local chains (anvil 31337, hardhat/ganache 1337) — an
///         allowlist, not a mainnet denylist: on any public chain,
///         testnet included, the emulated adapter/oracles would custody
///         third-party value behind operator hooks (AI re-verification
///         finding A4, 2026-12-15). A real venue adapter, audit, public
///         testnet and mainnet remain post-v1.0 work.
///
///         Zero-config local run deploys MockUSDC and two MockOracles.
///         Existing contracts can be supplied instead:
///           V2_COLLATERAL        6-decimal stablecoin (optional; mock if unset)
///           V2_BTC_ORACLE        BTC/USD oracle, 8 decimals (optional)
///           V2_COLLATERAL_ORACLE stablecoin/USD oracle q, 8 decimals (optional)
///         Parameters (defaults are the calibrated/shipped values in
///         docs/CALIBRATION.md; changing one is an explicit operator act):
///           V2_INITIAL_BTC_PRICE_USD whole USD for mock oracle/mark (90000)
///           V2_CUTOFF_SECONDS        queue cutoff before epoch end (3600)
///           V2_FEE_BPS               mint/redemption fee (10 = 0.10%)
///           V2_INITIAL_DOWN_PRICE_USD whole USD, empty-vault price (100)
///           V2_CASH_BUFFER_BPS       NAV share kept as cash (1000 = 10%)
///           V2_DRIFT_BAND_BPS        post-resize release band (100)
///           V2_DUST_USD              whole USD drift/resize dust (10)
///           V2_DEVIATION_BAND_BPS    intra-epoch trigger band (1000 = 10%,
///                                    council-adopted, docs/OWNER_DECISIONS.md)
///           V2_DEPEG_PAUSE_Q         deposit-pause threshold q, 8 dec
///                                    (98000000 = 0.98, council-adopted)
///           V2_INSURANCE_SPLIT_BPS   share of fees to insurance
///                                    (2500 = 25%, council-adopted)
///           V2_MAINTENANCE_BPS       emulated venue maintenance (500)
///
///         Council-adopted parameters (docs/OWNER_DECISIONS.md) are set
///         here: 10% deviation band, depeg deposit pause at q < 0.98,
///         25% of fees to insurance, stablecoin payout by default (the
///         opt-in BTC exit swap stays unset until a real venue exists).
///         Intelligence thresholds are adopted in the vault
///         (`adoptedIntelligenceParams`); enabling needs a live hedge,
///         so it is the runbook step right after the first settlement.
///
///         The vault's subsystems are external libraries
///         (contracts/libraries/Vault*Lib.sol, delegatecall): Foundry
///         deploys and links all six automatically before this script
///         runs, in tests and in broadcast alike — no manual linking
///         step and no `--disable-code-size-limit`: the vault runtime
///         is 10,176 bytes and the largest library 16,763 bytes, both
///         under the EIP-170 limit of 24,576 (measured 2026-12-15).
///
///         Run locally with:
///           forge script script/DeployV2.s.sol --rpc-url <local-url> --broadcast
contract DeployV2 is Script {
    error LocalChainOnly(uint256 chainId);

    /// @notice Local development chain ids the emulated package may
    ///         deploy to (anvil, hardhat/ganache). Everything else —
    ///         mainnets and public testnets alike — reverts.
    function isLocalChain(uint256 chainId) public pure returns (bool) {
        return chainId == 31337 || chainId == 1337;
    }

    struct Deployed {
        address collateral;
        address down;
        address vault;
        address adapter;
        address btcOracle;
        address collateralOracle;
    }

    function run() external returns (Deployed memory deployed) {
        if (!isLocalChain(block.chainid)) {
            revert LocalChainOnly(block.chainid);
        }

        uint256 initialBtcPriceUsd = vm.envOr("V2_INITIAL_BTC_PRICE_USD", uint256(90_000));
        uint256 cutoffSeconds = vm.envOr("V2_CUTOFF_SECONDS", uint256(1 hours));
        uint256 feeBps = vm.envOr("V2_FEE_BPS", uint256(10));
        uint256 initialDownPriceUsd = vm.envOr("V2_INITIAL_DOWN_PRICE_USD", uint256(100));
        uint256 cashBufferBps = vm.envOr("V2_CASH_BUFFER_BPS", uint256(1000));
        uint256 driftBandBps = vm.envOr("V2_DRIFT_BAND_BPS", uint256(100));
        uint256 dustUsd = vm.envOr("V2_DUST_USD", uint256(10));
        uint256 deviationBandBps = vm.envOr("V2_DEVIATION_BAND_BPS", uint256(1000));
        uint256 maintenanceBps = vm.envOr("V2_MAINTENANCE_BPS", uint256(500));

        deployed.collateral = vm.envOr("V2_COLLATERAL", address(0));
        deployed.btcOracle = vm.envOr("V2_BTC_ORACLE", address(0));
        deployed.collateralOracle = vm.envOr("V2_COLLATERAL_ORACLE", address(0));

        vm.startBroadcast();

        if (deployed.collateral == address(0)) {
            deployed.collateral = address(new MockUSDC());
        }
        if (deployed.btcOracle == address(0)) {
            deployed.btcOracle = address(new MockOracle(initialBtcPriceUsd * 1e8));
        }
        if (deployed.collateralOracle == address(0)) {
            deployed.collateralOracle = address(new MockOracle(1e8));
        }

        BTCDown down = new BTCDown();
        BTCDownVaultV2 vault = new BTCDownVaultV2(
            deployed.collateral,
            address(down),
            deployed.btcOracle,
            deployed.collateralOracle,
            cutoffSeconds,
            feeBps,
            initialDownPriceUsd * 1e18,
            cashBufferBps,
            driftBandBps,
            dustUsd * 1e18,
            deviationBandBps
        );
        // The adapter is constructed with the vault and wired back once;
        // setAdapter locks, so no address prediction is needed (unlike the
        // legacy Deploy.s.sol, whose adapter predates the set-once path).
        MockLazyPerpAdapter adapter =
            new MockLazyPerpAdapter(address(vault), dustUsd * 1e18, maintenanceBps);
        adapter.setCollateral(deployed.collateral);
        adapter.setCollateralOracle(deployed.collateralOracle);
        adapter.setMarkPrice(initialBtcPriceUsd * 1e8);
        vault.setAdapter(address(adapter));
        vault.setDepegPauseThresholdQ(vm.envOr("V2_DEPEG_PAUSE_Q", uint256(98_000_000)));
        vault.setInsuranceSplitBps(vm.envOr("V2_INSURANCE_SPLIT_BPS", uint256(2500)));
        down.setVault(address(vault));

        vm.stopBroadcast();

        deployed.down = address(down);
        deployed.vault = address(vault);
        deployed.adapter = address(adapter);

        console.log("Collateral (6 dec):", deployed.collateral);
        console.log("DOWN:", deployed.down);
        console.log("Vault V2 (USDC, 1x, weekly):", deployed.vault);
        console.log("Emulated adapter:", deployed.adapter);
        console.log("BTC oracle:", deployed.btcOracle);
        console.log("Collateral oracle:", deployed.collateralOracle);
        console.log("Epoch 0 ends at:", vault.epochEnd(0));
        console.log("Adopted: band 10%, depeg pause q<0.98, insurance 25% of fees, stablecoin payout");
        console.log("Vault libraries (contracts/libraries/) deployed and linked by Foundry; see broadcast output");
    }
}
