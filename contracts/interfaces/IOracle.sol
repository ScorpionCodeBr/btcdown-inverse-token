// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title IOracle — preço BTC/USD para o vault BTCDOWN
/// @notice O preço é devolvido com 8 casas decimais (padrão Chainlink),
///         por exemplo BTC a US$ 90.000 = 90_000 * 1e8.
///         O vault rejeita preços obsoletos ou divergentes (ver WHITEPAPER.md).
interface IOracle {
    /// @return price Preço BTC/USD com 8 decimais.
    /// @return updatedAt Timestamp da última atualização do oráculo.
    function getPrice() external view returns (uint256 price, uint256 updatedAt);

    /// @return Número de casas decimais do preço (8 neste projeto).
    function decimals() external pure returns (uint8);

    /// @notice Verdadeiro se o preço foi atualizado dentro de `maxAgeSeconds`.
    function isFresh(uint256 maxAgeSeconds) external view returns (bool);
}
