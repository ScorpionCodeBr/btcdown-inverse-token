// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

/// @title BTCDown (DOWN) — ERC-20 token inverse to bitcoin
/// @notice Elastic supply: only the vault can mint and burn.
///         1 DOWN is worth, as an initial reference, US$ 100 when BTC is at
///         US$ 90,000. The real price is vault NAV / supply (see BTCDownVault).
///         This token is NOT a stablecoin and does NOT promise returns: it rises
///         when BTC falls and falls (possibly to zero) when BTC rises.
///         Educational MVP, not audited. Do not use with real money.
contract BTCDown is ERC20, Ownable {
    /// @notice Vault address, the only one authorized to mint and burn.
    address public vault;

    event VaultSet(address indexed oldVault, address indexed newVault);

    error OnlyVault();
    error ZeroAddress();

    constructor() ERC20("BTCDOWN Inverse", "DOWN") Ownable(msg.sender) {}

    /// @notice Sets the vault (in practice only once; owner only).
    /// @dev In production, lock this function after the first set or use
    ///      a governance timelock. In the MVP the owner can change the vault.
    function setVault(address newVault) external onlyOwner {
        if (newVault == address(0)) revert ZeroAddress();
        address oldVault = vault;
        vault = newVault;
        emit VaultSet(oldVault, newVault);
    }

    modifier onlyVault() {
        if (msg.sender != vault) revert OnlyVault();
        _;
    }

    /// @notice Mints DOWN to `to`. Vault only.
    function mint(address to, uint256 amount) external onlyVault {
        _mint(to, amount);
    }

    /// @notice Burns DOWN from `from`. Vault only (the vault burns from
    ///         itself after receiving the tokens on redeem; see BTCDownVault).
    function burn(address from, uint256 amount) external onlyVault {
        _burn(from, amount);
    }
}
