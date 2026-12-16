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
import "./interfaces/IExitSwap.sol";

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
/// @dev Two settlement paths share one pricing core. `settleEpoch` is the
///      synchronous path (resize confirmed in the same transaction, the
///      mock's behaviour). `beginEpochSettlement` is the async two-phase
///      release (checklist item 4): phase 1 strikes the batch price,
///      applies the flows and places the maker-ladder resize; claims stay
///      locked (`EpochNotSettled`) until `finalizeEpochSettlement`
///      reconciles the venue's actual notional within the drift band —
///      a pending or failed order is never priced as filled, escrow does
///      not reopen for cancellation, and later epochs cannot price ahead
///      of an unreleased batch. A ladder that ends unfilled (slippage cap,
///      stale-mark cancel) is retried permissionlessly with
///      `retryEpochResize`, re-targeted at the then-current NAV; past the
///      restatement grace, `restateEpoch` releases a priced batch with
///      drift exactly as on the synchronous path. The deviation crank
///      does not run while a batch is priced-but-unreleased (one owner of
///      the resize at a time). The deviation crank itself also routes
///      through the ladder (`beginDeviationAdjustment` places the maker
///      resize with the deviation leash, `finalizeDeviationAdjustment`
///      reconciles before the reference price moves, an unfilled ladder
///      is retried permissionlessly re-targeted at the current NAV);
///      `adjustForDeviation` remains the synchronous path (margin-safety
///      bypass, MAKER_EXECUTION §2) and cannot run over a pending ladder
///      adjustment, nor can a batch price over one. The
///      target frozen at pricing can go stale by the price move during
///      the ladder's leash, which the drift band and the post-release
///      deviation trigger bound. Maker/taker fees land in the pending-
///      fees bucket after pricing, so the frozen target is pre-fee by at
///      most the fee on the delta (well inside the drift band).
///      Restatement (`docs/RECONCILIATION_GATE.md` §4) is implemented: a
///      batch whose resize leaves drift outside the band releases at the
///      struck price only through `restateEpoch` after a 24h grace, with
///      new deposit queueing paused until an in-band resize; deposits
///      queued before the pause still settle (the pause gates queueing,
///      as specified), and an accounting mismatch blocks restatement
///      exactly as it blocks normal settlement.
///      Mint/redemption fees accrue to the NAV except the
///      `insuranceSplitBps` share earmarked to the insurance fund
///      (excluded from the NAV identity, held as vault cash, never
///      minted against; default split 0 until calibrated). The depeg
///      deposit-pause mechanism is implemented (`depegPauseThresholdQ`,
///      REDESIGN §4) but ships disabled (threshold 0): the threshold
///      value is still the owner's open sub-decision, so no value is
///      silently adopted here. When enabled, new deposit queueing
///      pauses while a fresh q is below the threshold (or q cannot be
///      verified fresh); redemption queueing, cancellation, settlement
///      of already-queued deposits and claims never pause on depeg.
///      The default payout asset remains an open sub-decision
///      (REDESIGN §5) and payouts are in the stablecoin; a redeemer may
///      opt in per claim to an exit swap into BTC (`claimInBtc`)
///      through a router wired once by the owner, bearing the swap
///      cost under their own `minBtcOut` — the mechanism adopts no
///      default. The win-in-the-fall / stop-in-the-rise intelligence
///      (`docs/INTELLIGENCE.md`) is implemented as an opt-in exposure
///      state machine, disabled by default: while disabled the target
///      is exactly the adopted pure weekly -1x. Enabling requires the
///      owner to supply every threshold explicitly (no threshold is
///      adopted by shipping the mechanism); the cycle state (entry,
///      peak, trough) then persists across weekly batches, which
///      resize to the current target exposure instead of restoring
///      1x. No mainnet,
///      no real money, not audited.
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
    IExitSwap public exitSwap; // opt-in BTC payout router, set once, may stay unset
    IERC20 public payoutBtc; // 8-decimal BTC token the router pays
    uint256 public nextEpochToSettle;
    uint256 public lastResizePriceUsd; // BTC oracle price (8 dec) at last resize
    uint256 public lastResizeAt;
    bool public hedgeActive; // false before bootstrap, terminal, or emergency close
    bool public depositsPaused; // restated drift: no new deposits until in band (§4)
    uint256 public insuranceFundUsd; // earmarked, excluded from NAV (18 dec)
    uint256 public insuranceSplitBps; // share of mint/redemption fees to insurance
    uint256 public depegPauseThresholdQ; // 8 dec; 0 = depeg pause disabled (undecided)
    uint256 public totalQueuedDeposits; // collateral units, all unsettled epochs
    uint256 public expectedOrderId; // maker order this vault placed (gate §2 known-orders); 0 = none
    uint256 public totalClaimablePayouts; // collateral units reserved for claims

    /// @notice Owner-supplied intelligence thresholds (INTELLIGENCE.md).
    ///         All values in bps. Take-profit steps cut exposure as BTC
    ///         falls from the cycle peak; adverse steps cut as it rises
    ///         from the cycle entry; reversal steps cut on a rebound
    ///         from the trough after a fall of at least
    ///         `reversalMinFallBps`. Re-entry: a new trough
    ///         `reentryDropBps` below the trough that preceded a
    ///         reversal cut restores the take-profit level, and
    ///         `reentryWeeks` after the last cut a weekly batch starts
    ///         a fresh cycle. No values ship as defaults — enabling
    ///         without choosing them is impossible.
    struct IntelligenceParams {
        uint256 tp1FallBps;
        uint256 tp1ExposureBps;
        uint256 tp2FallBps;
        uint256 tp2ExposureBps;
        uint256 tp3FallBps;
        uint256 tp3ExposureBps;
        uint256 adverse1RiseBps;
        uint256 adverse1ExposureBps;
        uint256 adverse2RiseBps;
        uint256 adverse2ExposureBps;
        uint256 reversalMinFallBps;
        uint256 reversal1ReboundBps;
        uint256 reversal1ExposureBps;
        uint256 reversal2ReboundBps;
        uint256 reversal2ExposureBps;
        uint256 reentryDropBps;
        uint256 reentryWeeks;
    }

    bool public intelligenceEnabled; // off until owner enables adopted params (hedge must be live)
    // Internal: a public 17-field struct getter exceeds the compiler
    // stack; holders read the thresholds via the two views below.
    IntelligenceParams internal intelligenceParams;
    uint256 public exposureBps = BPS; // target short / NAV; BPS while disabled
    uint256 public cycleEntryPriceUsd; // BTC price (8 dec) at cycle start
    uint256 public cyclePeakPriceUsd; // highest cranked price since entry
    uint256 public cycleTroughPriceUsd; // lowest cranked price since entry
    uint256 public reversalCutTroughUsd; // trough in force at last reversal cut; 0 = none
    uint256 public lastExposureCutAt; // timestamp of last exposure cut; 0 = none
    bool public exposureRestorePending; // disabled below 1x: deviation crank restores

    struct Epoch {
        uint256 totalDeposits; // collateral units escrowed
        uint256 totalRedemptions; // DOWN escrowed
        bool settled;
        bool terminal; // NAV <= 0 at snapshot: deposits refunded, no mint
        bool restated; // released with drift outside the band (§4)
        uint256 priceUsd; // batch price, USD 18 dec per DOWN (0 if terminal)
        uint256 collateralQ; // stablecoin mark q at pricing, 8 dec
        uint256 settledAt;
    }

    /// @notice Phase-1 record of an async batch: priced and flows applied,
    ///         resize in flight, claims not yet released. Kept apart from
    ///         `Epoch` so `settled` keeps meaning exactly "claimable".
    struct PendingBatch {
        bool priced;
        int256 navUsd; // snapshot NAV the price was struck from
        uint256 mintedDown;
        uint256 payoutCollateral;
        uint256 targetNotionalUsd; // frozen at pricing; retry re-targets
        uint256 pricedAt;
    }

    /// @notice In-flight async deviation adjustment: maker resize placed,
    ///         reference price not yet moved. One owner of the resize at
    ///         a time — batch pricing and the synchronous crank wait for
    ///         it, and its finalize/retry cranks are permissionless.
    struct PendingDeviation {
        bool active;
        uint256 referencePriceUsd; // lastResizePriceUsd when triggered
        uint256 triggerPriceUsd; // BTC price the target was struck at
        uint256 targetNotionalUsd; // frozen at trigger; retry re-targets
        uint256 actualBeforeUsd;
        uint256 begunAt;
    }

    /// @notice What prompted a gate evaluation (RECONCILIATION_GATE §5).
    enum GateTrigger {
        BatchPricing,
        BatchRelease,
        Deviation,
        Restatement,
        Intelligence
    }

    /// @notice One gate evaluation's measured values and verdict (§§2-3, 5):
    ///         every §2 check's reading, so any holder can reproduce the
    ///         verdict from the event or from `gateState()` — no second,
    ///         divergent drift computation anywhere.
    struct GateState {
        bool accountingPass; // §2: fresh/agreeing prices, PnL cross-check, no pending order
        bool driftInBand; // §3: |actual - target| within band/dust
        uint256 targetNotionalUsd;
        uint256 actualNotionalUsd;
        int256 signedDriftBps; // of target; 10,000 if target 0 and a short is open
        uint256 effectiveLeverageBps; // actual / NAV; 10,000 = exactly -1x
        int256 pnlReportedUsd;
        int256 pnlImpliedUsd; // size * (entry - mark)
        uint256 pnlToleranceUsd; // max(US$ 1, 1 bp of NAV)
        uint256 markPrice; // venue mark, 8 dec (0 if unreadable)
        uint256 oraclePrice; // BTC oracle, 8 dec (0 if unreadable)
        uint256 divergenceBps; // mark vs oracle
        uint256 collateralQ; // stablecoin mark q, 8 dec (venue-margin gap vs q=1 is visible here)
        uint256 pendingOrderId;
        uint256 marginUsd; // venue margin bucket read
        uint256 collateralBucketUsd; // venue's independent collateral-balance read
        uint256 bucketDiffUsd; // |margin - collateral bucket| (bucket-sum check, §2)
        uint256 expectedOrderId; // order this vault placed; pending must be 0 or this
        bool knownOrder; // pending is none or the vault's own (known-orders, §2)
    }

    /// @notice In-flight async intelligence adjustment: a trigger moved
    ///         the target exposure and its resize rests on the maker
    ///         ladder (deviation leash). One owner of the resize at a
    ///         time, exactly as `PendingDeviation`; the exposure state
    ///         has already stepped, the hedge catches up at finalize.
    struct PendingIntelligence {
        bool active;
        uint256 triggerPriceUsd; // BTC price the step was struck at
        uint256 exposureBpsBefore;
        uint256 exposureBpsAfter;
        uint256 targetNotionalUsd; // frozen at trigger; retry re-targets
        uint256 begunAt;
    }

    PendingDeviation public pendingDeviation;
    PendingIntelligence public pendingIntelligence;
    mapping(uint256 => Epoch) public epochs;
    mapping(uint256 => PendingBatch) public pendingBatch;
    mapping(uint256 => mapping(address => uint256)) public queuedDeposit;
    mapping(uint256 => mapping(address => uint256)) public queuedRedemption;
    mapping(uint256 => mapping(address => bool)) public claimed;

    event AdapterSet(address indexed adapter);
    event ExitSwapSet(address indexed router, address indexed btcToken);
    event ClaimedInBtc(uint256 indexed epoch, address indexed user, uint256 payoutCollateral, uint256 btcOut);
    event InsuranceSplitSet(uint256 splitBps);
    event DepegPauseThresholdSet(uint256 thresholdQ);
    event InsuranceDeposited(address indexed from, uint256 amount, uint256 insuranceFundUsd);
    event InsuranceWithdrawn(address indexed to, uint256 amount, uint256 insuranceFundUsd);
    event FeesEarmarkedToInsurance(uint256 feeUsd, uint256 toInsuranceUsd, uint256 insuranceFundUsd);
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
    event EpochPriced(
        uint256 indexed epoch,
        uint256 priceUsd,
        int256 navUsd,
        uint256 targetNotionalUsd,
        uint256 actualNotionalUsd,
        uint256 orderId
    );
    event EpochResizeRetried(
        uint256 indexed epoch, uint256 targetNotionalUsd, uint256 actualNotionalUsd, uint256 orderId
    );
    event DeviationAdjustmentBegun(
        address indexed caller,
        uint256 referencePriceUsd,
        uint256 triggerPriceUsd,
        uint256 targetNotionalUsd,
        uint256 actualBeforeUsd,
        uint256 orderId
    );
    event DeviationResizeRetried(
        uint256 targetNotionalUsd, uint256 actualNotionalUsd, uint256 orderId
    );
    /// @notice Every gate evaluation that does not revert (§5). A failing
    ///         evaluation reverts with its specific error, which rolls the
    ///         event back with the rest of the transaction — the failing
    ///         verdict stays reproducible off the revert path via the
    ///         non-reverting `gateState()` view.
    event GateEvaluated(
        GateTrigger indexed trigger,
        bool accountingPass,
        bool driftInBand,
        uint256 targetNotionalUsd,
        uint256 actualNotionalUsd,
        int256 signedDriftBps,
        uint256 effectiveLeverageBps,
        int256 pnlReportedUsd,
        int256 pnlImpliedUsd,
        uint256 pnlToleranceUsd,
        uint256 markPrice,
        uint256 oraclePrice,
        uint256 divergenceBps,
        uint256 collateralQ,
        uint256 pendingOrderId
    );
    /// @notice Companion to GateEvaluated (§§2, 5): the bucket-sum and
    ///         known-orders readings of the same evaluation, split into
    ///         a second event because one flat event with every §2 value
    ///         exceeds the compiler stack. Same transaction, same verdict.
    event GateAccountingEvaluated(
        GateTrigger indexed trigger,
        uint256 marginUsd,
        uint256 collateralBucketUsd,
        uint256 bucketDiffUsd,
        uint256 expectedOrderId,
        bool knownOrder
    );
    event DeviationAdjusted(
        address indexed caller,
        uint256 referencePriceUsd,
        uint256 triggerPriceUsd,
        uint256 targetNotionalUsd,
        uint256 actualBeforeUsd,
        uint256 actualAfterUsd
    );
    event IntelligenceEnabled(uint256 entryPriceUsd);
    event IntelligenceDisabled(uint256 exposureBpsBefore);
    event IntelligenceExposureChanged(
        uint256 priceUsd, uint256 exposureBpsBefore, uint256 exposureBpsAfter, uint256 targetNotionalUsd
    );
    event IntelligenceCycleReset(uint256 priceUsd);
    event IntelligenceAdjustmentBegun(
        address indexed caller,
        uint256 triggerPriceUsd,
        uint256 exposureBpsBefore,
        uint256 exposureBpsAfter,
        uint256 targetNotionalUsd,
        uint256 orderId
    );
    event IntelligenceResizeRetried(
        uint256 targetNotionalUsd, uint256 actualNotionalUsd, uint256 orderId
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
    error UnknownOrder(uint256 pendingOrderId, uint256 expectedOrderId);
    error BucketSumMismatch(uint256 marginUsd, uint256 collateralBucketUsd);
    error PendingOrderExists();
    error DriftTooHigh();
    error InsufficientLiquidity();
    error InvalidDeviationBand();
    error DeviationNotTriggered();
    error HedgeInactive();
    error DepositsPaused();
    error RestatementTooEarly();
    error EpochAlreadyPriced();
    error EpochNotPriced();
    error BatchReleasePending();
    error DeviationAdjustmentPending();
    error NoDeviationAdjustmentPending();
    error InvalidInsuranceSplit();
    error InsufficientInsuranceBalance();
    error InvalidDepegThreshold();
    error DepegDepositPause(uint256 q, uint256 thresholdQ);
    error ExitSwapNotSet();
    error ExitSwapAlreadySet();
    error NoPayoutToSwap();
    error ExitSwapSlippage(uint256 btcOut, uint256 minBtcOut);
    error IntelligenceNotEnabled();
    error IntelligenceAdjustmentPending();
    error NoIntelligenceAdjustmentPending();
    error InvalidIntelligenceParams();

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

    /// @notice Wires the opt-in exit-swap router and its BTC token —
    ///         only once, then locked. Leaving it unset keeps every
    ///         payout in the stablecoin; wiring it adopts no default
    ///         payout asset (REDESIGN §5 sub-decision stays open).
    function setExitSwap(address router_, address btcToken_) external onlyOwner {
        if (router_ == address(0) || btcToken_ == address(0)) revert ZeroAddress();
        if (address(exitSwap) != address(0)) revert ExitSwapAlreadySet();
        if (IERC20Metadata(btcToken_).decimals() != 8) revert WrongDecimals();
        exitSwap = IExitSwap(router_);
        payoutBtc = IERC20(btcToken_);
        emit ExitSwapSet(router_, btcToken_);
    }

    // --- Insurance fund (excluded from NAV, held as vault cash) ---

    /// @notice Owner sets the share of mint/redemption fees earmarked to
    ///         insurance (0 = all fees to NAV, the uncalibrated default).
    function setInsuranceSplitBps(uint256 splitBps) external onlyOwner {
        if (splitBps > BPS) revert InvalidInsuranceSplit();
        insuranceSplitBps = splitBps;
        emit InsuranceSplitSet(splitBps);
    }

    /// @notice Anyone may top up insurance; it mints nothing and does not
    ///         move the NAV or the DOWN price.
    function depositInsurance(uint256 amount) external nonReentrant {
        if (amount == 0) revert ZeroAmount();
        collateral.safeTransferFrom(msg.sender, address(this), amount);
        insuranceFundUsd += _collateralToUsd(amount, _collateralPrice());
        emit InsuranceDeposited(msg.sender, amount, insuranceFundUsd);
    }

    /// @notice Owner withdraws insurance collateral, capped at the
    ///         earmark's marked value and at cash beyond escrow/payouts,
    ///         so holder money can never leave through this path.
    function withdrawInsurance(address to, uint256 amount) external onlyOwner nonReentrant {
        if (to == address(0)) revert ZeroAddress();
        if (amount == 0) revert ZeroAmount();
        uint256 valueUsd = _collateralToUsd(amount, _collateralPrice());
        uint256 balance = collateral.balanceOf(address(this));
        uint256 reserved = totalQueuedDeposits + totalClaimablePayouts;
        if (valueUsd > insuranceFundUsd || amount > (balance > reserved ? balance - reserved : 0)) {
            revert InsufficientInsuranceBalance();
        }
        insuranceFundUsd -= valueUsd;
        collateral.safeTransfer(to, amount);
        emit InsuranceWithdrawn(to, amount, insuranceFundUsd);
    }

    // --- Depeg deposit pause (REDESIGN §4; threshold undecided) ---

    /// @notice Owner sets the depeg threshold q (8 dec) below which new
    ///         deposit queueing pauses; 0 disables the pause. The
    ///         proposed starting value in REDESIGN §4 is q < 0.98, but
    ///         that is the owner's sub-decision — the vault ships with
    ///         0 so no threshold is adopted by default. A threshold
    ///         above the peg (q > 1) would pause deposits at par and
    ///         is rejected as a wiring mistake.
    function setDepegPauseThresholdQ(uint256 thresholdQ) external onlyOwner {
        if (thresholdQ > 1e8) revert InvalidDepegThreshold();
        depegPauseThresholdQ = thresholdQ;
        emit DepegPauseThresholdSet(thresholdQ);
    }

    /// @notice True while new deposit queueing is paused on depeg:
    ///         threshold enabled and (fresh q below it, or q cannot be
    ///         verified fresh — new money does not enter on an
    ///         unverifiable peg). At q == threshold deposits resume.
    ///         Reporting read: never reverts.
    function depegDepositPauseActive() public view returns (bool) {
        uint256 threshold = depegPauseThresholdQ;
        if (threshold == 0) return false;
        (uint256 q, uint256 updatedAt) = collateralOracle.getPrice();
        if (q == 0 || updatedAt > block.timestamp || block.timestamp - updatedAt > MAX_PRICE_AGE) {
            return true;
        }
        return q < threshold;
    }

    // --- Intelligence: opt-in exposure state machine (INTELLIGENCE.md) ---

    /// @notice Council-adopted intelligence thresholds (2026-12-15,
    ///         docs/OWNER_DECISIONS.md #1): stop-only persistent rules.
    ///         Take-profit exposures stay at 100% -- cutting into a fall
    ///         surrendered roughly half the fall gain in emulation, and
    ///         the product is judged by net profit when BTC falls. The
    ///         intelligence exits on the way up instead: adverse
    ///         +10%/+20% from entry cuts to 50%/0, rebound +7.5%/+15%
    ///         from the trough after a >=10% fall cuts to 50%/0, trend
    ///         resumption 2% below the reversal-cut trough restores 1x,
    ///         and a 4-week time re-entry starts a fresh cycle.
    function adoptedIntelligenceParams() public pure returns (IntelligenceParams memory) {
        return IntelligenceParams({
            tp1FallBps: 1000, tp1ExposureBps: BPS,
            tp2FallBps: 2000, tp2ExposureBps: BPS,
            tp3FallBps: 3000, tp3ExposureBps: BPS,
            adverse1RiseBps: 1000, adverse1ExposureBps: 5000,
            adverse2RiseBps: 2000, adverse2ExposureBps: 0,
            reversalMinFallBps: 1000,
            reversal1ReboundBps: 750, reversal1ExposureBps: 5000,
            reversal2ReboundBps: 1500, reversal2ExposureBps: 0,
            reentryDropBps: 200, reentryWeeks: 4
        });
    }

    /// @notice Owner enables the intelligence with explicit thresholds
    ///         and starts a fresh cycle at the current fresh BTC price,
    ///         at full 1x exposure. Shipping the mechanism adopts no
    ///         threshold: every number is the owner's choice here, and
    ///         while disabled the vault is the pure weekly -1x. Only
    ///         over a live hedge with no resize in flight, so the cycle
    ///         anchors to a real position.
    function enableIntelligence(IntelligenceParams calldata p) external onlyOwner {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (!hedgeActive || down.totalSupply() == 0) revert HedgeInactive();
        if (pendingBatch[nextEpochToSettle].priced) revert BatchReleasePending();
        if (pendingDeviation.active) revert DeviationAdjustmentPending();
        if (pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        _validateIntelligenceParams(p);
        intelligenceParams = p;
        intelligenceEnabled = true;
        exposureBps = BPS;
        exposureRestorePending = false;
        uint256 price = _freshPrice(btcOracle);
        cycleEntryPriceUsd = price;
        cyclePeakPriceUsd = price;
        cycleTroughPriceUsd = price;
        reversalCutTroughUsd = 0;
        lastExposureCutAt = 0;
        emit IntelligenceEnabled(price);
    }

    /// @notice Owner disables the intelligence: the target returns to
    ///         pure 1x immediately, and if exposure had been cut the
    ///         deviation crank becomes due at once to resize back —
    ///         disabling never leaves a silently reduced hedge.
    function disableIntelligence() external onlyOwner {
        if (!intelligenceEnabled) revert IntelligenceNotEnabled();
        // Disabling mid-ladder would retarget the hedge under a resting
        // order; finalize/retry (permissionless) or emergency first.
        if (pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        uint256 before = exposureBps;
        intelligenceEnabled = false;
        exposureBps = BPS;
        exposureRestorePending = before < BPS && hedgeActive;
        reversalCutTroughUsd = 0;
        lastExposureCutAt = 0;
        emit IntelligenceDisabled(before);
    }

    /// @notice Take-profit and adverse thresholds in force (bps).
    function intelligenceCutParams()
        external
        view
        returns (
            uint256 tp1FallBps,
            uint256 tp1ExposureBps,
            uint256 tp2FallBps,
            uint256 tp2ExposureBps,
            uint256 tp3FallBps,
            uint256 tp3ExposureBps,
            uint256 adverse1RiseBps,
            uint256 adverse1ExposureBps,
            uint256 adverse2RiseBps,
            uint256 adverse2ExposureBps
        )
    {
        IntelligenceParams storage p = intelligenceParams;
        return (
            p.tp1FallBps,
            p.tp1ExposureBps,
            p.tp2FallBps,
            p.tp2ExposureBps,
            p.tp3FallBps,
            p.tp3ExposureBps,
            p.adverse1RiseBps,
            p.adverse1ExposureBps,
            p.adverse2RiseBps,
            p.adverse2ExposureBps
        );
    }

    /// @notice Reversal and re-entry thresholds in force (bps / weeks).
    function intelligenceReversalParams()
        external
        view
        returns (
            uint256 reversalMinFallBps,
            uint256 reversal1ReboundBps,
            uint256 reversal1ExposureBps,
            uint256 reversal2ReboundBps,
            uint256 reversal2ExposureBps,
            uint256 reentryDropBps,
            uint256 reentryWeeks
        )
    {
        IntelligenceParams storage p = intelligenceParams;
        return (
            p.reversalMinFallBps,
            p.reversal1ReboundBps,
            p.reversal1ExposureBps,
            p.reversal2ReboundBps,
            p.reversal2ExposureBps,
            p.reentryDropBps,
            p.reentryWeeks
        );
    }

    function _validateIntelligenceParams(IntelligenceParams calldata p) internal pure {
        bool tpOk = p.tp1FallBps > 0 && p.tp1FallBps < p.tp2FallBps && p.tp2FallBps < p.tp3FallBps
            && p.tp3FallBps < BPS && p.tp1ExposureBps <= BPS && p.tp2ExposureBps <= p.tp1ExposureBps
            && p.tp3ExposureBps <= p.tp2ExposureBps;
        bool adverseOk = p.adverse1RiseBps > 0 && p.adverse1RiseBps < p.adverse2RiseBps
            && p.adverse2RiseBps <= BPS && p.adverse1ExposureBps <= BPS
            && p.adverse2ExposureBps <= p.adverse1ExposureBps;
        bool reversalOk = p.reversalMinFallBps > 0 && p.reversalMinFallBps < BPS
            && p.reversal1ReboundBps > 0 && p.reversal1ReboundBps < p.reversal2ReboundBps
            && p.reversal2ReboundBps <= BPS && p.reversal1ExposureBps <= BPS
            && p.reversal2ExposureBps <= p.reversal1ExposureBps && p.reentryDropBps > 0
            && p.reentryDropBps < BPS && p.reentryWeeks > 0;
        if (!tpOk || !adverseOk || !reversalOk) revert InvalidIntelligenceParams();
    }

    /// @notice Permissionless intelligence crank (the simulation cranks
    ///         every 4h): fold the fresh BTC price into the cycle state
    ///         and, only if a trigger changes the target exposure,
    ///         resize the short to it synchronously under the same
    ///         accounting and drift gates as the deviation crank.
    ///         Inside the quiet band nothing trades — the crank only
    ///         moves the peak/trough anchors. Queued flows and the
    ///         epoch clock are untouched.
    function crankIntelligence() external nonReentrant {
        if (!intelligenceEnabled) revert IntelligenceNotEnabled();
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (!hedgeActive) revert HedgeInactive();
        if (pendingBatch[nextEpochToSettle].priced) revert BatchReleasePending();
        if (pendingDeviation.active) revert DeviationAdjustmentPending();
        if (pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        (int256 nav,, uint256 supply, uint256 btcPrice) = _snapshot(GateTrigger.Intelligence);
        if (supply == 0 || nav <= 0) revert HedgeInactive();
        uint256 before = exposureBps;
        _updateIntelligence(btcPrice, false);
        if (exposureBps == before) return; // quiet: anchors moved, no trade
        uint256 target = _targetForNav(uint256(nav));
        adapter.resizeShort(target);
        _checkDrift(target);
        _rebalanceCash(uint256(nav));
        _clearDepositsPause(target);
        lastResizePriceUsd = btcPrice;
        lastResizeAt = block.timestamp;
        emit IntelligenceExposureChanged(btcPrice, before, exposureBps, target);
    }

    /// @notice Async intelligence crank, phase 1 (MAKER_EXECUTION §2):
    ///         same state-machine step as `crankIntelligence`, but the
    ///         exposure resize rests on the maker ladder with the
    ///         deviation leash instead of filling synchronously — the
    ///         simulated maker fee (1.5 bps) instead of taker. Quiet
    ///         inside the band: anchors move, nothing is placed. The
    ///         exposure state steps at once; the hedge catches up at
    ///         finalize, and until then this adjustment owns the resize
    ///         (batch, deviation and sync cranks wait). A dust delta
    ///         finalizes in the same transaction.
    function beginIntelligenceAdjustment() external nonReentrant {
        if (!intelligenceEnabled) revert IntelligenceNotEnabled();
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (!hedgeActive) revert HedgeInactive();
        if (pendingBatch[nextEpochToSettle].priced) revert BatchReleasePending();
        if (pendingDeviation.active) revert DeviationAdjustmentPending();
        if (pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        (int256 nav,, uint256 supply, uint256 btcPrice) = _snapshot(GateTrigger.Intelligence);
        if (supply == 0 || nav <= 0) revert HedgeInactive();
        uint256 before = exposureBps;
        _updateIntelligence(btcPrice, false);
        if (exposureBps == before) return; // quiet: anchors moved, no trade
        uint256 target = _targetForNav(uint256(nav));
        pendingIntelligence = PendingIntelligence({
            active: true,
            triggerPriceUsd: btcPrice,
            exposureBpsBefore: before,
            exposureBpsAfter: exposureBps,
            targetNotionalUsd: target,
            begunAt: block.timestamp
        });
        uint256 orderId = adapter.placeMakerResize(target, false);
        expectedOrderId = orderId; // known-orders gate (§2)
        emit IntelligenceAdjustmentBegun(msg.sender, btcPrice, before, exposureBps, target, orderId);
        if (orderId == 0 && _driftWithinBand(target)) {
            _finalizeIntelligence();
        }
    }

    /// @notice Async intelligence crank, phase 2: once no order rests
    ///         and the actual notional is within the drift band of the
    ///         frozen target, rebalance cash and move the resize
    ///         reference to the trigger price (a further move during
    ///         the leash then reads as fresh deviation/intelligence,
    ///         never absorbed silently).
    function finalizeIntelligenceAdjustment() external nonReentrant {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (!pendingIntelligence.active) revert NoIntelligenceAdjustmentPending();
        if (!hedgeActive) revert HedgeInactive();
        _snapshot(GateTrigger.Intelligence); // pending order / mismatch block here
        _finalizeIntelligence();
    }

    /// @notice Permissionless retry after an intelligence ladder ended
    ///         unfilled (slippage cap, stale-mark cancel): fresh maker
    ///         resize re-targeted at the current NAV and the stepped
    ///         exposure (the state machine does not step again here).
    function retryIntelligenceResize() external nonReentrant {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (!pendingIntelligence.active) revert NoIntelligenceAdjustmentPending();
        if (!hedgeActive) revert HedgeInactive();
        (int256 nav,,, uint256 btcPrice) = _snapshot(GateTrigger.Intelligence);
        if (nav <= 0) revert HedgeInactive();
        uint256 target = _targetForNav(uint256(nav));
        pendingIntelligence.targetNotionalUsd = target;
        pendingIntelligence.triggerPriceUsd = btcPrice;
        uint256 orderId = adapter.placeMakerResize(target, false);
        expectedOrderId = orderId; // known-orders gate (§2)
        emit IntelligenceResizeRetried(target, adapter.shortNotionalUsd(), orderId);
        if (orderId == 0 && _driftWithinBand(target)) {
            _finalizeIntelligence();
        }
    }

    function _finalizeIntelligence() internal {
        PendingIntelligence memory p = pendingIntelligence;
        _checkDrift(p.targetNotionalUsd);
        _emitGate(GateTrigger.Intelligence);
        int256 navNow = navUsd();
        _rebalanceCash(navNow > 0 ? uint256(navNow) : 0);
        _clearDepositsPause(p.targetNotionalUsd);
        lastResizePriceUsd = p.triggerPriceUsd;
        lastResizeAt = block.timestamp;
        delete pendingIntelligence;
        emit IntelligenceExposureChanged(
            p.triggerPriceUsd, p.exposureBpsBefore, p.exposureBpsAfter, p.targetNotionalUsd
        );
    }

    /// @dev One state-machine step at `price`, mirroring
    ///      `run_path_persistent` in simulation/intelligence_triggers.py:
    ///      exposure only falls intra-cycle (take-profit steps from the
    ///      peak, adverse steps from the entry, reversal steps on a
    ///      rebound from the trough after a real fall), except trend
    ///      resumption (new trough below the reversal-cut trough
    ///      restores the take-profit level), a completed V (price back
    ///      at the peak after a reversal cut) and the time re-entry
    ///      decided at a weekly batch (`atBatch`). An adverse-only cut
    ///      has no trend re-entry — only the time re-entry — exactly
    ///      as simulated. Caller resizes if exposure changed.
    function _updateIntelligence(uint256 price, bool atBatch) internal {
        if (!intelligenceEnabled) return;
        IntelligenceParams storage p = intelligenceParams;
        if (price > cyclePeakPriceUsd) cyclePeakPriceUsd = price;
        if (price < cycleTroughPriceUsd) cycleTroughPriceUsd = price;
        uint256 peak = cyclePeakPriceUsd;
        uint256 fallBps = ((peak - cycleTroughPriceUsd) * BPS) / peak;
        uint256 target = _cutTarget(price, peak, fallBps, p);
        // Trend resumption: new trough below the reversal-cut trough
        // restores the take-profit level for the current fall.
        if (reversalCutTroughUsd != 0 && price <= (reversalCutTroughUsd * (BPS - p.reentryDropBps)) / BPS) {
            uint256 tpLevel = _tpLevel(price, peak, p);
            if (tpLevel > target) target = tpLevel;
            reversalCutTroughUsd = 0;
        }
        // Fresh cycle: completed V, or time re-entry at a weekly batch.
        bool freshCycle = (reversalCutTroughUsd != 0 && fallBps >= p.reversalMinFallBps && price >= peak)
            || (atBatch && exposureBps < BPS && lastExposureCutAt != 0
                && block.timestamp - lastExposureCutAt >= p.reentryWeeks * EPOCH_LENGTH);
        if (freshCycle) {
            cycleEntryPriceUsd = price;
            cyclePeakPriceUsd = price;
            cycleTroughPriceUsd = price;
            reversalCutTroughUsd = 0;
            lastExposureCutAt = 0;
            target = BPS;
            emit IntelligenceCycleReset(price);
        } else if (target < exposureBps) {
            lastExposureCutAt = block.timestamp;
        }
        exposureBps = target;
    }

    /// @dev The cut side of one step: take-profit from the peak,
    ///      adverse from the entry, reversal on a rebound from the
    ///      trough (recording the cut trough for trend resumption).
    ///      Exposure only ever falls here.
    function _cutTarget(uint256 price, uint256 peak, uint256 fallBps, IntelligenceParams storage p)
        internal
        returns (uint256 target)
    {
        target = _min(exposureBps, _tpLevel(price, peak, p));
        if (price >= (cycleEntryPriceUsd * (BPS + p.adverse1RiseBps)) / BPS) {
            target = _min(target, p.adverse1ExposureBps);
        }
        if (price >= (cycleEntryPriceUsd * (BPS + p.adverse2RiseBps)) / BPS) {
            target = _min(target, p.adverse2ExposureBps);
        }
        if (fallBps >= p.reversalMinFallBps) {
            uint256 trough = cycleTroughPriceUsd;
            if (price >= (trough * (BPS + p.reversal1ReboundBps)) / BPS && p.reversal1ExposureBps < target) {
                target = p.reversal1ExposureBps;
                reversalCutTroughUsd = trough;
            }
            if (price >= (trough * (BPS + p.reversal2ReboundBps)) / BPS && p.reversal2ExposureBps < target) {
                target = p.reversal2ExposureBps;
                reversalCutTroughUsd = trough;
            }
        }
    }

    /// @dev Take-profit exposure level for the fall from the peak.
    function _tpLevel(uint256 price, uint256 peak, IntelligenceParams storage p)
        internal
        view
        returns (uint256 level)
    {
        level = BPS;
        if (price <= (peak * (BPS - p.tp1FallBps)) / BPS) level = _min(level, p.tp1ExposureBps);
        if (price <= (peak * (BPS - p.tp2FallBps)) / BPS) level = _min(level, p.tp2ExposureBps);
        if (price <= (peak * (BPS - p.tp3FallBps)) / BPS) level = _min(level, p.tp3ExposureBps);
    }

    function _min(uint256 a, uint256 b) internal pure returns (uint256) {
        return a < b ? a : b;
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
        if (address(adapter) == address(0)) return cashUsd() - int256(insuranceFundUsd);
        (uint256 mark,) = adapter.markPrice();
        return cashUsd() + int256(adapter.marginUsd()) + adapter.unrealizedPnlUsd(mark)
            + adapter.accruedFundingUsd() - int256(adapter.pendingFeesUsd())
            - int256(insuranceFundUsd);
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

    /// @notice Target short notional: NAV at 1x (REDESIGN §3), scaled by
    ///         the intelligence exposure while that opt-in mode is on.
    ///         Disabled, `exposureBps` is BPS and this is exactly NAV.
    function targetShortNotionalUsd() public view returns (uint256) {
        int256 nav = navUsd();
        return nav > 0 ? _targetForNav(uint256(nav)) : 0;
    }

    function _targetForNav(uint256 nav) internal view returns (uint256) {
        return (nav * exposureBps) / BPS;
    }

    /// @notice Signed drift of the actual notional from target, in bps of
    ///         target (the reconciliation measuring instrument, item 5).
    function notionalDriftBps() external view returns (int256) {
        if (address(adapter) == address(0)) return 0;
        uint256 target = targetShortNotionalUsd();
        if (target == 0) return adapter.shortNotionalUsd() > 0 ? int256(BPS) : int256(0);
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

    /// @notice The current gate verdict with every measured value (§5).
    ///         Reporting read: never reverts — stale/divergent prices, a
    ///         pending order or a PnL mismatch read as
    ///         `accountingPass == false` with the offending values in
    ///         place, so a holder can reproduce why pricing is paused
    ///         without sending a reverting transaction.
    function gateState() external view returns (GateState memory) {
        return _measureGate();
    }

    function _measureGate() internal view returns (GateState memory g) {
        g.collateralQ = _collateralPrice();
        if (address(adapter) == address(0)) return g;
        g.actualNotionalUsd = adapter.shortNotionalUsd();
        g.pendingOrderId = adapter.pendingOrder().orderId;
        g.marginUsd = adapter.marginUsd();
        g.collateralBucketUsd = adapter.collateralBucketUsd();
        g.bucketDiffUsd = g.marginUsd > g.collateralBucketUsd
            ? g.marginUsd - g.collateralBucketUsd
            : g.collateralBucketUsd - g.marginUsd;
        g.expectedOrderId = expectedOrderId;
        g.knownOrder = g.pendingOrderId == 0 || g.pendingOrderId == expectedOrderId;
        int256 nav = navUsd();
        g.targetNotionalUsd = nav > 0 ? _targetForNav(uint256(nav)) : 0;
        if (g.targetNotionalUsd == 0) {
            g.signedDriftBps = g.actualNotionalUsd > 0 ? int256(BPS) : int256(0);
        } else {
            g.signedDriftBps =
                ((int256(g.actualNotionalUsd) - int256(g.targetNotionalUsd)) * int256(BPS))
                / int256(g.targetNotionalUsd);
        }
        // Effective leverage is against NAV, not the (possibly
        // intelligence-scaled) target: 10,000 = exactly -1x.
        if (nav > 0) g.effectiveLeverageBps = (g.actualNotionalUsd * BPS) / uint256(nav);
        g.driftInBand = _driftWithinBand(g.targetNotionalUsd);
        bool fresh = true;
        try btcOracle.getPrice() returns (uint256 price, uint256 updatedAt) {
            g.oraclePrice = price;
            if (price == 0 || updatedAt > block.timestamp || block.timestamp - updatedAt > MAX_PRICE_AGE) {
                fresh = false;
            }
        } catch {
            fresh = false;
        }
        try collateralOracle.getPrice() returns (uint256 q, uint256 qAt) {
            if (q == 0 || qAt > block.timestamp || block.timestamp - qAt > MAX_PRICE_AGE) fresh = false;
        } catch {
            fresh = false;
        }
        (uint256 mark, uint256 markAt) = adapter.markPrice();
        g.markPrice = mark;
        if (mark == 0 || markAt > block.timestamp || block.timestamp - markAt > MAX_PRICE_AGE) {
            fresh = false;
        }
        if (mark > 0 && g.oraclePrice > 0) {
            uint256 hi = mark > g.oraclePrice ? mark : g.oraclePrice;
            uint256 lo = mark > g.oraclePrice ? g.oraclePrice : mark;
            g.divergenceBps = ((hi - lo) * BPS) / lo;
        }
        uint256 size = adapter.shortSizeBtc();
        if (size > 0 && mark > 0) {
            g.pnlImpliedUsd = (int256(size) * (int256(adapter.entryPrice()) - int256(mark))) / 1e8;
            g.pnlReportedUsd = adapter.unrealizedPnlUsd(mark);
        }
        uint256 navAbs = nav >= 0 ? uint256(nav) : uint256(-nav);
        g.pnlToleranceUsd = navAbs / BPS;
        if (g.pnlToleranceUsd < 1e18) g.pnlToleranceUsd = 1e18; // US$ 1
        int256 pnlDiff = g.pnlReportedUsd > g.pnlImpliedUsd
            ? g.pnlReportedUsd - g.pnlImpliedUsd
            : g.pnlImpliedUsd - g.pnlReportedUsd;
        g.accountingPass = fresh && g.divergenceBps <= MAX_DIVERGENCE_BPS && g.pendingOrderId == 0
            && g.knownOrder && g.bucketDiffUsd <= g.pnlToleranceUsd
            && uint256(pnlDiff) <= g.pnlToleranceUsd;
    }

    function _emitGate(GateTrigger trigger) internal {
        // A filled/cancelled order is no longer expected: clear the stale
        // id so a later venue order reusing reads cannot pass as known.
        if (address(adapter) != address(0) && adapter.pendingOrder().orderId == 0) {
            expectedOrderId = 0;
        }
        GateState memory g = _measureGate();
        emit GateEvaluated(
            trigger,
            g.accountingPass,
            g.driftInBand,
            g.targetNotionalUsd,
            g.actualNotionalUsd,
            g.signedDriftBps,
            g.effectiveLeverageBps,
            g.pnlReportedUsd,
            g.pnlImpliedUsd,
            g.pnlToleranceUsd,
            g.markPrice,
            g.oraclePrice,
            g.divergenceBps,
            g.collateralQ,
            g.pendingOrderId
        );
        emit GateAccountingEvaluated(
            trigger, g.marginUsd, g.collateralBucketUsd, g.bucketDiffUsd, g.expectedOrderId, g.knownOrder
        );
    }

    // --- Queue ---

    function queueDeposit(uint256 amount) external nonReentrant returns (uint256 epoch) {
        if (amount == 0) revert ZeroAmount();
        // Restated drift (§4): new money must not buy a mis-hedged vault
        // unknowingly. Redemption queueing never pauses.
        if (depositsPaused) revert DepositsPaused();
        // Depeg (REDESIGN §4, only when the owner enabled a threshold):
        // new money does not enter while the collateral trades below
        // the threshold or its price cannot be verified fresh.
        // Deposits queued before the depeg still settle at marked q.
        if (depegDepositPauseActive()) {
            (uint256 q,) = collateralOracle.getPrice();
            revert DepegDepositPause(q, depegPauseThresholdQ);
        }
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
        // A priced async batch restates through the same release gate;
        // its price was struck in phase 1 and does not move.
        if (pendingBatch[epoch].priced) {
            _finalize(epoch, true);
            return;
        }
        _settle(epoch, true);
    }

    /// @notice Async phase 1 (MAKER_EXECUTION §§2-3, WEEKLY_BATCH §2
    ///         step 5): strike the one batch price, apply the net flows,
    ///         and place the delta resize on the maker ladder with the
    ///         batch leash. Nothing is claimable yet and the next epoch
    ///         cannot price ahead of this batch. A dust delta needs no
    ///         order and releases in the same transaction.
    function beginEpochSettlement(uint256 epoch) external nonReentrant {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (epoch != nextEpochToSettle) revert EpochOutOfOrder();
        if (block.timestamp < epochEnd(epoch)) revert EpochNotEnded();
        if (pendingBatch[epoch].priced) revert EpochAlreadyPriced();
        if (pendingDeviation.active) revert DeviationAdjustmentPending();
        if (pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        Epoch storage e = epochs[epoch];

        (int256 nav, uint256 q, uint256 supply, uint256 btcPrice) = _snapshot(GateTrigger.BatchPricing);
        totalQueuedDeposits -= e.totalDeposits;
        if (nav <= 0 && supply > 0) {
            _settleTerminal(epoch, e, nav);
            return;
        }
        uint256 price = supply == 0 ? initialPriceUsd : (uint256(nav) * 1e18) / supply;
        e.priceUsd = price;
        e.collateralQ = q; // claims are fixed by this snapshot, never repriced
        (uint256 minted, uint256 payout) = _applyFlows(e, price, q);
        // Intelligence state persists across batches: the batch resizes
        // to the current target exposure, it does not restore 1x. The
        // batch is also where the time re-entry is decided.
        _updateIntelligence(btcPrice, true);
        uint256 target = targetShortNotionalUsd();
        pendingBatch[epoch] = PendingBatch({
            priced: true,
            navUsd: nav,
            mintedDown: minted,
            payoutCollateral: payout,
            targetNotionalUsd: target,
            pricedAt: block.timestamp
        });
        uint256 orderId = adapter.placeMakerResize(target, true);
        expectedOrderId = orderId; // known-orders gate (§2)
        emit EpochPriced(epoch, price, nav, target, adapter.shortNotionalUsd(), orderId);
        if (orderId == 0 && _driftWithinBand(target)) {
            _release(epoch, btcPrice, false);
        }
    }

    /// @notice Async phase 2: release a priced batch once no order is in
    ///         flight and the venue's actual notional is within the drift
    ///         band of the frozen target. The accounting gate runs again
    ///         here — a mismatch that appeared during the ladder blocks
    ///         release exactly as it blocks pricing.
    function finalizeEpochSettlement(uint256 epoch) external nonReentrant {
        _finalize(epoch, false);
    }

    /// @notice Permissionless retry after a ladder ended unfilled
    ///         (slippage cap, stale-mark cancel): place a fresh maker
    ///         resize re-targeted at the current NAV, since the frozen
    ///         target ages while the batch waits. Never stacks on a
    ///         resting order (the snapshot gate reverts first).
    function retryEpochResize(uint256 epoch) external nonReentrant {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (!pendingBatch[epoch].priced) revert EpochNotPriced();
        (,, , uint256 btcPrice) = _snapshot(GateTrigger.BatchRelease);
        uint256 target = targetShortNotionalUsd();
        pendingBatch[epoch].targetNotionalUsd = target;
        uint256 orderId = adapter.placeMakerResize(target, true);
        expectedOrderId = orderId; // known-orders gate (§2)
        emit EpochResizeRetried(epoch, target, adapter.shortNotionalUsd(), orderId);
        if (orderId == 0 && _driftWithinBand(target)) {
            _release(epoch, btcPrice, false);
        }
    }

    function _finalize(uint256 epoch, bool restate) internal {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (!pendingBatch[epoch].priced) revert EpochNotPriced();
        (,, , uint256 btcPrice) = _snapshot(restate ? GateTrigger.Restatement : GateTrigger.BatchRelease); // pending order / mismatch block here
        _release(epoch, btcPrice, restate);
    }

    /// @dev Terminal NAV: nobody mints into a dead vault. Deposits refund
    ///      in full from escrow; queued DOWN burns against a residual of
    ///      zero or less; the short closes under the emergency path, best
    ///      effort (a venue that cannot close does not trap the refund).
    ///      Caller has already removed the epoch's deposits from escrow.
    function _settleTerminal(uint256 epoch, Epoch storage e, int256 nav) internal {
        e.settled = true;
        e.settledAt = block.timestamp;
        e.terminal = true;
        nextEpochToSettle = epoch + 1;
        hedgeActive = false;
        _resetIntelligenceAfterClose();
        if (e.totalRedemptions > 0) down.burn(address(this), e.totalRedemptions);
        totalClaimablePayouts += e.totalDeposits; // full refunds, claimable
        _topUpMarginFromCash();
        try adapter.closeAll() {} catch {}
        _reconcileInsuranceAfterClose();
        _emitSettled(epoch, e, 0, nav, 0, e.totalDeposits, 0, true);
    }

    function _settle(uint256 epoch, bool restate) internal {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (epoch != nextEpochToSettle) revert EpochOutOfOrder();
        if (block.timestamp < epochEnd(epoch)) revert EpochNotEnded();
        if (pendingBatch[epoch].priced) revert EpochAlreadyPriced();
        if (pendingDeviation.active) revert DeviationAdjustmentPending();
        if (pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        Epoch storage e = epochs[epoch];

        // 1. Snapshot with the accounting-mismatch gate (item 5).
        (int256 nav, uint256 q, uint256 supply, uint256 btcPrice) =
            _snapshot(restate ? GateTrigger.Restatement : GateTrigger.BatchPricing);
        totalQueuedDeposits -= e.totalDeposits;
        if (nav <= 0 && supply > 0) {
            _settleTerminal(epoch, e, nav);
            return;
        }

        // 2. One batch price for every flow of the epoch.
        uint256 price = supply == 0 ? initialPriceUsd : (uint256(nav) * 1e18) / supply;
        e.priceUsd = price;
        e.collateralQ = q; // claims are fixed by this snapshot, never repriced

        // 3. Net flows at the batch price, fees to the vault.
        (uint256 minted, uint256 payout) = _applyFlows(e, price, q);

        // 4. Resize only the delta toward the post-flow target (1x, or
        //    the intelligence exposure while that opt-in mode is on —
        //    the batch does not restore 1x over a cut; it is where the
        //    time re-entry is decided). Fees stayed in the vault, so
        //    post-flow NAV is read back from the identity rather than
        //    assumed.
        _updateIntelligence(btcPrice, true);
        uint256 target = targetShortNotionalUsd();
        pendingBatch[epoch] = PendingBatch({
            priced: true,
            navUsd: nav,
            mintedDown: minted,
            payoutCollateral: payout,
            targetNotionalUsd: target,
            pricedAt: block.timestamp
        });
        adapter.resizeShort(target);

        // 5. Reconcile before release (shared with the async path). A
        //    drift revert rolls the whole settlement back, record included.
        _release(epoch, btcPrice, restate);
    }

    /// @dev Reconcile before release: actual notional within the drift
    ///      band of target, or release reverts — on the synchronous path
    ///      the whole settlement rolls back and escrow stays locked; on
    ///      the async path the priced batch simply stays unreleased.
    ///      Unless this is a restatement past the grace (§4), which
    ///      releases at the struck price with deposits paused. Cash
    ///      rebalancing (margin posting / payout funding) happens here,
    ///      after the fill: a real adapter that needs margin posted
    ///      before its order can fill must state that requirement — it
    ///      is a venue-choice criterion, not assumed away.
    function _release(uint256 epoch, uint256 btcPrice, bool restate) internal {
        Epoch storage e = epochs[epoch];
        PendingBatch storage p = pendingBatch[epoch];
        uint256 target = p.targetNotionalUsd;
        bool inBand = _driftWithinBand(target);
        if (!inBand && !restate) revert DriftTooHigh();
        _emitGate(restate ? GateTrigger.Restatement : GateTrigger.BatchRelease);

        // Cash buffer is a share of NAV, not of the (possibly
        // intelligence-scaled) target: a cut exposure must not post
        // the vault's cash to the venue as margin it no longer needs.
        int256 navNow = navUsd();
        _rebalanceCash(navNow > 0 ? uint256(navNow) : 0);
        hedgeActive = true;
        e.settled = true;
        e.settledAt = block.timestamp;
        nextEpochToSettle = epoch + 1;
        if (inBand) {
            lastResizePriceUsd = btcPrice;
            lastResizeAt = block.timestamp;
            exposureRestorePending = false;
            _clearDepositsPause(target);
        } else {
            // Reference price stays put: the deviation crank (and the
            // deposit-pause repair path) keeps retrying the resize.
            e.restated = true;
            depositsPaused = true;
            emit EpochRestated(
                epoch, e.priceUsd, p.navUsd, target, adapter.shortNotionalUsd(), this.notionalDriftBps(), this.effectiveLeverageBps()
            );
            emit DepositsPauseChanged(true, target, adapter.shortNotionalUsd());
        }
        _emitSettled(epoch, e, e.priceUsd, p.navUsd, p.mintedDown, p.payoutCollateral, target, false);
        delete pendingBatch[epoch]; // after the emits read the record
    }

    /// @dev Snapshot reads with the accounting-mismatch gate (item 5):
    ///      fresh, agreeing prices and a PnL that cross-checks against
    ///      size * (entry - mark), or nothing prices. A pending resize
    ///      order also blocks pricing: pending is not filled.
    function _snapshot(GateTrigger trigger) internal returns (int256 nav, uint256 q, uint256 supply, uint256 btcPrice) {
        btcPrice = _freshPrice(btcOracle);
        q = _freshPrice(collateralOracle);
        (uint256 mark, uint256 markAt) = adapter.markPrice();
        if (mark == 0 || markAt > block.timestamp || block.timestamp - markAt > MAX_PRICE_AGE) {
            revert StalePrice();
        }
        uint256 hi = mark > btcPrice ? mark : btcPrice;
        uint256 lo = mark > btcPrice ? btcPrice : mark;
        if (((hi - lo) * BPS) / lo > MAX_DIVERGENCE_BPS) revert PriceDivergence();
        uint256 pendingId = adapter.pendingOrder().orderId;
        if (pendingId != 0) {
            // Known-orders (§2): our own resting resize blocks pricing as
            // pending-not-filled; an order we never placed is a mismatch.
            if (pendingId != expectedOrderId) revert UnknownOrder(pendingId, expectedOrderId);
            revert PendingOrderExists();
        }
        nav = navUsd();
        supply = down.totalSupply();
        _checkBucketSum(nav);
        _checkPnlCrossCheck(mark, nav);
        _emitGate(trigger); // §5: the passing evaluation, fully measured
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
        if (insuranceSplitBps > 0 && feeBps > 0) {
            uint256 feeUsd = (depositUsd * feeBps) / BPS
                + ((e.totalRedemptions * price / 1e18) * feeBps) / BPS;
            uint256 toInsurance = (feeUsd * insuranceSplitBps) / BPS;
            if (toInsurance > 0) {
                insuranceFundUsd += toInsurance;
                emit FeesEarmarkedToInsurance(feeUsd, toInsurance, insuranceFundUsd);
            }
        }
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
        // Ladder ended unfilled: finalize/retry is the due crank.
        if (pendingDeviation.active) return true;
        if (pendingIntelligence.active) return false; // its finalize owns the resize
        // A priced-but-unreleased batch owns the resize; its retry and
        // release cranks are the repair path, not this one.
        if (pendingBatch[nextEpochToSettle].priced) return false;
        try btcOracle.getPrice() returns (uint256 price, uint256 updatedAt) {
            if (price == 0 || updatedAt > block.timestamp || block.timestamp - updatedAt > MAX_PRICE_AGE) {
                return false;
            }
            // A restatement deposit pause makes the repair crank due even
            // without a fresh deviation (§4: retry until back in band).
            return depositsPaused || exposureRestorePending
                || _deviationBps(price, lastResizePriceUsd) > deviationBandBps;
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
        if (pendingBatch[nextEpochToSettle].priced) revert BatchReleasePending();
        if (pendingDeviation.active) revert DeviationAdjustmentPending();
        if (pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        (int256 nav,, uint256 supply, uint256 btcPrice) = _snapshot(GateTrigger.Deviation);
        if (supply == 0 || nav <= 0) revert HedgeInactive();
        if (
            !depositsPaused && !exposureRestorePending
                && _deviationBps(btcPrice, lastResizePriceUsd) <= deviationBandBps
        ) {
            revert DeviationNotTriggered();
        }
        uint256 referencePrice = lastResizePriceUsd;
        uint256 actualBefore = adapter.shortNotionalUsd();
        uint256 target = _targetForNav(uint256(nav));
        adapter.resizeShort(target);
        _checkDrift(target);
        _rebalanceCash(uint256(nav));
        exposureRestorePending = false;
        _clearDepositsPause(target);
        lastResizePriceUsd = btcPrice;
        lastResizeAt = block.timestamp;
        emit DeviationAdjusted(
            msg.sender, referencePrice, btcPrice, target, actualBefore, adapter.shortNotionalUsd()
        );
    }

    /// @notice Async deviation adjustment, phase 1 (MAKER_EXECUTION §2):
    ///         same trigger and gates as `adjustForDeviation`, but the
    ///         delta resize rests on the maker ladder with the deviation
    ///         leash instead of filling synchronously. The reference
    ///         price does not move until finalize reconciles the actual
    ///         notional; queued flows and the epoch clock are untouched.
    ///         A dust delta releases in the same transaction.
    function beginDeviationAdjustment() external nonReentrant {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (!hedgeActive || lastResizePriceUsd == 0) revert HedgeInactive();
        if (pendingBatch[nextEpochToSettle].priced) revert BatchReleasePending();
        if (pendingDeviation.active) revert DeviationAdjustmentPending();
        if (pendingIntelligence.active) revert IntelligenceAdjustmentPending();
        (int256 nav,, uint256 supply, uint256 btcPrice) = _snapshot(GateTrigger.Deviation);
        if (supply == 0 || nav <= 0) revert HedgeInactive();
        if (
            !depositsPaused && !exposureRestorePending
                && _deviationBps(btcPrice, lastResizePriceUsd) <= deviationBandBps
        ) {
            revert DeviationNotTriggered();
        }
        uint256 target = _targetForNav(uint256(nav));
        pendingDeviation = PendingDeviation({
            active: true,
            referencePriceUsd: lastResizePriceUsd,
            triggerPriceUsd: btcPrice,
            targetNotionalUsd: target,
            actualBeforeUsd: adapter.shortNotionalUsd(),
            begunAt: block.timestamp
        });
        uint256 orderId = adapter.placeMakerResize(target, false);
        expectedOrderId = orderId; // known-orders gate (§2)
        emit DeviationAdjustmentBegun(
            msg.sender, lastResizePriceUsd, btcPrice, target, pendingDeviation.actualBeforeUsd, orderId
        );
        if (orderId == 0 && _driftWithinBand(target)) {
            _finalizeDeviation();
        }
    }

    /// @notice Async deviation adjustment, phase 2: once no order rests
    ///         and the actual notional is within the drift band of the
    ///         frozen target, rebalance cash, clear any restatement
    ///         deposit pause and move the reference to the trigger price
    ///         (not the finalize price — the hedge was resized for the
    ///         trigger NAV, so a further move during the leash must read
    ///         as fresh deviation, not be absorbed silently).
    function finalizeDeviationAdjustment() external nonReentrant {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (!pendingDeviation.active) revert NoDeviationAdjustmentPending();
        if (!hedgeActive) revert HedgeInactive();
        _snapshot(GateTrigger.Deviation); // pending order / mismatch block here
        _finalizeDeviation();
    }

    /// @notice Permissionless retry after a deviation ladder ended
    ///         unfilled (slippage cap, stale-mark cancel): fresh maker
    ///         resize re-targeted at the current NAV and trigger price.
    function retryDeviationResize() external nonReentrant {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        if (!pendingDeviation.active) revert NoDeviationAdjustmentPending();
        if (!hedgeActive) revert HedgeInactive();
        (int256 nav,,, uint256 btcPrice) = _snapshot(GateTrigger.Deviation);
        if (nav <= 0) revert HedgeInactive();
        uint256 target = _targetForNav(uint256(nav));
        pendingDeviation.targetNotionalUsd = target;
        pendingDeviation.triggerPriceUsd = btcPrice;
        uint256 orderId = adapter.placeMakerResize(target, false);
        expectedOrderId = orderId; // known-orders gate (§2)
        emit DeviationResizeRetried(target, adapter.shortNotionalUsd(), orderId);
        if (orderId == 0 && _driftWithinBand(target)) {
            _finalizeDeviation();
        }
    }

    function _finalizeDeviation() internal {
        PendingDeviation memory p = pendingDeviation;
        _checkDrift(p.targetNotionalUsd);
        _emitGate(GateTrigger.Deviation);
        int256 navNow = navUsd();
        _rebalanceCash(navNow > 0 ? uint256(navNow) : 0);
        exposureRestorePending = false;
        _clearDepositsPause(p.targetNotionalUsd);
        lastResizePriceUsd = p.triggerPriceUsd;
        lastResizeAt = block.timestamp;
        delete pendingDeviation;
        emit DeviationAdjusted(
            msg.sender, p.referencePriceUsd, p.triggerPriceUsd, p.targetNotionalUsd, p.actualBeforeUsd, adapter.shortNotionalUsd()
        );
    }

    function _deviationBps(uint256 price, uint256 referencePrice) internal pure returns (uint256) {
        uint256 diff = price > referencePrice ? price - referencePrice : referencePrice - price;
        return (diff * BPS) / referencePrice;
    }

    /// @notice Claims a settled epoch's minted DOWN and/or redemption
    ///         payout in the stablecoin (full deposit refund on a
    ///         terminal epoch). Unclaimed amounts do not expire into
    ///         the vault.
    function claim(uint256 epoch) external nonReentrant {
        _claim(epoch, false, 0);
    }

    /// @notice Opt-in BTC payout (REDESIGN §5): same claim as `claim`,
    ///         but the stablecoin payout is swapped into BTC through
    ///         the wired router at the redeemer's cost, reverting
    ///         below `minBtcOut` so a bad fill never consumes the
    ///         claim. Minted DOWN from a same-epoch deposit is still
    ///         delivered as DOWN. The stablecoin `claim` remains the
    ///         default; no payout-asset default is adopted here.
    function claimInBtc(uint256 epoch, uint256 minBtcOut) external nonReentrant {
        if (address(exitSwap) == address(0)) revert ExitSwapNotSet();
        _claim(epoch, true, minBtcOut);
    }

    /// @notice BTC the exit swap would pay for this user's settled
    ///         payout right now (0 when unset, unclaimable, or the
    ///         router cannot price). Reporting read: never reverts.
    function exitSwapQuote(uint256 epoch, address user) external view returns (uint256) {
        if (address(exitSwap) == address(0)) return 0;
        (, uint256 payoutAmount) = _claimAmounts(epoch, user);
        if (payoutAmount == 0) return 0;
        try exitSwap.quoteBtcOut(payoutAmount) returns (uint256 btcOut) {
            return btcOut;
        } catch {
            return 0;
        }
    }

    /// @dev Per-user claim amounts at the epoch's struck price and
    ///      struck collateral mark q. Both were fixed when the epoch
    ///      priced, when the aggregate DOWN was minted and the payout
    ///      reserve was booked; repricing either leg at the claim-time
    ///      q could make claims exceed that mint/reserve or strand
    ///      value in the vault. A later q move changes what the fixed
    ///      payout is worth, never how many units were promised.
    ///      (0, 0) when the epoch is unsettled or already claimed.
    function _claimAmounts(uint256 epoch, address user)
        internal
        view
        returns (uint256 downAmount, uint256 payoutAmount)
    {
        Epoch storage e = epochs[epoch];
        if (!e.settled || claimed[epoch][user]) return (0, 0);
        uint256 dep = queuedDeposit[epoch][user];
        uint256 red = queuedRedemption[epoch][user];
        if (e.terminal) {
            payoutAmount = dep; // full refund; redemption shares a zero residual
        } else {
            uint256 q = e.collateralQ;
            if (dep > 0) {
                uint256 depUsd = _collateralToUsd(dep, q);
                downAmount = (depUsd * (BPS - feeBps) / BPS * 1e18) / e.priceUsd;
            }
            if (red > 0) {
                uint256 payoutUsd = (red * e.priceUsd / 1e18) * (BPS - feeBps) / BPS;
                payoutAmount = _usdToCollateral(payoutUsd, q);
            }
        }
    }

    function _claim(uint256 epoch, bool inBtc, uint256 minBtcOut) internal {
        Epoch storage e = epochs[epoch];
        if (!e.settled) revert EpochNotSettled();
        if (claimed[epoch][msg.sender]) revert AlreadyClaimed();
        if (queuedDeposit[epoch][msg.sender] == 0 && queuedRedemption[epoch][msg.sender] == 0) {
            revert NothingQueued();
        }
        (uint256 downAmount, uint256 payoutAmount) = _claimAmounts(epoch, msg.sender);
        if (inBtc && payoutAmount == 0) revert NoPayoutToSwap();
        claimed[epoch][msg.sender] = true;
        if (downAmount > 0) IERC20(address(down)).safeTransfer(msg.sender, downAmount);
        if (payoutAmount > 0) {
            totalClaimablePayouts -= payoutAmount;
            if (inBtc) {
                collateral.forceApprove(address(exitSwap), payoutAmount);
                uint256 btcOut = exitSwap.swapExactIn(payoutAmount, minBtcOut, msg.sender);
                // The router is not trusted to honour minBtcOut; a
                // short delivery reverts and the claim stays open.
                if (btcOut < minBtcOut) revert ExitSwapSlippage(btcOut, minBtcOut);
                emit ClaimedInBtc(epoch, msg.sender, payoutAmount, btcOut);
            } else {
                collateral.safeTransfer(msg.sender, payoutAmount);
            }
        }
        emit Claimed(epoch, msg.sender, downAmount, payoutAmount);
    }

    /// @notice Emergency full close of the short (owner). Risk-reducing
    ///         actions are never gated by the reconciliation checks.
    function emergencyClose() external onlyOwner {
        if (address(adapter) == address(0)) revert AdapterNotSet();
        hedgeActive = false;
        _resetIntelligenceAfterClose();
        delete pendingDeviation; // closeAll cancels any resting order
        _topUpMarginFromCash();
        adapter.closeAll();
        _reconcileInsuranceAfterClose();
    }

    /// @dev A full close (emergency or terminal) ends any intelligence
    ///      cycle: re-enabling later starts fresh over a live hedge,
    ///      never resurrecting stale anchors or a cut exposure.
    function _resetIntelligenceAfterClose() internal {
        delete pendingIntelligence; // closeAll cancels any resting order
        intelligenceEnabled = false;
        exposureBps = BPS;
        exposureRestorePending = false;
        reversalCutTroughUsd = 0;
        lastExposureCutAt = 0;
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

    /// @dev After a full close the insurance earmark is bookkeeping over
    ///      whatever value actually remains (cash + margin + funding -
    ///      fees, before the earmark itself): a loss that ate the fund
    ///      must shrink it, never leave it overstated (legacy rule).
    function _reconcileInsuranceAfterClose() internal {
        int256 remaining = cashUsd() + int256(adapter.marginUsd())
            + adapter.accruedFundingUsd() - int256(adapter.pendingFeesUsd());
        uint256 cap = remaining > 0 ? uint256(remaining) : 0;
        if (insuranceFundUsd > cap) insuranceFundUsd = cap;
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
        uint256 wantBalance = totalClaimablePayouts + _usdToCollateral(bufferUsd + insuranceFundUsd, q);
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
    /// @dev Bucket-sum gate (RECONCILIATION_GATE §2): the venue margin
    ///      bucket the NAV identity consumes must agree with the venue's
    ///      independent collateral-balance read, within the same
    ///      max(US$ 1, 1 bp of NAV) rounding tolerance as the PnL
    ///      cross-check. Queued escrow sits in vault cash excluded from
    ///      both reads, so it can never leak into the bucket silently.
    function _checkBucketSum(int256 nav) internal view {
        uint256 margin = adapter.marginUsd();
        uint256 bucket = adapter.collateralBucketUsd();
        uint256 diff = margin > bucket ? margin - bucket : bucket - margin;
        uint256 navAbs = nav >= 0 ? uint256(nav) : uint256(-nav);
        uint256 tolerance = navAbs / BPS;
        if (tolerance < 1e18) tolerance = 1e18; // US$ 1
        if (diff > tolerance) revert BucketSumMismatch(margin, bucket);
    }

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
