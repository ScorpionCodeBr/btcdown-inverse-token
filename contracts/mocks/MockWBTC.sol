// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/// @title MockWBTC — fake wBTC for local tests (8 decimals, like real wBTC)
/// @notice Tests only. Any account can mint to itself.
contract MockWBTC is ERC20 {
    constructor() ERC20("Mock Wrapped BTC", "mWBTC") {}

    function decimals() public pure override returns (uint8) {
        return 8;
    }

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }
}
