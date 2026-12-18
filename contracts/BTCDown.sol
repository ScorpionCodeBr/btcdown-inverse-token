// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

/// @title BTCDown (DOWN) — ERC-20 token inverse to bitcoin
/// @notice Elastic supply: only the vault can mint and burn.
///         1 DOWN is worth, as an initial reference, US$ 100 when BTC is at
///         US$ 90,000. The real price is vault NAV / supply (see BTCDownVaultV2, the adopted
///         USDC/1x/weekly design; BTCDownVault is the legacy Phase 1).
///         This token is NOT a stablecoin and does NOT promise returns: it rises
///         when BTC falls and falls (possibly to zero) when BTC rises.
///         Educational MVP, not audited. Do not use with real money.
contract BTCDown is ERC20, Ownable {
    /// @notice Vault address, the only one authorized to mint and burn.
    address public vault;

    event VaultSet(address indexed oldVault, address indexed newVault);

    error OnlyVault();
    error ZeroAddress();
    /// @notice `setVault` called after the vault was already set: the vault
    ///         is locked after the first set, so a compromised owner cannot
    ///         point the token at another vault and mint unbacked DOWN.
    ///         A vault upgrade means deploying a new token + vault pair.
    error VaultAlreadySet();

    constructor() ERC20("BTCDOWN Inverse", "DOWN") Ownable(msg.sender) {}

    /// @notice Sets the vault — only once. After the first set the vault is
    ///         locked: `setVault` reverts `VaultAlreadySet` forever after.
    ///         Owner only. This is the production behavior the NatSpec used
    ///         to only recommend: the token's whole backing guarantee rests
    ///         on no one being able to redirect minting to another vault.
    function setVault(address newVault) external onlyOwner {
        if (newVault == address(0)) revert ZeroAddress();
        if (vault != address(0)) revert VaultAlreadySet();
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

    /// @notice Burns DOWN from `from`. Vault only. The vault burns directly
    ///         from the redeemer's balance on `redeem` — it never receives
    ///         the DOWN and needs no DOWN allowance (see BTCDownVault).
    function burn(address from, uint256 amount) external onlyVault {
        _burn(from, amount);
    }
}
