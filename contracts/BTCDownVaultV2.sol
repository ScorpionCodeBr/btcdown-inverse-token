// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/extensions/IERC20Metadata.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "./BTCDown.sol";
import "./interfaces/IOracle.sol";
import "./interfaces/ILazyPerpAdapter.sol";

/// @title BTCDownVaultV2 — Phase 2 vault: USDC collateral, 1x short, weekly batch
/// @notice Implements the accounting of `docs/REDESIGN_USDC_1X.md` and the
///         batch window of `docs/WEEKLY_BATCH.md` for the direction approved
///         on 2026-12-15. One NAV identity, computed one way, for pricing,
///         the short target and reporting:
///         `navUsd = cashUsd + marginUsd + unrealizedPnlUsd
///                  + accruedFundingUsd - pendingFeesUsd`
///         where cash is the vault's stablecoin balance marked at the
///         depeg price q, excluding queued escrow and reserved payouts
///         (queued collateral is not NAV; queued DOWN stays in supply until
///         burned at settlement). Target short notional is `navUsd` (1x);
///         between batches the model NAV is `nav0 * (2 - P/P0)` before
///         funding, fees and depeg marking. A pure 1/P price is impossible
///         to back with finite collateral and is not promised. Volatility
///         decay of a -1x reset product remains; the package removes the
///         execution bleed, not the decay.
/// @dev Stated limits of this step, not hidden: settlement assumes the
///      adapter resize fills synchronously and is confirmed by reading the
///      actual notional in the same transaction (the mock's behaviour);
///      the async two-phase release for a real venue (maker ladder,
///      non-fill policy) is checklist item 4 and not implemented here — a
///      pending order reverts settlement instead of being priced as filled.
///      The intra-epoch deviation trigger is implemented against that same
///      synchronous-fill assumption; the maker ladder itself is not.
///      Restatement (`docs/RECONCILIATION_GATE.md` §4) is implemented: a
///      batch whose resize leaves drift outside the band releases at the
///      struck price only through `restateEpoch` after a 24h grace, with
///      new deposit queueing paused until an in-band resize; deposits
///      queued before the pause still settle (the pause gates queueing,
///      as specified), and an accounting mismatch blocks restatement
///      exactly as it blocks normal settlement.
///      Mint/redemption fees accrue to the NAV (the
///      insurance-fund split is not implemented). The depeg deposit-pause
///      threshold and default payout asset are open sub-decisions
///      (`docs/REDESIGN_USDC_1X.md` §§4-5): collateral is marked at q, but
///      deposits do not pause on depeg yet, and payouts are in the
///      stablecoin. No mainnet, no real money, not audited.
contract BTCDownVaultV2 is Ownable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    uint256 public constant EPOCH_LENGTH = 7 days;
    uint256 public constant MAX_PRICE_AGE = 1 hours;
    uint256 public constant MAX_DIVERGENCE_BPS = 100;
    uint256 public constant MAX_FEE_BPS = 10; // 0.1%, top of the 0.05%-0.1% band
    uint256 public constant RESTATEMENT_GRACE = 24 hours; // RECONCILIATION_GATE §4 starting parameter
    uint256 internal constant BPS = 10_000;

    IERC20 public immutable collateral; // 6-decimal dollar stablecoin
    BTCDown public immutable down;
    IOracle public immutable btcOracle;
    IOracle public immutable collateralOracle; // stablecoin USD price q, 8 dec
    uint256 public immutable anchor;
    uint256 public immutable cutoffSeconds; // requests close this long before epoch end
    uint256 public immutable feeBps; // mint and redemption, each
    uint256 public immutable initialPriceUsd; // USD 18 dec per DOWN, empty-vault price
    uint256 public immutable cashBufferBps; // share of NAV kept as vault cash
    uint256 public immutable driftBandBps; // post-resize release band (item 5)
    uint256 public immutable dustUsd; // drift floor, same as resize dust
    uint256 public immutable deviationBandBps; // intra-epoch trigger band (item 4)

    ILazyPerpAdapter public adapter; // set once, then locked (like BTCDown.setVault)
    uint256 public nextEpochToSettle;
    uint256 public lastResizePriceUsd; // BTC oracle price (8 dec) at last resize
    uint256 public lastResizeAt;
    bool public hedgeActive; // false before bootstrap, terminal, or emergency close
    bool public depositsPaused; // restated drift: no new deposits until in band (§4)
    uint256 public totalQueuedDeposits; // collateral units, all unsettled epochs
    uint256 public totalClaimablePayouts; // collateral units reserved for claims

    struct Epoch {
        uint256 totalDeposits; // collateral units escrowed
        uint256 totalRedemptions; // DOWN escrowed
        bool settled;
        bool terminal; // NAV <= 0 at snapshot: deposits refunded, no mint
        bool restated; // released with drift outside the band (§4)
        uint256 priceUsd; // batch price, USD 18 dec per DOWN (0 if terminal)
        uint256 settledAt;
    }

    mapping(uint256 => Epoch) public epochs;
    mapping(uint256 => mapping(address => uint256)) public queuedDeposit;
    mapping(uint256 => mapping(address => uint256)) public queuedRedemption;
    mapping(uint256 => mapping(address => bool)) public claimed;

    event AdapterSet(address indexed adapter);
    event DepositQueued(uint256 indexed epoch, address indexed user, uint256 amount);
    event RedemptionQueued(uint256 indexed epoch, address indexed user, uint256 amount);
    event DepositCancelled(uint256 indexed epoch, address indexed user, uint256 amount);
    event RedemptionCancelled(uint256 indexed epoch, address indexed user, uint256 amount);
    event EpochSettled(
        uint256 indexed epoch,
        uint256 priceUsd,
        int256 navUsd,
        uint256 totalDeposits,
        uint256 totalRedemptions,
        uint256 mintedDown,
        uint256 payoutCollateral,
        uint256 targetNotionalUsd,
        uint256 actualNotionalUsd,
        bool terminal
    );
    event Claimed(uint256 indexed epoch, address indexed user, uint256 downAmount, uint256 payoutAmount);
    event EpochRestated(
        uint256 indexed epoch,
        uint256 priceUsd,
        int256 navUsd,
        uint256 targetNotionalUsd,
        uint256 actualNotionalUsd,
        int256 signedDriftBps,
        uint256 effectiveLeverageBps
    );
    event DepositsPauseChanged(bool paused, uint256 targetNotionalUsd, uint256 actualNotionalUsd);
    event DeviationAdjusted(
        address indexed caller,
        uint256 referencePriceUsd,
        uint256 triggerPriceUsd,
        uint256 targetNotionalUsd,
        uint256 actualBeforeUsd,
        uint256 actualAfterUsd
    );

    error ZeroAddress();
    error WrongDecimals();
    error AdapterAlreadySet();
    error AdapterNotSet();
    error ZeroAmount();
    error FeeTooHigh();
    error EpochNotEnded();
    error EpochOutOfOrder();
    error CutoffPassed();
    error NothingQueued();
    error EpochNotSettled();
    error AlreadyClaimed();
    error StalePrice();
    error PriceDivergence();
    error AccountingMismatch();
    error PendingOrderExists();
    error DriftTooHigh();
    error InsufficientLiquidity();
    error InvalidDeviationBand();
    error DeviationNotTriggered();
    error HedgeInactive();
    error DepositsPaused();
    error RestatementTooEarly();

    constructor(
        address collateral_,
        address down_,
        address btcOracle_,
        address collateralOracle_,
        uint256 cutoffSeconds_,
        uint256 feeBps_,
        uint256 initialPriceUsd_,
        uint256 cashBufferBps_,
        uint256 driftBandBps_,
        uint256 dustUsd_,
        uint256 deviationBandBps_
    ) Ownable(msg.sender) {
        if (
            collateral_ == address(0) || down_ == address(0) || btcOracle_ == address(0)
                || collateralOracle_ == address(0)
        ) revert ZeroAddress();
        // Exactly 6 decimals, so a wrong token cannot be wired in by
        // mistake (REDESIGN §1); the legacy 8-decimal check does not carry.
        if (IERC20Metadata(collateral_).decimals() != 6) revert WrongDecimals();
        if (feeBps_ > MAX_FEE_BPS) revert FeeTooHigh();
        if (deviationBandBps_ == 0 || deviationBandBps_ >= BPS) revert InvalidDeviationBand();
        collateral = IERC20(collateral_);
        down = BTCDown(down_);
        btcOracle = IOracle(btcOracle_);
        collateralOracle = IOracle(collateralOracle_);
        anchor = block.timestamp;
        cutoffSeconds = cutoffSeconds_;
        feeBps = feeBps_;
        initialPriceUsd = initialPriceUsd_;
        cashBufferBps = cashBufferBps_;
        driftBandBps = driftBandBps_;
        dustUsd = dustUsd_;
        deviationBandBps = deviationBandBps_;
    }

    /// @notice Sets the perp adapter — only once, then locked. The adapter
    ///         is constructed with this vault's address, so it cannot be a
    ///         constructor argument without address prediction.
    function setAdapter(address adapter_) external onlyOwner {
        if (adapter_ == address(0)) revert ZeroAddress();
        if (address(adapter) != address(0)) revert AdapterAlreadySet();
        adapter = ILazyPerpAdapter(adapter_);
        emit AdapterSet(adapter_);
    }

    // --- Epoch clock ---

    function epochEnd(uint256 epoch) public view returns (uint256) {
        return anchor + (epoch + 1) * EPOCH_LENGTH;
    }

    function currentEpoch() public view returns (uint256) {
        return (block.timestamp - anchor) / EPOCH_LENGTH;
    }

    /// @notice Epoch a request submitted now belongs to: after the cutoff
    ///         it rolls to the next epoch automatically and is never priced
    ///         in the closing one (WEEKLY_BATCH §1, anti-gaming).
    function queueEpoch() public view returns (uint256) {
        uint256 epoch = currentEpoch();
        if (block.timestamp >= epochEnd(epoch) - cutoffSeconds) return epoch + 1;
        return epoch;
    }

    // --- NAV identity (REDESIGN §2) ---

    /// @notice Vault cash in USD (18 dec, signed): stablecoin balance
    ///         marked at q, excluding queued escrow and reserved claim
    ///         payouts. Queued collateral counting as NAV would misprice
    ///         every holder. Signed because a reserved payout can exceed
    ///         the current balance while the margin withdrawal that funds
    ///         it is still pending — clamping at zero would overstate the
    ///         NAV and the post-flow short target by the shortfall.
    function cashUsd() public view returns (int256) {
        uint256 balance = collateral.balanceOf(address(this));
        uint256 reserved = totalQueuedDeposits + totalClaimablePayouts;
        uint256 q = _collateralPrice();
        if (balance >= reserved) return int256(_collateralToUsd(balance - reserved, q));
        return -int256(_collateralToUsd(reserved - balance, q));
    }

    /// @notice The single NAV identity. Reporting read: no freshness checks
    ///         (settlement enforces them before pricing anything).
    function navUsd() public view returns (int256) {
        if (address(adapter) == address(0)) return cashUsd();
        (uint256 mark,) = adapter.markPrice();
        return cashUsd() + int256(adapter.marginUsd()) + adapter.unrealizedPnlUsd(mark)
            + adapter.accruedFundingUsd() - int256(adapter.pendingFeesUsd());
    }

    /// @notice DOWN price in USD (18 dec): NAV / supply, initial price when
    ///         the vault is empty, 0 when NAV is terminal.
    function downPriceUsd() public view returns (uint256) {
        uint256 supply = down.totalSupply();
        if (supply == 0) return initialPriceUsd;
        int256 nav = navUsd();
        if (nav <= 0) return 0;
        return (uint256(nav) * 1e18) / supply;
    }

    /// @notice 1x target: target short notional equals NAV (REDESIGN §3).
    function targetShortNotionalUsd() public view returns (uint256) {
        int256 nav = navUsd();
        return nav > 0 ? uint256(nav) : 0;
    }

    /// @notice Signed drift of the actual notional from target, in bps of
    ///         target (the reconciliation measuring instrument, item 5).
    function notionalDriftBps() external view returns (int256) {
        if (address(adapter) == address(0)) return 0;
        uint256 target = targetShortNotionalUsd();
        if (target == 0) return 0;
        int256 diff = int256(adapter.shortNotionalUsd()) - int256(target);
        return (diff * int256(BPS)) / int256(target);
    }

    /// @notice Actual notional / NAV in bps (10,000 = exactly -1x; below =
    ///         under-hedged, above = over-hedged — RECONCILIATION_GATE §1).
    function effectiveLeverageBps() external view returns (uint256) {
        if (address(adapter) == address(0)) return 0;
        int256 nav = navUsd();
        if (nav <= 0) return 0;
        return (adapter.shortNotionalUsd() * BPS) / uint256(nav);
    }

    // --- Queue ---

    function queueDeposit(uint256 amount) external nonReentrant returns (uint256 epoch) {
        if (amount == 0) revert ZeroAmount();
        // Restated drift (§4): new money must not buy a mis-hedged vault
        // unknowingly. Redemption queueing never pauses.
        if (depositsPaused) revert DepositsPaused();
        epoch = queueEpoch();
        collateral.safeTransferFrom(msg.sender, address(this), amount);
        queuedDeposit[epoch][msg.sender] += amount;
        epochs[epoch].totalDeposits += amount;
        totalQueuedDeposits += amount;
        emit DepositQueued(epoch, msg.sender, amount);
    }

    function queueRedemption(uint256 amount) external nonReentrant returns (uint256 epoch) {
        if (amount == 0) revert ZeroAmount();
        epoch = queueEpoch();
        // DOWN escrows in the vault and stays in totalSupply until burned
        // at settlement; its owner keeps the price exposure until then.
        IERC20(address(down)).safeTransferFrom(msg.sender, address(this), amount);
        queuedRedemption[epoch][msg.sender] += amount;
        epochs[epoch].totalRedemptions += amount;
        emit RedemptionQueued(epoch, msg.sender, amount);
    }

    /// @notice Cancellation only before the epoch cutoff; after it the
    ///         request is firm (WEEKLY_BATCH §1).
    function cancelDeposit(uint256 epoch) external nonReentrant {
        if (block.timestamp >= epochEnd(epoch) - cutoffSeconds) revert CutoffPassed();
        uint256 amount = queuedDeposit[epoch][msg.sender];
        if (amount == 0) revert NothingQueued();
        queuedDeposit[epoch][msg.sender] = 0;
        epochs[epoch].totalDeposits -= amount;
        totalQueuedDeposits -= amount;
        collateral.safeTransfer(msg.sender, amount);
        emit DepositCancelled(epoch, msg.sender, amount);
    }

    function cancelRedemption(uint256 epoch) external nonReentrant {
        if (block.timestamp >= epochEnd(epoch) - cutoffSeconds) revert CutoffPassed();
        uint256 amount = queuedRedemption[epoch][msg.sender];
        if (amount == 0) revert NothingQueued();
        queuedRedemption[epoch][msg.sender] = 0;
        epochs[epoch].totalRedemptions -= amount;
        IERC20(address(down)).safeTransfer(msg.sender, amount);
        emit RedemptionCancelled(epoch, msg.sender, amount);
    }

    // --- Settlement (WEEKLY_BATCH §2) ---

    /// @notice Permissionless crank: anyone may settle the next epoch once
    ///         it has ended; the caller receives no value. Epochs settle in
    ///         order and never merge; a late settlement prices at its
    ///         actual snapshot, never at a stale scheduled price.
    function settleEpoch(uint256 epoch) external nonReentrant {
        _settle(epoch, false);
    }

    /// @notice Restatement crank (RECONCILIATION_GATE §4): after the grace
    ///         from the epoch end, anyone may release a batch whose resize
    ///         still leaves drift outside the band, at the price struck
    ///         from the actual buckets — restatement changes no holder's
    ///         claim, it states plainly that the hedge is off target. New
    ///         deposit queueing pauses until an in-band resize; redemption
    ///         queueing and settlement continue. Never available through
    ///         an accounting mismatch: the snapshot gate runs first,
    ///         exactly as in normal settlement. If the resize does land
    ///         in band, this is just a normal settlement.
    function restateEpoch(uint256 epoch) external nonReentrant {
        if (block.timestamp < epochEnd(epoch) + RESTATEMENT_GRACE) {
            revert RestatementTooEarly();
        }
        _settle(epoch, true);
    }

    function _settle(uint256 epoch, bool restate) internal {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (epoch != nextEpochToSettle) revert EpochOutOfOrder();
        if (block.timestamp < epochEnd(epoch)) revert EpochNotEnded();
        Epoch storage e = epochs[epoch];

        // 1. Snapshot with the accounting-mismatch gate (item 5).
        (int256 nav, uint256 q, uint256 supply, uint256 btcPrice) = _snapshot();

        e.settled = true;
        e.settledAt = block.timestamp;
        nextEpochToSettle = epoch + 1;
        totalQueuedDeposits -= e.totalDeposits;

        // Terminal NAV: nobody mints into a dead vault. Deposits refund in
        // full from escrow; queued DOWN burns against a residual of zero
        // or less; the short closes under the emergency path, best effort
        // (a venue that cannot close does not trap the escrow refund).
        if (nav <= 0 && supply > 0) {
            e.terminal = true;
            hedgeActive = false;
            if (e.totalRedemptions > 0) down.burn(address(this), e.totalRedemptions);
            totalClaimablePayouts += e.totalDeposits; // full refunds, claimable
            _topUpMarginFromCash();
            try adapter.closeAll() {} catch {}
            _emitSettled(epoch, e, 0, nav, 0, e.totalDeposits, 0, true);
            return;
        }

        // 2. One batch price for every flow of the epoch.
        uint256 price = supply == 0 ? initialPriceUsd : (uint256(nav) * 1e18) / supply;
        e.priceUsd = price;

        // 3. Net flows at the batch price, fees to the vault.
        (uint256 minted, uint256 payout) = _applyFlows(e, price, q);

        // 4. Resize only the delta toward the post-flow 1x target. Fees
        //    stayed in the vault, so post-flow NAV is read back from the
        //    identity rather than assumed.
        uint256 target = targetShortNotionalUsd();
        adapter.resizeShort(target);

        // 5. Reconcile before release: actual notional within the drift
        //    band of target, or the whole settlement reverts and escrow
        //    stays locked for a retry — unless this is a restatement past
        //    the grace (§4), which releases at the struck price with
        //    deposits paused. A pending or failed order is never priced
        //    as filled either way.
        bool inBand = _driftWithinBand(target);
        if (!inBand && !restate) revert DriftTooHigh();

        _rebalanceCash(target);
        hedgeActive = true;
        if (inBand) {
            lastResizePriceUsd = btcPrice;
            lastResizeAt = block.timestamp;
            _clearDepositsPause(target);
        } else {
            // Reference price stays put: the deviation crank (and the
            // deposit-pause repair path) keeps retrying the resize.
            e.restated = true;
            depositsPaused = true;
            emit EpochRestated(
                epoch, price, nav, target, adapter.shortNotionalUsd(), this.notionalDriftBps(), this.effectiveLeverageBps()
            );
            emit DepositsPauseChanged(true, target, adapter.shortNotionalUsd());
        }
        _emitSettled(epoch, e, price, nav, minted, payout, target, false);
    }

    /// @dev Snapshot reads with the accounting-mismatch gate (item 5):
    ///      fresh, agreeing prices and a PnL that cross-checks against
    ///      size * (entry - mark), or nothing prices. A pending resize
    ///      order also blocks pricing: pending is not filled.
    function _snapshot() internal view returns (int256 nav, uint256 q, uint256 supply, uint256 btcPrice) {
        btcPrice = _freshPrice(btcOracle);
        q = _freshPrice(collateralOracle);
        (uint256 mark, uint256 markAt) = adapter.markPrice();
        if (mark == 0 || markAt > block.timestamp || block.timestamp - markAt > MAX_PRICE_AGE) {
            revert StalePrice();
        }
        uint256 hi = mark > btcPrice ? mark : btcPrice;
        uint256 lo = mark > btcPrice ? btcPrice : mark;
        if (((hi - lo) * BPS) / lo > MAX_DIVERGENCE_BPS) revert PriceDivergence();
        if (adapter.pendingOrder().orderId != 0) revert PendingOrderExists();
        nav = navUsd();
        supply = down.totalSupply();
        _checkPnlCrossCheck(mark, nav);
    }

    /// @dev Drift gate (RECONCILIATION_GATE §3): release requires
    ///      |actual - target| <= max(bandBps * target / 10,000, dust).
    function _driftWithinBand(uint256 target) internal view returns (bool) {
        uint256 actual = adapter.shortNotionalUsd();
        uint256 diff = actual > target ? actual - target : target - actual;
        uint256 band = (target * driftBandBps) / BPS;
        if (band < dustUsd) band = dustUsd;
        return diff <= band;
    }

    function _checkDrift(uint256 target) internal view {
        if (!_driftWithinBand(target)) revert DriftTooHigh();
    }

    /// @dev First in-band resize clears the restatement deposit pause
    ///      automatically (§4) — no manual unpause to forget.
    function _clearDepositsPause(uint256 target) internal {
        if (!depositsPaused) return;
        depositsPaused = false;
        emit DepositsPauseChanged(false, target, adapter.shortNotionalUsd());
    }

    function _emitSettled(
        uint256 epoch,
        Epoch storage e,
        uint256 price,
        int256 nav,
        uint256 minted,
        uint256 payout,
        uint256 target,
        bool terminal
    ) internal {
        emit EpochSettled(
            epoch, price, nav, e.totalDeposits, e.totalRedemptions, minted, payout, target, adapter.shortNotionalUsd(), terminal
        );
    }

    /// @dev Mints/burns the epoch's net flows at the batch price and
    ///      reserves the payout. Aggregate first; per-user claims floor,
    ///      dust stays in the vault (WEEKLY_BATCH §4).
    function _applyFlows(Epoch storage e, uint256 price, uint256 q)
        internal
        returns (uint256 minted, uint256 payout)
    {
        uint256 depositUsd = _collateralToUsd(e.totalDeposits, q);
        minted = (depositUsd * (BPS - feeBps) / BPS * 1e18) / price;
        uint256 payoutUsd = (e.totalRedemptions * price / 1e18) * (BPS - feeBps) / BPS;
        payout = _usdToCollateral(payoutUsd, q);
        if (minted > 0) down.mint(address(this), minted); // claimable, in supply now
        if (e.totalRedemptions > 0) down.burn(address(this), e.totalRedemptions);
        totalClaimablePayouts += payout;
    }

    // --- Deviation trigger (WEEKLY_BATCH §3, MAKER_EXECUTION §2) ---

    /// @notice Whether the intra-epoch deviation crank is due. Reporting
    ///         read for keepers: stale/unreadable prices, a pending order,
    ///         an inactive hedge or a terminal NAV read as not due rather
    ///         than reverting; the crank itself re-checks every gate.
    function deviationAdjustmentNeeded() external view returns (bool) {
        if (!hedgeActive || address(adapter) == address(0) || lastResizePriceUsd == 0) return false;
        if (down.totalSupply() == 0 || navUsd() <= 0) return false;
        if (adapter.pendingOrder().orderId != 0) return false;
        try btcOracle.getPrice() returns (uint256 price, uint256 updatedAt) {
            if (price == 0 || updatedAt > block.timestamp || block.timestamp - updatedAt > MAX_PRICE_AGE) {
                return false;
            }
            // A restatement deposit pause makes the repair crank due even
            // without a fresh deviation (§4: retry until back in band).
            return depositsPaused || _deviationBps(price, lastResizePriceUsd) > deviationBandBps;
        } catch {
            return false;
        }
    }

    /// @notice Permissionless intra-epoch hedge adjustment: when BTC has
    ///         moved strictly more than `deviationBandBps` from the last
    ///         resize reference, resize only the delta back to the 1x NAV
    ///         target. Queued flows are not settled, no batch price is
    ///         struck and the epoch clock does not move — this bounds
    ///         leverage drift without creating a faster exit lane. The
    ///         accounting gate (fresh/agreeing prices, PnL cross-check, no
    ///         pending order) and the post-resize drift gate apply exactly
    ///         as at batch settlement; on any failure nothing changes and
    ///         the reference stays put for a retry. An emergency-closed or
    ///         terminal hedge is never reopened by this crank.
    function adjustForDeviation() external nonReentrant {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (!hedgeActive || lastResizePriceUsd == 0) revert HedgeInactive();
        (int256 nav,, uint256 supply, uint256 btcPrice) = _snapshot();
        if (supply == 0 || nav <= 0) revert HedgeInactive();
        if (!depositsPaused && _deviationBps(btcPrice, lastResizePriceUsd) <= deviationBandBps) {
            revert DeviationNotTriggered();
        }
        uint256 referencePrice = lastResizePriceUsd;
        uint256 actualBefore = adapter.shortNotionalUsd();
        uint256 target = uint256(nav);
        adapter.resizeShort(target);
        _checkDrift(target);
        _rebalanceCash(target);
        _clearDepositsPause(target);
        lastResizePriceUsd = btcPrice;
        lastResizeAt = block.timestamp;
        emit DeviationAdjusted(
            msg.sender, referencePrice, btcPrice, target, actualBefore, adapter.shortNotionalUsd()
        );
    }

    function _deviationBps(uint256 price, uint256 referencePrice) internal pure returns (uint256) {
        uint256 diff = price > referencePrice ? price - referencePrice : referencePrice - price;
        return (diff * BPS) / referencePrice;
    }

    /// @notice Claims a settled epoch's minted DOWN and/or redemption
    ///         payout (full deposit refund on a terminal epoch). Unclaimed
    ///         amounts do not expire into the vault.
    function claim(uint256 epoch) external nonReentrant {
        Epoch storage e = epochs[epoch];
        if (!e.settled) revert EpochNotSettled();
        if (claimed[epoch][msg.sender]) revert AlreadyClaimed();
        uint256 dep = queuedDeposit[epoch][msg.sender];
        uint256 red = queuedRedemption[epoch][msg.sender];
        if (dep == 0 && red == 0) revert NothingQueued();
        claimed[epoch][msg.sender] = true;

        uint256 downAmount;
        uint256 payoutAmount;
        if (e.terminal) {
            payoutAmount = dep; // full refund; redemption shares a zero residual
        } else {
            uint256 q = _collateralPrice();
            if (dep > 0) {
                uint256 depUsd = _collateralToUsd(dep, q);
                downAmount = (depUsd * (BPS - feeBps) / BPS * 1e18) / e.priceUsd;
            }
            if (red > 0) {
                uint256 payoutUsd = (red * e.priceUsd / 1e18) * (BPS - feeBps) / BPS;
                payoutAmount = _usdToCollateral(payoutUsd, q);
            }
        }
        if (downAmount > 0) IERC20(address(down)).safeTransfer(msg.sender, downAmount);
        if (payoutAmount > 0) {
            totalClaimablePayouts -= payoutAmount;
            collateral.safeTransfer(msg.sender, payoutAmount);
        }
        emit Claimed(epoch, msg.sender, downAmount, payoutAmount);
    }

    /// @notice Emergency full close of the short (owner). Risk-reducing
    ///         actions are never gated by the reconciliation checks.
    function emergencyClose() external onlyOwner {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        hedgeActive = false;
        _topUpMarginFromCash();
        adapter.closeAll();
    }

    /// @dev Posts free vault cash (balance beyond escrow and reserved
    ///      payouts) as margin before a full close: the cash buffer sits
    ///      outside the venue, so a realized loss can exceed posted margin
    ///      while the vault as a whole still covers it. Without the top-up
    ///      the close reverts and the short stays open in a dead vault.
    function _topUpMarginFromCash() internal {
        uint256 balance = collateral.balanceOf(address(this));
        uint256 reserved = totalQueuedDeposits + totalClaimablePayouts;
        if (balance <= reserved) return;
        uint256 freeUsd = _collateralToUsd(balance - reserved, _collateralPrice());
        if (freeUsd == 0) return;
        collateral.forceApprove(address(adapter), balance - reserved);
        try adapter.depositMarginUsd(freeUsd) {} catch {}
    }

    // --- Internals ---

    /// @dev Cash moves only for the net payout and margin safety
    ///      (LAZY_SETTLEMENT §4): keep `cashBufferBps` of NAV as vault
    ///      cash, post the excess as margin, withdraw from available
    ///      margin when cash (including reserved payouts) falls short.
    ///      Reverts if reserved payouts cannot be covered — releasing
    ///      claims the vault cannot pay is not an option.
    function _rebalanceCash(uint256 navAfterFlows) internal {
        uint256 q = _collateralPrice();
        uint256 bufferUsd = (navAfterFlows * cashBufferBps) / BPS;
        uint256 wantBalance = totalClaimablePayouts + _usdToCollateral(bufferUsd, q);
        uint256 balance = collateral.balanceOf(address(this));
        if (balance < wantBalance) {
            uint256 shortfallUsd = _collateralToUsd(wantBalance - balance, q);
            uint256 available = adapter.availableMarginUsd();
            uint256 withdraw = shortfallUsd > available ? available : shortfallUsd;
            if (withdraw > 0) adapter.withdrawMarginUsd(withdraw);
            balance = collateral.balanceOf(address(this));
            if (balance < totalClaimablePayouts) revert InsufficientLiquidity();
        } else if (balance > wantBalance) {
            uint256 excessUsd = _collateralToUsd(balance - wantBalance, q);
            if (excessUsd > 0) {
                collateral.forceApprove(address(adapter), _usdToCollateral(excessUsd, q));
                adapter.depositMarginUsd(excessUsd);
            }
        }
    }

    /// @dev PnL cross-check (RECONCILIATION_GATE §2): venue-reported
    ///      unrealized PnL must agree with size * (entry - mark) within
    ///      the larger of US$ 1 and 1 bp of NAV — rounding room, not
    ///      disagreement room.
    function _checkPnlCrossCheck(uint256 mark, int256 nav) internal view {
        uint256 size = adapter.shortSizeBtc();
        if (size == 0) return;
        int256 implied = (int256(size) * (int256(adapter.entryPrice()) - int256(mark))) / 1e8;
        int256 reported = adapter.unrealizedPnlUsd(mark);
        int256 diff = reported > implied ? reported - implied : implied - reported;
        uint256 navAbs = nav >= 0 ? uint256(nav) : uint256(-nav);
        uint256 tolerance = navAbs / BPS;
        if (tolerance < 1e18) tolerance = 1e18; // US$ 1
        if (uint256(diff) > tolerance) revert AccountingMismatch();
    }

    function _freshPrice(IOracle oracle) internal view returns (uint256 price) {
        uint256 updatedAt;
        (price, updatedAt) = oracle.getPrice();
        if (price == 0 || updatedAt > block.timestamp || block.timestamp - updatedAt > MAX_PRICE_AGE) {
            revert StalePrice();
        }
    }

    function _collateralPrice() internal view returns (uint256 q) {
        (q,) = collateralOracle.getPrice();
        if (q == 0) q = 1e8;
    }

    /// @dev Collateral units (6 dec) marked at q (8 dec) -> USD (18 dec).
    function _collateralToUsd(uint256 amount, uint256 q) internal pure returns (uint256) {
        return amount * q * 1e4; // (amount/1e6) * (q/1e8) dollars, scaled to 18 dec
    }

    /// @dev USD (18 dec) -> collateral units (6 dec) at q (8 dec), floored.
    function _usdToCollateral(uint256 usd, uint256 q) internal pure returns (uint256) {
        return usd / (1e4 * q); // inverse of _collateralToUsd, floored
    }
}
