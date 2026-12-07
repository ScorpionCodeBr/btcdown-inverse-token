// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/// @title MockWBTC — wBTC falso para testes locais (8 decimais, como o wBTC real)
/// @notice Apenas para testes. Qualquer conta pode cunhar (mint) para si.
contract MockWBTC is ERC20 {
    constructor() ERC20("Mock Wrapped BTC", "mWBTC") {}

    function decimals() public pure override returns (uint8) {
        return 8;
    }

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }
}
