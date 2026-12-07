// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

/// @title BTCDown (DOWN) — token ERC-20 inverso ao bitcoin
/// @notice Supply elástico: só o vault pode cunhar (mint) e queimar (burn).
///         1 DOWN vale, por referência inicial, US$ 100 quando o BTC está a
///         US$ 90.000. O preço real é NAV do vault / supply (ver BTCDownVault).
///         Este token NÃO é uma stablecoin e NÃO promete retorno: ele sobe
///         quando o BTC cai e cai (podendo ir a zero) quando o BTC sobe.
///         MVP educacional, não auditado. Não usar com dinheiro real.
contract BTCDown is ERC20, Ownable {
    /// @notice Endereço do vault, único autorizado a cunhar e queimar.
    address public vault;

    event VaultSet(address indexed oldVault, address indexed newVault);

    error OnlyVault();
    error ZeroAddress();

    constructor() ERC20("BTCDOWN Inverse", "DOWN") Ownable(msg.sender) {}

    /// @notice Define o vault (uma única vez na prática; só o owner).
    /// @dev Em produção, travar esta função após o primeiro set ou usar
    ///      um timelock de governança. No MVP o owner pode trocar o vault.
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

    /// @notice Cunhar DOWN para `to`. Só o vault.
    function mint(address to, uint256 amount) external onlyVault {
        _mint(to, amount);
    }

    /// @notice Queimar DOWN de `from`. Só o vault (o vault usa burn de si
    ///         mesmo após receber os tokens no redeem; ver BTCDownVault).
    function burn(address from, uint256 amount) external onlyVault {
        _burn(from, amount);
    }
}
