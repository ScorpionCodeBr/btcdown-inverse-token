// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Script.sol";
import "forge-std/console.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVault.sol";
import "../contracts/adapters/MockPerpAdapter.sol";

/// @title Deploy of BTCDOWN Inverse (MVP / testnet)
/// @notice DO NOT RUN ON MAINNET. This script is for testnet/local.
///         Parameters via environment variables:
///           WBTC          address of wBTC/tBTC on the network (required)
///           ORACLE        address of the primary Chainlink BTC/USD oracle (required)
///           ORACLE_SECONDARY address of the secondary Pyth BTC/USD oracle (required;
///                         the vault reverts if the sources diverge by more than 1% or
///                         if either goes stale — see BTCDownVault)
///           PERP_ADAPTER  address of an already deployed adapter (optional;
///                         if empty, deploys the MockPerpAdapter)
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

        vm.startBroadcast();

        BTCDown down = new BTCDown();

        address adapterAddr = vm.envOr("PERP_ADAPTER", address(0));

        // The adapter needs to know the vault; the vault needs the adapter.
        // MVP order: predict the vault address, deploy the mock, then the vault.
        // Without an external adapter: DOWN (nonce N), mock (N+1), vault (N+2).
        // With an external adapter: DOWN (nonce N), vault (N+1).
        uint256 vaultNonceOffset = adapterAddr == address(0) ? 2 : 1;
        address predictedVault = vm.computeCreateAddress(msg.sender, vm.getNonce(msg.sender) + vaultNonceOffset);
        if (adapterAddr == address(0)) {
            MockPerpAdapter mock = new MockPerpAdapter(predictedVault, wbtc);
            adapterAddr = address(mock);
        }

        BTCDownVault vault = new BTCDownVault(
            wbtc,
            address(down),
            oracle,
            secondaryOracle,
            adapterAddr,
            initialPrice
        );
        require(address(vault) == predictedVault, "vault address diverged from predicted");
        down.setVault(address(vault));

        vm.stopBroadcast();

        console.log("DOWN:", address(down));
        console.log("Vault:", address(vault));
        console.log("PerpAdapter:", adapterAddr);
        console.log("Primary oracle:", oracle);
        console.log("Secondary oracle:", secondaryOracle);
        console.log("Initial reference price (8 dec):", initialPrice);
    }
}
