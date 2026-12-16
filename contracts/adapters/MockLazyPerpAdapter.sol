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
/// @dev Simplifications, stated rather than hidden: `resizeShort` fills
///      synchronously at the mock mark price (the vault's current
///      two-phase-free path), with the `setResizeFillBps` hook filling
///      only a stated fraction so the drift gate and restatement path
///      (`docs/RECONCILIATION_GATE.md` §§3-4) test end to end. The maker
///      ladder of `docs/MAKER_EXECUTION.md` §§2-4 is modelled separately
///      and opt-in: `placeMakerResize` rests a post-only limit order and
///      the permissionless `advanceExecution` crank reprices it (offset
///      halving toward the mark, never crossing), escalates to taker
///      under the slippage cap at the trigger deadline, and cancels on a
///      stale mark; venue fills are simulated by the
///      `setMakerFillBpsOnAdvance` hook (fraction of the remaining delta
///      filled at the limit on each crank) and taker slippage by
///      `setTakerSlippageBps`. Maker/taker fees (starting parameters
///      1.5/4.5 bps, the simulation cost model — not a venue quote) enter
///      the pending-fees bucket, so the NAV falls by exactly the fee.
///      The vault does not call the ladder yet: wiring it in needs the
///      async two-phase batch release, which remains. No fee is charged
///      on the synchronous resize; tests inject fees through
///      `addPendingFee`. Maintenance margin is a flat bps of the actual
///      notional, only to give `availableMarginUsd` a stated meaning.
///      Test hooks (`setMarkPrice`, `depositMargin`, `accrueFunding`,
///      `creditFunding`, `addPendingFee`, `deductPendingFee`) are
///      permissionless, like `MockPerpAdapter.setPendingFunding`; only the
///      vault can call `resizeShort`/`closeAll`. No mainnet, no real money.
/// @dev The emulated counterparty settles in the mock token itself:
///      realized profit/funding is minted to the adapter (the long side
///      pays), realized losses/fees are paid out to the counterparty
///      sink. Without this the margin bucket was accounting-only and a
///      total redemption after a profitable fall could not settle —
///      the payout exceeded every mock token in existence (AI human-use
///      pass + adversarial re-verification, 2026-12-15). Labelled
///      emulation: a real venue's margin is real balance paid by longs.
interface IMockMintable {
    function mint(address to, uint256 amount) external;
}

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
    uint256 private _collateralBucketUsd; // venue's independent collateral read (gate §2)
    int256 private _accruedFundingUsd; // 18 decimals, since the watermark
    uint256 private _pendingFeesUsd; // 18 decimals
    uint256 private _nextOrderId = 1;
    uint256 public resizeFillBps = 10_000; // test hook: fraction of delta filled
    uint256 public makerFillBpsOnAdvance; // test hook: ladder fill per crank
    uint256 public takerSlippageBps; // test hook: escalation fill slippage

    // Maker ladder starting parameters (docs/MAKER_EXECUTION.md §3; to
    // calibrate with venue measurements, spec §5). Fees in bps x100 so
    // 1.5 bps is representable: fee = notional * feeBpsX100 / 1e6.
    uint256 public constant MAKER_OFFSET_BPS = 2;
    uint256 public constant BATCH_REST = 15 minutes;
    uint256 public constant DEVIATION_REST = 30 minutes;
    uint256 public constant BATCH_ESCALATION = 1 hours;
    uint256 public constant DEVIATION_ESCALATION = 2 hours;
    uint256 public constant SLIPPAGE_CAP_BPS = 10;
    uint256 public constant MAKER_FEE_BPS_X100 = 150;
    uint256 public constant TAKER_FEE_BPS_X100 = 450;
    uint256 public constant MARK_MAX_AGE = 1 hours;

    /// @notice The resting maker order, if any (ladder state; the
    ///         interface view is `pendingOrder()`).
    struct MakerOrder {
        uint256 orderId;
        uint256 targetNotionalUsd;
        bool isIncrease;
        bool isBatch;
        uint256 limitPrice; // 8 decimals, never crossing the mark
        uint256 offsetBps;
        uint256 step;
        uint256 placedAt;
        uint256 stepExpiry;
    }

    MakerOrder public makerOrder;

    /// @notice Sink for realized losses/fees paid to the emulated
    ///         counterparty (the long side). Mock only.
    address public constant COUNTERPARTY = address(0xdead);

    error OnlyVault();
    error CollateralNotSet();
    error WithdrawAboveAvailable();
    error ZeroAddress();
    error ZeroMarkPrice();
    error InsufficientMargin();
    error PendingOrderExists();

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
    /// @notice Maker ladder events (docs/MAKER_EXECUTION.md §4): every
    ///         placement, reprice, fill, escalation and cancel carries the
    ///         trigger, delta, limit, offset step and fee type, so the
    ///         realized execution cost is reconstructible off-chain.
    event MakerOrderPlaced(
        uint256 indexed orderId, bool isBatch, bool isIncrease, int256 deltaUsd, uint256 limitPrice, uint256 offsetBps
    );
    event MakerRepriced(uint256 indexed orderId, uint256 step, uint256 limitPrice, uint256 offsetBps, int256 remainingDeltaUsd);
    event MakerFilled(uint256 indexed orderId, int256 filledDeltaUsd, uint256 fillPrice, uint256 feeUsd, bool isMaker);
    event ExecutionEscalated(uint256 indexed orderId, int256 filledDeltaUsd, uint256 fillPrice, uint256 feeUsd);
    event ExecutionCancelled(uint256 indexed orderId, int256 remainingDeltaUsd, bool staleMark);
    event ExecutionCompleted(uint256 indexed orderId, uint256 actualNotionalUsd);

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

    function collateralBucketUsd() external view override returns (uint256) {
        return _collateralBucketUsd;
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

    function pendingOrder() external view override returns (PendingOrder memory) {
        MakerOrder memory o = makerOrder;
        if (o.orderId == 0) return PendingOrder(0, 0, false, 0, 0, 0);
        int256 remaining = int256(o.targetNotionalUsd) - int256(shortNotionalUsd());
        uint256 sizeBtc = remaining == 0 ? 0 : (uint256(remaining > 0 ? remaining : -remaining) * 1e8) / _markPrice;
        return PendingOrder(o.orderId, o.targetNotionalUsd, o.isIncrease, sizeBtc, o.placedAt, o.stepExpiry);
    }

    // --- Writes (spec §3) ---

    function resizeShort(uint256 targetNotionalUsd) external override onlyVault returns (uint256 orderId) {
        if (_markPrice == 0) revert ZeroMarkPrice();
        if (makerOrder.orderId != 0) revert PendingOrderExists(); // never stack
        uint256 actual = shortNotionalUsd();
        int256 delta = int256(targetNotionalUsd) - int256(actual);
        if (_isDust(delta)) {
            emit ResizeNoOp(targetNotionalUsd, actual);
            return 0;
        }
        orderId = _nextOrderId++;
        // Partial-fill hook: only this fraction of the delta executes;
        // the remainder is reported drift, never priced as filled.
        delta = (delta * int256(resizeFillBps)) / 10_000;
        (uint256 sizeBtc, int256 realized) = _fillDelta(delta, _markPrice);
        emit ResizeFilled(
            orderId, targetNotionalUsd, delta > 0, sizeBtc, _markPrice, realized, _marginUsd, _accruedFundingUsd, _pendingFeesUsd
        );
        return orderId;
    }

    // --- Maker ladder (docs/MAKER_EXECUTION.md §§2-4) ---

    function placeMakerResize(uint256 targetNotionalUsd, bool isBatch)
        external
        override
        onlyVault
        returns (uint256 orderId)
    {
        if (_markPrice == 0) revert ZeroMarkPrice();
        if (makerOrder.orderId != 0) revert PendingOrderExists(); // never stack
        int256 delta = int256(targetNotionalUsd) - int256(shortNotionalUsd());
        if (_isDust(delta)) {
            emit ResizeNoOp(targetNotionalUsd, shortNotionalUsd());
            return 0;
        }
        orderId = _nextOrderId++;
        bool isIncrease = delta > 0;
        uint256 limitPrice = _limitPrice(isIncrease, MAKER_OFFSET_BPS);
        makerOrder = MakerOrder(
            orderId,
            targetNotionalUsd,
            isIncrease,
            isBatch,
            limitPrice,
            MAKER_OFFSET_BPS,
            0,
            block.timestamp,
            block.timestamp + (isBatch ? BATCH_REST : DEVIATION_REST)
        );
        emit MakerOrderPlaced(orderId, isBatch, isIncrease, delta, limitPrice, MAKER_OFFSET_BPS);
        return orderId;
    }

    function advanceExecution() external override returns (bool advanced) {
        MakerOrder memory o = makerOrder;
        if (o.orderId == 0) return false;
        int256 remaining = int256(o.targetNotionalUsd) - int256(shortNotionalUsd());

        // Stale mark: cancel and place nothing until prices agree again.
        if (block.timestamp > _markUpdatedAt + MARK_MAX_AGE) {
            delete makerOrder;
            emit ExecutionCancelled(o.orderId, remaining, true);
            return true;
        }
        if (_isDust(remaining)) {
            delete makerOrder;
            emit ExecutionCompleted(o.orderId, shortNotionalUsd());
            return true;
        }

        uint256 deadline = o.placedAt + (o.isBatch ? BATCH_ESCALATION : DEVIATION_ESCALATION);
        if (block.timestamp >= deadline) {
            // Escalate to taker under the slippage cap: a fill that cannot
            // happen inside the cap does not happen at a worse price; the
            // remainder stays as reported drift (spec §3).
            if (takerSlippageBps > SLIPPAGE_CAP_BPS) {
                delete makerOrder;
                emit ExecutionCancelled(o.orderId, remaining, false);
                return true;
            }
            uint256 fillPrice = o.isIncrease
                ? (_markPrice * (10_000 - takerSlippageBps)) / 10_000
                : (_markPrice * (10_000 + takerSlippageBps)) / 10_000;
            uint256 fee = _chargeFee(remaining, TAKER_FEE_BPS_X100);
            _fillDelta(remaining, fillPrice);
            delete makerOrder;
            emit ExecutionEscalated(o.orderId, remaining, fillPrice, fee);
            emit ExecutionCompleted(o.orderId, shortNotionalUsd());
            return true;
        }

        if (block.timestamp >= o.stepExpiry) {
            // Reprice toward the mark: offset halves (2 -> 1 -> 0), never
            // negative, so the ladder never crosses to chase. At offset 0
            // the order rests at the mark until the escalation deadline.
            o.offsetBps /= 2;
            o.step += 1;
            o.limitPrice = _limitPrice(o.isIncrease, o.offsetBps);
            o.stepExpiry = block.timestamp + (o.isBatch ? BATCH_REST : DEVIATION_REST);
            makerOrder = o;
            emit MakerRepriced(o.orderId, o.step, o.limitPrice, o.offsetBps, remaining);
            return true;
        }

        // Simulated venue fill at the resting limit (test hook): the filled
        // part stands, the remainder continues down the ladder.
        if (makerFillBpsOnAdvance > 0) {
            int256 filled = (remaining * int256(makerFillBpsOnAdvance)) / 10_000;
            if (filled != 0) {
                uint256 fee = _chargeFee(filled, MAKER_FEE_BPS_X100);
                _fillDelta(filled, o.limitPrice);
                emit MakerFilled(o.orderId, filled, o.limitPrice, fee, true);
                int256 left = int256(o.targetNotionalUsd) - int256(shortNotionalUsd());
                if (_isDust(left)) {
                    delete makerOrder;
                    emit ExecutionCompleted(o.orderId, shortNotionalUsd());
                }
            }
        }
        return true;
    }

    function closeAll() external override onlyVault returns (int256 realizedPnlUsd, int256 fundingSettledUsd) {
        delete makerOrder; // emergency close cancels any resting order first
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
        _collateralBucketUsd += amountUsd;
    }

    function withdrawMarginUsd(uint256 amountUsd) external override onlyVault {
        if (address(collateral) == address(0)) revert CollateralNotSet();
        if (amountUsd > this.availableMarginUsd()) revert WithdrawAboveAvailable();
        _marginUsd -= amountUsd;
        _collateralBucketUsd -= amountUsd;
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

    /// @notice Test hook: fraction (bps) of the remaining ladder delta the
    ///         simulated venue fills at the limit on each crank.
    function setMakerFillBpsOnAdvance(uint256 bps) external {
        makerFillBpsOnAdvance = bps > 10_000 ? 10_000 : bps;
    }

    /// @notice Test hook: slippage (bps from the mark) of the escalation
    ///         taker fill; above the cap the escalation must not fill.
    function setTakerSlippageBps(uint256 bps) external {
        takerSlippageBps = bps;
    }

    function setMarkPrice(uint256 price) external {
        _markPrice = price;
        _markUpdatedAt = block.timestamp;
    }

    function depositMargin(uint256 amountUsd) external {
        _marginUsd += amountUsd;
        _collateralBucketUsd += amountUsd;
        // Margin at the venue is token-backed in the emulation too, so
        // the adapter's token balance tracks the margin bucket.
        _counterpartyPayIn(amountUsd);
    }

    /// @notice Test hook: venue-side collateral discrepancy — the venue's
    ///         collateral-balance read moves without the margin bucket
    ///         moving (manual withdrawal, venue adjustment, escrow leak).
    ///         The vault's bucket-sum gate must pause pricing on it.
    function skewCollateralBucket(int256 deltaUsd) external {
        int256 next = int256(_collateralBucketUsd) + deltaUsd;
        if (next < 0) revert InsufficientMargin();
        _collateralBucketUsd = uint256(next);
    }

    /// @notice Test hook: an order the vault never placed appears at the
    ///         venue (manual trade / venue-side action). The vault's
    ///         known-orders gate must treat it as a mismatch, distinct
    ///         from its own resting resize.
    function injectUnknownOrder() external returns (uint256 orderId) {
        if (makerOrder.orderId != 0) revert PendingOrderExists();
        orderId = _nextOrderId++;
        makerOrder = MakerOrder(
            orderId, shortNotionalUsd(), true, false, _markPrice, 0, 0,
            block.timestamp, block.timestamp + BATCH_REST
        );
    }

    /// @notice Test hook: the venue cancels whatever order rests (the
    ///         recovery path after an unknown order is investigated).
    function dropPendingOrder() external {
        delete makerOrder;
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

    function _isDust(int256 delta) internal view returns (bool) {
        return delta >= 0 ? uint256(delta) <= dustThresholdUsd : uint256(-delta) <= dustThresholdUsd;
    }

    /// @dev Post-only limit off the mark: increasing the short is a sell at
    ///      or above the mark, decreasing is a buy at or below it. The
    ///      offset is never negative, so the limit never crosses.
    function _limitPrice(bool isIncrease, uint256 offsetBps) internal view returns (uint256) {
        return isIncrease
            ? (_markPrice * (10_000 + offsetBps)) / 10_000
            : (_markPrice * (10_000 - offsetBps)) / 10_000;
    }

    /// @dev Execution fee into the pending-fees bucket: the NAV falls by
    ///      exactly the fee, recorded as what it was (maker vs taker).
    function _chargeFee(int256 filledDeltaUsd, uint256 feeBpsX100) internal returns (uint256 feeUsd) {
        uint256 notional = uint256(filledDeltaUsd > 0 ? filledDeltaUsd : -filledDeltaUsd);
        feeUsd = (notional * feeBpsX100) / 1_000_000;
        _pendingFeesUsd += feeUsd;
    }

    /// @dev Executes a signed delta at `fillPrice`: increase re-weights the
    ///      entry and realizes nothing; decrease realizes the closed
    ///      fraction pro-rata into margin, remainder entry unchanged.
    function _fillDelta(int256 delta, uint256 fillPrice) internal returns (uint256 sizeBtc, int256 realized) {
        if (delta > 0) {
            sizeBtc = (uint256(delta) * 1e8) / fillPrice;
            _entryPrice = (_sizeBtc * _entryPrice + sizeBtc * fillPrice) / (_sizeBtc + sizeBtc);
            _sizeBtc += sizeBtc;
        } else if (delta < 0) {
            sizeBtc = (uint256(-delta) * 1e8) / fillPrice;
            if (sizeBtc > _sizeBtc) sizeBtc = _sizeBtc;
            realized = _pnlOf(sizeBtc, fillPrice);
            _applyToMargin(realized);
            _sizeBtc -= sizeBtc;
            if (_sizeBtc == 0) _entryPrice = 0;
        }
    }

    function _pnlOf(uint256 sizeBtc, uint256 markPrice_) internal view returns (int256) {
        if (sizeBtc == 0 || _entryPrice == 0) return 0;
        return (int256(sizeBtc) * (int256(_entryPrice) - int256(markPrice_))) / 1e8;
    }

    /// @dev Margin never goes negative in the mock: a loss beyond the posted
    ///      margin means the venue would have liquidated first, so the mock
    ///      fails closed instead of booking a negative bucket. The move is
    ///      settled in mock tokens against the emulated counterparty, so
    ///      `collateral.balanceOf(adapter)` tracks the margin bucket at
    ///      par whenever collateral is wired: profit/funding credited to
    ///      margin arrives as tokens the vault can actually withdraw.
    function _applyToMargin(int256 amountUsd) internal {
        int256 next = int256(_marginUsd) + amountUsd;
        if (next < 0) revert InsufficientMargin();
        _marginUsd = uint256(next);
        int256 nextBucket = int256(_collateralBucketUsd) + amountUsd;
        if (nextBucket < 0) revert InsufficientMargin();
        _collateralBucketUsd = uint256(nextBucket);
        if (amountUsd > 0) {
            _counterpartyPayIn(uint256(amountUsd));
        } else if (amountUsd < 0) {
            _counterpartyPayOut(uint256(-amountUsd));
        }
    }

    /// @dev Counterparty pays `amountUsd` (18 dec) into the adapter in
    ///      mock collateral (6 dec, at par). No-op before collateral is
    ///      wired (pure-accounting fixtures) or if the token cannot mint.
    function _counterpartyPayIn(uint256 amountUsd) internal {
        if (address(collateral) == address(0) || amountUsd < 1e12) return;
        try IMockMintable(address(collateral)).mint(address(this), amountUsd / 1e12) {} catch {}
    }

    /// @dev Adapter pays `amountUsd` (18 dec) of realized loss/fees out
    ///      to the counterparty sink, capped at the token balance held
    ///      (accounting-only fixtures may hold none).
    function _counterpartyPayOut(uint256 amountUsd) internal {
        if (address(collateral) == address(0) || amountUsd < 1e12) return;
        uint256 units = amountUsd / 1e12;
        uint256 balance = collateral.balanceOf(address(this));
        if (units > balance) units = balance;
        if (units > 0) collateral.safeTransfer(COUNTERPARTY, units);
    }
}
