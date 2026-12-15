// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/// @title MockUSDC — fake dollar stablecoin for local tests (6 decimals)
/// @notice Tests only. Any account can mint to itself. The Phase 2 vault
///         (`BTCDownVaultV2`) requires exactly 6-decimal collateral
///         (`docs/REDESIGN_USDC_1X.md` §1); this mock matches that.
contract MockUSDC is ERC20 {
    constructor() ERC20("Mock USD Coin", "mUSDC") {}

    function decimals() public pure override returns (uint8) {
        return 6;
    }

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }
}
