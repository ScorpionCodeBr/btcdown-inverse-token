// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title IOracle — BTC/USD price for the BTCDOWN vault
/// @notice The price is returned with 8 decimals (Chainlink standard),
///         e.g. BTC at US$ 90,000 = 90_000 * 1e8.
///         The vault rejects stale or divergent prices (see WHITEPAPER.md).
interface IOracle {
    /// @return price BTC/USD price with 8 decimals.
    /// @return updatedAt Timestamp of the oracle's last update.
    function getPrice() external view returns (uint256 price, uint256 updatedAt);

    /// @return Number of price decimals (8 in this project).
    function decimals() external pure returns (uint8);

    /// @notice True if the price was updated within `maxAgeSeconds`.
    function isFresh(uint256 maxAgeSeconds) external view returns (bool);
}
