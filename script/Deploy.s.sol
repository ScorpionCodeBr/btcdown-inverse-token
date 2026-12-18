// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Script.sol";
import "forge-std/console.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVault.sol";
import "../contracts/adapters/MockPerpAdapter.sol";

// LEGACY / SUPERSEDED -- this deploys the Phase 1 design, NOT the product.
// The design adopted on 2026-12-15 is USDC collateral, a 1x short and
// weekly batching (BTCDownVaultV2); its deploy script is DeployV2.s.sol
// and its runbook is docs/RUNBOOK_V2.md. This script stays only because
// test/Deploy.t.sol exercises the legacy skeleton end to end. Do not run
// it to try the current design, and never with real money or on mainnet
// without a separate express decision by the author.

/// @title Deploy of BTCDOWN Inverse (LEGACY Phase 1 MVP / testnet)
/// @notice DO NOT RUN ON MAINNET. This script is for testnet/local.
///         Parameters via environment variables:
///           WBTC          address of wBTC/tBTC on the network (required)
///           ORACLE        address of the primary Chainlink BTC/USD oracle (required)
///           ORACLE_SECONDARY address of the secondary Pyth BTC/USD oracle (required;
///                         the vault reverts if the sources diverge by more than 1% or
///                         if either goes stale — see BTCDownVault)
///           PERP_ADAPTER  address of an already deployed adapter (optional;
///                         if empty, deploys the MockPerpAdapter)
///           KEEPER        address allowed to call `rebalance()` besides the
///                         owner (optional; if empty, no keeper is set and
///                         only the owner can rebalance)
///           MAX_DEPOSIT_USD / NAV_CAP_USD
///                         exposure limits in whole USD (optional; 0 or empty
///                         = no limit). Converted to 18 decimals inside the
///                         script. The launch values are a governance decision
///                         — the script sets no default; leave both unset for
///                         an uncapped testnet deploy.
///           INITIAL_PRICE initial reference price, 8 decimals
///                         (default: 90_000 * 1e8 = BTC at US$ 90,000)
///         Run with:
///           forge script script/Deploy.s.sol --rpc-url <url> --broadcast
contract Deploy is Script {
    function run() external {
        address wbtc = vm.envAddress("WBTC");
        address oracle = vm.envAddress("ORACLE");
        address secondaryOracle = vm.envAddress("ORACLE_SECONDARY");
        uint256 initialPrice = vm.envOr("INITIAL_PRICE", uint256(90_000 * 1e8));
        address keeper_ = vm.envOr("KEEPER", address(0));
        uint256 maxDepositUsd = vm.envOr("MAX_DEPOSIT_USD", uint256(0)) * 1e18;
        uint256 navCapUsd = vm.envOr("NAV_CAP_USD", uint256(0)) * 1e18;

        vm.startBroadcast();

        address adapterAddr = vm.envOr("PERP_ADAPTER", address(0));

        // The adapter needs to know the vault; the vault needs the adapter.
        // MVP order: predict the vault address, deploy the mock, then the vault.
        // Without an external adapter: DOWN (nonce N), mock (N+1), vault (N+2).
        // With an external adapter: DOWN (nonce N), vault (N+1).
        // NOTE: the nonce is read BEFORE deploying DOWN — reading it after
        // would already count DOWN's nonce and the prediction would be off
        // by one (the script used to revert "vault address diverged").
        // The prediction uses tx.origin, not msg.sender: msg.sender inside
        // run() is whoever called the script contract, while the deploys
        // below are broadcast as tx.origin — the account whose nonce
        // actually advances. In `forge script` runs tx.origin is the
        // --sender; in `forge test` runs it is the default broadcaster, so
        // the same prediction works when the script is tested (see
        // test/Deploy.t.sol). Predicting from msg.sender would only work
        // when the caller happens to be the broadcaster.
        uint256 vaultNonceOffset = adapterAddr == address(0) ? 2 : 1;
        address predictedVault = vm.computeCreateAddress(tx.origin, vm.getNonce(tx.origin) + vaultNonceOffset);

        BTCDown down = new BTCDown();

        if (adapterAddr == address(0)) {
            MockPerpAdapter mock = new MockPerpAdapter(predictedVault, wbtc);
            adapterAddr = address(mock);
        }

        BTCDownVault vault = new BTCDownVault(wbtc, address(down), oracle, secondaryOracle, adapterAddr, initialPrice);
        require(address(vault) == predictedVault, "vault address diverged from predicted");
        down.setVault(address(vault));

        // Phase 1 admin wiring (optional, owner-only calls by the deployer).
        // Skipped when unset, so a plain deploy keeps the previous behaviour:
        // keeper unset (only the owner rebalances) and limits unset (uncapped).
        if (keeper_ != address(0)) {
            vault.setKeeper(keeper_);
        }
        if (maxDepositUsd != 0 || navCapUsd != 0) {
            vault.setLimits(maxDepositUsd, navCapUsd);
        }

        vm.stopBroadcast();

        console.log("DOWN:", address(down));
        console.log("Vault:", address(vault));
        console.log("PerpAdapter:", adapterAddr);
        console.log("Primary oracle:", oracle);
        console.log("Secondary oracle:", secondaryOracle);
        console.log("Initial reference price (8 dec):", initialPrice);
        console.log("Keeper:", keeper_);
        console.log("Max deposit (USD, 18 dec):", maxDepositUsd);
        console.log("NAV cap (USD, 18 dec):", navCapUsd);
    }
}
