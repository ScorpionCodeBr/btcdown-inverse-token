// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../interfaces/IOracle.sol";

/// @title MockOracle — controllable BTC/USD oracle for tests
/// @notice Price with 8 decimals (BTC at US$ 90,000 = 90_000 * 1e8).
///         `setPrice` updates the price and the timestamp and is
///         deployer-only: a permissionless price hook next to a vault
///         holding value is a drain (AI re-verification finding A4,
///         2026-12-15). In production the oracle is Chainlink/Pyth,
///         never a manually set price.
contract MockOracle is IOracle {
    /// @notice Deployer; sole caller of `setPrice` (finding A4).
    address public immutable owner;
    error OnlyOwner();

    uint256 private _price;
    uint256 private _updatedAt;

    constructor(uint256 initialPrice) {
        owner = msg.sender;
        _price = initialPrice;
        _updatedAt = block.timestamp;
    }

    function setPrice(uint256 newPrice) external {
        if (msg.sender != owner) revert OnlyOwner();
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
        // A future timestamp is not fresh: without the check the subtraction
        // would underflow and panic (same case as the vault, see `_currentPrice`).
        uint256 now_ = block.timestamp;
        return _updatedAt <= now_ && now_ - _updatedAt <= maxAgeSeconds;
    }
}
