// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/extensions/IERC20Metadata.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "../interfaces/IOracle.sol";
import "../interfaces/IExitSwap.sol";

/// @title MockExitSwap — emulated exit-swap venue (REDESIGN §5, scenario 26)
/// @notice Emulation only, labelled as such: no real venue, no real
///         money. Prices the stablecoin at its depeg mark q and BTC at
///         the oracle price (both must be fresh, <= 1h), then applies a
///         flat `impactBps` haircut borne by the redeemer — the
///         scenario-26 stress assumption is 100 bps, set explicitly in
///         tests, never a venue quote. Pays out of its own BTC
///         inventory and reverts when inventory or `minBtcOut` cannot
///         be met, so a failed swap leaves the claim unconsumed.
contract MockExitSwap is IExitSwap, Ownable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    uint256 public constant MAX_PRICE_AGE = 1 hours;
    uint256 internal constant BPS = 10_000;

    IERC20 public immutable collateral; // 6-decimal stablecoin in
    IERC20 public immutable btcToken; // 8-decimal BTC out
    IOracle public immutable btcOracle; // BTC/USD, 8 dec
    IOracle public immutable collateralOracle; // stablecoin USD price q, 8 dec
    uint256 public impactBps; // flat haircut on the redeemer, 0 by default

    event ImpactSet(uint256 impactBps);
    event Swapped(address indexed caller, address indexed recipient, uint256 collateralIn, uint256 btcOut);

    error ZeroAddress();
    error WrongDecimals();
    error ZeroAmount();
    error InvalidImpact();
    error StalePrice();
    error SlippageExceeded(uint256 btcOut, uint256 minBtcOut);
    error InsufficientInventory(uint256 btcOut, uint256 inventory);

    constructor(address collateral_, address btcToken_, address btcOracle_, address collateralOracle_)
        Ownable(msg.sender)
    {
        if (
            collateral_ == address(0) || btcToken_ == address(0) || btcOracle_ == address(0)
                || collateralOracle_ == address(0)
        ) revert ZeroAddress();
        if (IERC20Metadata(collateral_).decimals() != 6) revert WrongDecimals();
        if (IERC20Metadata(btcToken_).decimals() != 8) revert WrongDecimals();
        collateral = IERC20(collateral_);
        btcToken = IERC20(btcToken_);
        btcOracle = IOracle(btcOracle_);
        collateralOracle = IOracle(collateralOracle_);
    }

    function setImpactBps(uint256 impactBps_) external onlyOwner {
        if (impactBps_ >= BPS) revert InvalidImpact();
        impactBps = impactBps_;
        emit ImpactSet(impactBps_);
    }

    function quoteBtcOut(uint256 collateralIn) public view override returns (uint256 btcOut) {
        if (collateralIn == 0) return 0;
        uint256 btcPrice = _freshPrice(btcOracle);
        uint256 q = _freshPrice(collateralOracle);
        // USD value (18 dec): in/1e6 * q/1e8 * 1e18 = in * q * 1e4.
        uint256 usd = collateralIn * q * 1e4;
        // BTC units (8 dec): usd/1e18 / (price/1e8) * 1e8 = usd / (price * 100).
        btcOut = (usd / (btcPrice * 100)) * (BPS - impactBps) / BPS;
    }

    function swapExactIn(uint256 collateralIn, uint256 minBtcOut, address recipient)
        external
        override
        nonReentrant
        returns (uint256 btcOut)
    {
        if (recipient == address(0)) revert ZeroAddress();
        if (collateralIn == 0) revert ZeroAmount();
        btcOut = quoteBtcOut(collateralIn);
        if (btcOut < minBtcOut) revert SlippageExceeded(btcOut, minBtcOut);
        uint256 inventory = btcToken.balanceOf(address(this));
        if (btcOut > inventory) revert InsufficientInventory(btcOut, inventory);
        collateral.safeTransferFrom(msg.sender, address(this), collateralIn);
        if (btcOut > 0) btcToken.safeTransfer(recipient, btcOut);
        emit Swapped(msg.sender, recipient, collateralIn, btcOut);
    }

    function _freshPrice(IOracle oracle) internal view returns (uint256 price) {
        uint256 updatedAt;
        (price, updatedAt) = oracle.getPrice();
        if (price == 0 || updatedAt > block.timestamp || block.timestamp - updatedAt > MAX_PRICE_AGE) {
            revert StalePrice();
        }
    }
}
