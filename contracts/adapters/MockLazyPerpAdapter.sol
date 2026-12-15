// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../interfaces/ILazyPerpAdapter.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

/// @title MockLazyPerpAdapter — synchronous mock of the lazy-settlement adapter
/// @notice Implements `docs/LAZY_SETTLEMENT.md` §§1–5 for vault tests of the
///         Phase 2 redesign (USDC collateral, 1x target). The four NAV
///         buckets are kept disjoint — margin (collateral at the venue),
///         unrealized PnL, accrued funding since the credit watermark, and
///         pending fees — and every bucket move (funding credit, partial
///         decrease realization, fee deduction) leaves the NAV identity
///         `margin + unrealizedPnl + accruedFunding - pendingFees`
///         unchanged. `resizeShort` trades only the delta from the actual
///         notional: an increase re-weights the entry and realizes nothing,
///         a decrease realizes the closed fraction pro-rata into margin and
///         keeps the remainder's entry.
/// @dev Simplifications, stated rather than hidden: fills are synchronous at
///      the mock mark price, so `pendingOrder()` is always empty and async
///      behaviour (expiry, maker non-fill, pending orders) is NOT modelled
///      here — that belongs to the real adapter and its fork tests. The
///      one exception is the `setResizeFillBps` test hook, which makes a
///      resize fill only a stated fraction of the delta synchronously, so
///      the vault's drift gate and restatement path
///      (`docs/RECONCILIATION_GATE.md` §§3-4) can be tested end to end. No
///      execution fee is charged on resize; tests inject fees through
///      `addPendingFee`. Maintenance margin is a flat bps of the actual
///      notional, only to give `availableMarginUsd` a stated meaning.
///      Test hooks (`setMarkPrice`, `depositMargin`, `accrueFunding`,
///      `creditFunding`, `addPendingFee`, `deductPendingFee`) are
///      permissionless, like `MockPerpAdapter.setPendingFunding`; only the
///      vault can call `resizeShort`/`closeAll`. No mainnet, no real money.
contract MockLazyPerpAdapter is ILazyPerpAdapter {
    using SafeERC20 for IERC20;

    /// @notice Collateral token held as margin (6 decimals). Set once by
    ///         the test harness; margin transfers move real mock tokens so
    ///         vault cash accounting stays coherent. Transfers convert at
    ///         par (venue margins as if q = 1 — the depeg gap of
    ///         `docs/REDESIGN_USDC_1X.md` §4, stated not modelled).
    IERC20 public collateral;
    address public immutable vault;
    /// @notice Deltas within this band (USD, 18 dec) are a no-op (spec §3).
    ///         A parameter fixed at construction, never silently defaulted
    ///         in the real adapter (spec §7).
    uint256 public immutable dustThresholdUsd;
    /// @notice Maintenance margin as bps of the actual notional (mock only).
    uint256 public immutable maintenanceBps;

    uint256 private _sizeBtc; // 18 decimals
    uint256 private _entryPrice; // 8 decimals
    uint256 private _markPrice; // 8 decimals
    uint256 private _markUpdatedAt;
    uint256 private _marginUsd; // 18 decimals
    int256 private _accruedFundingUsd; // 18 decimals, since the watermark
    uint256 private _pendingFeesUsd; // 18 decimals
    uint256 private _nextOrderId = 1;
    uint256 public resizeFillBps = 10_000; // test hook: fraction of delta filled

    error OnlyVault();
    error CollateralNotSet();
    error WithdrawAboveAvailable();
    error ZeroAddress();
    error ZeroMarkPrice();
    error InsufficientMargin();

    /// @notice A resize filled (synchronously, in this mock). Carries the
    ///         post-event buckets so the NAV history is reconstructible
    ///         off-chain without trusting the adapter (spec §5).
    event ResizeFilled(
        uint256 indexed orderId,
        uint256 targetNotionalUsd,
        bool isIncrease,
        uint256 sizeBtc,
        uint256 fillPrice,
        int256 realizedPnlUsd,
        uint256 marginUsd,
        int256 accruedFundingUsd,
        uint256 pendingFeesUsd
    );
    /// @notice Dust delta: success with no order placed (spec §3).
    event ResizeNoOp(uint256 targetNotionalUsd, uint256 actualNotionalUsd);
    /// @notice Accrued funding credited to margin: bucket move, NAV unchanged.
    event FundingCredited(int256 amountUsd, uint256 marginUsd);
    /// @notice Pending fee deducted from margin: bucket move, NAV unchanged.
    event FeeDeducted(uint256 amountUsd, uint256 marginUsd);
    /// @notice Emergency close settled PnL and funding exactly once.
    event ClosedAll(int256 realizedPnlUsd, int256 fundingSettledUsd, uint256 marginUsd);

    constructor(address vault_, uint256 dustThresholdUsd_, uint256 maintenanceBps_) {
        if (vault_ == address(0)) revert ZeroAddress();
        vault = vault_;
        dustThresholdUsd = dustThresholdUsd_;
        maintenanceBps = maintenanceBps_;
    }

    modifier onlyVault() {
        if (msg.sender != vault) revert OnlyVault();
        _;
    }

    // --- Reads (spec §2) ---

    function shortNotionalUsd() public view override returns (uint256) {
        return (_sizeBtc * _markPrice) / 1e8;
    }

    function shortSizeBtc() external view override returns (uint256) {
        return _sizeBtc;
    }

    function entryPrice() external view override returns (uint256) {
        return _entryPrice;
    }

    function unrealizedPnlUsd(uint256 markPrice_) public view override returns (int256) {
        return _pnlOf(_sizeBtc, markPrice_);
    }

    function accruedFundingUsd() external view override returns (int256) {
        return _accruedFundingUsd;
    }

    function pendingFeesUsd() external view override returns (uint256) {
        return _pendingFeesUsd;
    }

    function marginUsd() external view override returns (uint256) {
        return _marginUsd;
    }

    function availableMarginUsd() external view override returns (uint256) {
        int256 equity = int256(_marginUsd) + _pnlOf(_sizeBtc, _markPrice) + _accruedFundingUsd
            - int256(_pendingFeesUsd);
        uint256 maintenance = (shortNotionalUsd() * maintenanceBps) / 10_000;
        if (equity <= int256(maintenance)) return 0;
        uint256 available = uint256(equity) - maintenance;
        // Withdrawable cash cannot exceed the margin actually posted;
        // unrealized profit becomes cash only when realized (spec §4).
        return available > _marginUsd ? _marginUsd : available;
    }

    function markPrice() external view override returns (uint256 price, uint256 updatedAt) {
        return (_markPrice, _markUpdatedAt);
    }

    function pendingOrder() external pure override returns (PendingOrder memory) {
        // Synchronous mock: a resize fills in the same call, so no order is
        // ever in flight. Async pending behaviour is the real adapter's.
        return PendingOrder(0, 0, false, 0, 0, 0);
    }

    // --- Writes (spec §3) ---

    function resizeShort(uint256 targetNotionalUsd) external override onlyVault returns (uint256 orderId) {
        if (_markPrice == 0) revert ZeroMarkPrice();
        uint256 actual = shortNotionalUsd();
        int256 delta = int256(targetNotionalUsd) - int256(actual);
        if (delta >= 0 ? uint256(delta) <= dustThresholdUsd : uint256(-delta) <= dustThresholdUsd) {
            emit ResizeNoOp(targetNotionalUsd, actual);
            return 0;
        }
        orderId = _nextOrderId++;
        // Partial-fill hook: only this fraction of the delta executes;
        // the remainder is reported drift, never priced as filled.
        delta = (delta * int256(resizeFillBps)) / 10_000;
        if (delta > 0) {
            uint256 addSize = (uint256(delta) * 1e8) / _markPrice;
            // Size-weighted entry; no PnL realized, NAV unchanged (fees aside).
            _entryPrice = (_sizeBtc * _entryPrice + addSize * _markPrice) / (_sizeBtc + addSize);
            _sizeBtc += addSize;
            emit ResizeFilled(
                orderId, targetNotionalUsd, true, addSize, _markPrice, 0, _marginUsd, _accruedFundingUsd, _pendingFeesUsd
            );
        } else {
            uint256 closeSize = (uint256(-delta) * 1e8) / _markPrice;
            if (closeSize > _sizeBtc) closeSize = _sizeBtc;
            int256 realized = _pnlOf(closeSize, _markPrice);
            _applyToMargin(realized);
            _sizeBtc -= closeSize;
            if (_sizeBtc == 0) _entryPrice = 0; // remainder entry unchanged otherwise
            emit ResizeFilled(
                orderId,
                targetNotionalUsd,
                false,
                closeSize,
                _markPrice,
                realized,
                _marginUsd,
                _accruedFundingUsd,
                _pendingFeesUsd
            );
        }
        return orderId;
    }

    function closeAll() external override onlyVault returns (int256 realizedPnlUsd, int256 fundingSettledUsd) {
        realizedPnlUsd = _pnlOf(_sizeBtc, _markPrice);
        fundingSettledUsd = _accruedFundingUsd;
        // PnL, funding and fees settle into margin exactly once; a second
        // call on a flat position returns zeros and moves nothing.
        _applyToMargin(realizedPnlUsd + fundingSettledUsd - int256(_pendingFeesUsd));
        _sizeBtc = 0;
        _entryPrice = 0;
        _accruedFundingUsd = 0;
        _pendingFeesUsd = 0;
        emit ClosedAll(realizedPnlUsd, fundingSettledUsd, _marginUsd);
        return (realizedPnlUsd, fundingSettledUsd);
    }

    function depositMarginUsd(uint256 amountUsd) external override onlyVault {
        if (address(collateral) == address(0)) revert CollateralNotSet();
        collateral.safeTransferFrom(vault, address(this), amountUsd / 1e12);
        _marginUsd += amountUsd;
    }

    function withdrawMarginUsd(uint256 amountUsd) external override onlyVault {
        if (address(collateral) == address(0)) revert CollateralNotSet();
        if (amountUsd > this.availableMarginUsd()) revert WithdrawAboveAvailable();
        _marginUsd -= amountUsd;
        collateral.safeTransfer(vault, amountUsd / 1e12);
    }

    // --- Test hooks (permissionless, mock only) ---

    function setCollateral(address collateral_) external {
        collateral = IERC20(collateral_);
    }


    /// @notice Test hook: fraction (bps) of each resize delta that fills.
    ///         10,000 = full fill (default); 5,000 reproduces the
    ///         half-filled resize of RECONCILIATION_GATE §3.
    function setResizeFillBps(uint256 bps) external {
        resizeFillBps = bps > 10_000 ? 10_000 : bps;
    }

    function setMarkPrice(uint256 price) external {
        _markPrice = price;
        _markUpdatedAt = block.timestamp;
    }

    function depositMargin(uint256 amountUsd) external {
        _marginUsd += amountUsd;
    }

    /// @notice Accrues funding since the watermark (enters the NAV now,
    ///         not again when credited — spec §1).
    function accrueFunding(int256 amountUsd) external {
        _accruedFundingUsd += amountUsd;
    }

    /// @notice Venue credits accrued funding to margin: bucket move only.
    function creditFunding() external {
        int256 amount = _accruedFundingUsd;
        _applyToMargin(amount);
        _accruedFundingUsd = 0;
        emit FundingCredited(amount, _marginUsd);
    }

    function addPendingFee(uint256 amountUsd) external {
        _pendingFeesUsd += amountUsd;
    }

    /// @notice Venue deducts pending fees from margin: bucket move only.
    function deductPendingFee() external {
        uint256 amount = _pendingFeesUsd;
        _applyToMargin(-int256(amount));
        _pendingFeesUsd = 0;
        emit FeeDeducted(amount, _marginUsd);
    }

    // --- Internals ---

    function _pnlOf(uint256 sizeBtc, uint256 markPrice_) internal view returns (int256) {
        if (sizeBtc == 0 || _entryPrice == 0) return 0;
        return (int256(sizeBtc) * (int256(_entryPrice) - int256(markPrice_))) / 1e8;
    }

    /// @dev Margin never goes negative in the mock: a loss beyond the posted
    ///      margin means the venue would have liquidated first, so the mock
    ///      fails closed instead of booking a negative bucket.
    function _applyToMargin(int256 amountUsd) internal {
        int256 next = int256(_marginUsd) + amountUsd;
        if (next < 0) revert InsufficientMargin();
        _marginUsd = uint256(next);
    }
}
