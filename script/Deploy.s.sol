// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Script.sol";
import "forge-std/console.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVault.sol";
import "../contracts/adapters/MockPerpAdapter.sol";

/// @title Deploy do BTCDOWN Inverse (MVP / testnet)
/// @notice NÃO RODAR EM MAINNET. Este script é para testnet/local.
///         Parâmetros via variáveis de ambiente:
///           WBTC          endereço do wBTC/tBTC na rede (obrigatório)
///           ORACLE        endereço do oráculo primário Chainlink BTC/USD (obrigatório)
///           ORACLE_SECONDARY endereço do oráculo secundário Pyth BTC/USD (obrigatório;
///                         o vault reverte se as fontes divergirem mais de 1% ou
///                         se qualquer uma ficar obsoleta — ver BTCDownVault)
///           PERP_ADAPTER  endereço de um adapter já deployado (opcional;
///                         se vazio, deploya o MockPerpAdapter)
///           INITIAL_PRICE preço de referência inicial, 8 decimais
///                         (padrão: 90_000 * 1e8 = BTC a US$ 90.000)
///         Rodar com:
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

        // O adapter precisa conhecer o vault; o vault precisa do adapter.
        // Ordem do MVP: prevê o endereço do vault, deploya o mock, depois o vault.
        // Sem adapter externo: DOWN (nonce N), mock (N+1), vault (N+2).
        // Com adapter externo: DOWN (nonce N), vault (N+1).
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
        require(address(vault) == predictedVault, "endereco do vault divergiu do previsto");
        down.setVault(address(vault));

        vm.stopBroadcast();

        console.log("DOWN:", address(down));
        console.log("Vault:", address(vault));
        console.log("PerpAdapter:", adapterAddr);
        console.log("Oraculo primario:", oracle);
        console.log("Oraculo secundario:", secondaryOracle);
        console.log("Preco de referencia inicial (8 dec):", initialPrice);
    }
}
