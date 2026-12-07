// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../interfaces/IOracle.sol";

/// @title MockOracle — oráculo BTC/USD controlável para testes
/// @notice Preço com 8 decimais (BTC a US$ 90.000 = 90_000 * 1e8).
///         `setPrice` atualiza o preço e o timestamp. Em produção o oráculo
///         é Chainlink/Pyth, nunca um preço definido manualmente.
contract MockOracle is IOracle {
    uint256 private _price;
    uint256 private _updatedAt;

    constructor(uint256 initialPrice) {
        _price = initialPrice;
        _updatedAt = block.timestamp;
    }

    function setPrice(uint256 newPrice) external {
        _price = newPrice;
        _updatedAt = block.timestamp;
    }

    function getPrice() external view override returns (uint256 price, uint256 updatedAt) {
        return (_price, _updatedAt);
    }

    function decimals() external pure override returns (uint8) {
        return 8;
    }

    function isFresh(uint256 maxAgeSeconds) external view override returns (bool) {
        return block.timestamp - _updatedAt <= maxAgeSeconds;
    }
}
