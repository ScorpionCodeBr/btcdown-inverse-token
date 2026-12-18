// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/extensions/IERC20Metadata.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "./BTCDown.sol";
import "./interfaces/IOracle.sol";
import "./interfaces/ILazyPerpAdapter.sol";
import "./interfaces/IExitSwap.sol";
import "./libraries/VaultAccountingLib.sol";
import "./libraries/VaultGateLib.sol";
import "./libraries/VaultIntelligenceLib.sol";
import "./libraries/VaultCrankLib.sol";
import "./libraries/VaultSettlementLib.sol";
import "./libraries/VaultFlowsLib.sol";

/// @title BTCDownVaultV2 — Phase 2 vault: USDC collateral, 1x short, weekly batch
/// @notice Implements the accounting of `docs/REDESIGN_USDC_1X.md` and the
///         batch window of `docs/WEEKLY_BATCH.md` for the direction approved
///         on 2026-12-15. One NAV identity, computed one way, for pricing,
///         the short target and reporting:
///         `navUsd = cashUsd + marginUsd + unrealizedPnlUsd
///                  + accruedFundingUsd - pendingFeesUsd - insuranceFundUsd`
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
///      minted against). The five parameter sub-decisions are adopted
///      (docs/OWNER_DECISIONS.md, 2026-12-15): insurance split 25% of
///      fees and depeg deposit-pause at q < 0.98 are set at deploy by
///      script/DeployV2.s.sol, so a bare constructor leaves both at 0
///      (disabled) until that wiring runs — 0 is the unwired state,
///      not an open decision. While the pause is wired, new deposit
///      queueing pauses while a fresh q is below the threshold (or q
///      cannot be verified fresh); redemption queueing, cancellation,
///      settlement of already-queued deposits and claims never pause
///      on depeg. The adopted default payout asset is the stablecoin
///      (REDESIGN §5); a redeemer may opt in per claim to an exit swap
///      into BTC (`claimInBtc`) through a router wired once by the
///      owner, bearing the swap cost under their own `minBtcOut` —
///      the router stays unset until a real venue exists. The
///      win-in-the-fall / stop-in-the-rise intelligence
///      (`docs/INTELLIGENCE.md`) is an opt-in exposure state machine,
///      disabled until enabled over a live hedge: while disabled the
///      target is exactly the adopted pure weekly -1x. The adopted
///      stop-only thresholds ship as `adoptedIntelligenceParams()`;
///      enabling still takes every threshold explicitly, so the owner
///      passes that struct (or a deliberate alternative) rather than
///      the mechanism silently choosing. The cycle state (entry,
///      peak, trough) then persists across weekly batches, which
///      resize to the current target exposure instead of restoring
///      1x. No mainnet,
///      no real money, not audited.
///      Implementation split (EIP-170): the subsystems live in external
///      libraries under contracts/libraries/ (accounting/NAV, gate
///      measurement, intelligence state machine, deviation/intelligence
///      cranks, batch settlement, queue/claim flows), delegatecalled
///      over the single `State` storage struct below. This contract
///      keeps the types, events, errors, owner/reentrancy gates and the
///      exact external ABI; library events/errors are redeclared with
///      identical signatures. Foundry deploys and links the libraries
///      automatically in tests and in script/DeployV2.s.sol.
contract BTCDownVaultV2 is Ownable, ReentrancyGuard {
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

    /// @notice Owner-supplied intelligence thresholds (INTELLIGENCE.md).
    ///         All values in bps. Take-profit steps cut exposure as BTC
    ///         falls from the cycle peak; adverse steps cut as it rises
    ///         from the cycle entry; reversal steps cut on a rebound
    ///         from the trough after a fall of at least
    ///         `reversalMinFallBps`. Re-entry: a new trough
    ///         `reentryDropBps` below the trough that preceded a
    ///         reversal cut restores the take-profit level, and
    ///         `reentryWeeks` after the last cut a weekly batch starts
    ///         a fresh cycle. The adopted stop-only values ship as
    ///         `adoptedIntelligenceParams()`; enabling without passing
    ///         a struct explicitly is impossible.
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

    /// @notice All scalar vault state in one storage struct, so the
    ///         external libraries (contracts/libraries/) can operate on
    ///         it by delegatecall — the split that brings the vault
    ///         runtime under the EIP-170 limit. The configuration fields
    ///         mirror the immutables above (written once in the
    ///         constructor, never mutated; the immutables stay the
    ///         public source) because delegatecalled library code cannot
    ///         read the vault's immutables. Public getters below
    ///         preserve the exact pre-split ABI.
    struct State {
        IERC20 collateral;
        BTCDown down;
        IOracle btcOracle;
        IOracle collateralOracle;
        uint256 anchor;
        uint256 cutoffSeconds;
        uint256 feeBps;
        uint256 initialPriceUsd;
        uint256 cashBufferBps;
        uint256 driftBandBps;
        uint256 dustUsd;
        uint256 deviationBandBps;
        ILazyPerpAdapter adapter; // set once, then locked (like BTCDown.setVault)
        IExitSwap exitSwap; // opt-in BTC payout router, set once, may stay unset
        IERC20 payoutBtc; // 8-decimal BTC token the router pays
        uint256 nextEpochToSettle;
        uint256 lastResizePriceUsd; // BTC oracle price (8 dec) at last resize
        uint256 lastResizeAt;
        bool hedgeActive; // false before bootstrap, terminal, or emergency close
        bool emergencyClosed; // owner emergency close: settlement targets 0 until resumeHedge
        bool depositsPaused; // restated drift: no new deposits until in band (§4)
        uint256 insuranceFundUnits; // earmarked collateral units, excluded from NAV, marked at q
        uint256 insuranceSplitBps; // share of mint/redemption fees to insurance
        uint256 depegPauseThresholdQ; // 8 dec; adopted 98_000_000 at deploy, 0 = unwired/disabled
        uint256 totalQueuedDeposits; // collateral units, all unsettled epochs
        uint256 expectedOrderId; // maker order this vault placed (gate §2 known-orders); 0 = none
        uint256 totalClaimablePayouts; // collateral units reserved for claims
        bool intelligenceEnabled; // off until owner enables adopted params (hedge must be live)
        // Internal: a public 17-field struct getter exceeds the compiler
        // stack; holders read the thresholds via the two views below.
        IntelligenceParams intelligenceParams;
        uint256 exposureBps; // target short / NAV; BPS while disabled
        uint256 cycleEntryPriceUsd; // BTC price (8 dec) at cycle start
        uint256 cyclePeakPriceUsd; // highest cranked price since entry
        uint256 cycleTroughPriceUsd; // lowest cranked price since entry
        uint256 reversalCutTroughUsd; // trough in force at last reversal cut; 0 = none
        uint256 lastExposureCutAt; // timestamp of last exposure cut; 0 = none
        bool exposureRestorePending; // disabled below 1x: deviation crank restores
        PendingDeviation pendingDeviation;
        PendingIntelligence pendingIntelligence;
    }

    State internal _s;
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
    event OrphanResidualSweptToInsurance(int256 residualUsd, uint256 insuranceFundUsd);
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
    // SafeERC20/Address errors that can bubble up from the libraries
    // (declared here so the vault ABI lists every revert it can raise,
    // exactly as when SafeERC20 was inlined in this contract).
    error SafeERC20FailedOperation(address token);
    error AddressInsufficientBalance(address account);
    error AddressEmptyCode(address target);
    error FailedInnerCall();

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
        // Both oracles must answer in 8 decimals: every price below is
        // read as 1e8-scaled, so an 18- or 6-decimal feed wired in by
        // mistake would misprice by orders of magnitude instead of
        // failing. ChainlinkOracle already enforces this on its feed;
        // the vault does not trust the implementation to have done so.
        if (IOracle(btcOracle_).decimals() != 8 || IOracle(collateralOracle_).decimals() != 8) {
            revert WrongDecimals();
        }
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
        // Mirror into State for the delegatecalled libraries (see State).
        _s.collateral = IERC20(collateral_);
        _s.down = BTCDown(down_);
        _s.btcOracle = IOracle(btcOracle_);
        _s.collateralOracle = IOracle(collateralOracle_);
        _s.anchor = block.timestamp;
        _s.cutoffSeconds = cutoffSeconds_;
        _s.feeBps = feeBps_;
        _s.initialPriceUsd = initialPriceUsd_;
        _s.cashBufferBps = cashBufferBps_;
        _s.driftBandBps = driftBandBps_;
        _s.dustUsd = dustUsd_;
        _s.deviationBandBps = deviationBandBps_;
        _s.exposureBps = BPS;
    }

    // --- Public state getters (exact pre-split ABI) ---

    function adapter() external view returns (ILazyPerpAdapter) {
        return _s.adapter;
    }

    function exitSwap() external view returns (IExitSwap) {
        return _s.exitSwap;
    }

    function payoutBtc() external view returns (IERC20) {
        return _s.payoutBtc;
    }

    function nextEpochToSettle() external view returns (uint256) {
        return _s.nextEpochToSettle;
    }

    function lastResizePriceUsd() external view returns (uint256) {
        return _s.lastResizePriceUsd;
    }

    function lastResizeAt() external view returns (uint256) {
        return _s.lastResizeAt;
    }

    function hedgeActive() external view returns (bool) {
        return _s.hedgeActive;
    }

    function depositsPaused() external view returns (bool) {
        return _s.depositsPaused;
    }

    /// @notice Insurance fund marked at the collateral price q (USD, 18
    ///         dec). The fund itself is tracked in collateral units, so
    ///         a depeg marks it down with the cash it sits in and a
    ///         withdrawal can never take more units than the fund holds
    ///         (AI re-verification finding B1).
    function insuranceFundUsd() external view returns (uint256) {
        return VaultAccountingLib.insuranceFundUsdInternal(_s);
    }

    function insuranceFundUnits() external view returns (uint256) {
        return _s.insuranceFundUnits;
    }

    function insuranceSplitBps() external view returns (uint256) {
        return _s.insuranceSplitBps;
    }

    function depegPauseThresholdQ() external view returns (uint256) {
        return _s.depegPauseThresholdQ;
    }

    function totalQueuedDeposits() external view returns (uint256) {
        return _s.totalQueuedDeposits;
    }

    function expectedOrderId() external view returns (uint256) {
        return _s.expectedOrderId;
    }

    function totalClaimablePayouts() external view returns (uint256) {
        return _s.totalClaimablePayouts;
    }

    function intelligenceEnabled() external view returns (bool) {
        return _s.intelligenceEnabled;
    }

    function exposureBps() external view returns (uint256) {
        return _s.exposureBps;
    }

    function cycleEntryPriceUsd() external view returns (uint256) {
        return _s.cycleEntryPriceUsd;
    }

    function cyclePeakPriceUsd() external view returns (uint256) {
        return _s.cyclePeakPriceUsd;
    }

    function cycleTroughPriceUsd() external view returns (uint256) {
        return _s.cycleTroughPriceUsd;
    }

    function reversalCutTroughUsd() external view returns (uint256) {
        return _s.reversalCutTroughUsd;
    }

    function lastExposureCutAt() external view returns (uint256) {
        return _s.lastExposureCutAt;
    }

    function exposureRestorePending() external view returns (bool) {
        return _s.exposureRestorePending;
    }

    function pendingDeviation()
        external
        view
        returns (
            bool active,
            uint256 referencePriceUsd,
            uint256 triggerPriceUsd,
            uint256 targetNotionalUsd,
            uint256 actualBeforeUsd,
            uint256 begunAt
        )
    {
        PendingDeviation storage p = _s.pendingDeviation;
        return (p.active, p.referencePriceUsd, p.triggerPriceUsd, p.targetNotionalUsd, p.actualBeforeUsd, p.begunAt);
    }

    function pendingIntelligence()
        external
        view
        returns (
            bool active,
            uint256 triggerPriceUsd,
            uint256 exposureBpsBefore,
            uint256 exposureBpsAfter,
            uint256 targetNotionalUsd,
            uint256 begunAt
        )
    {
        PendingIntelligence storage p = _s.pendingIntelligence;
        return (p.active, p.triggerPriceUsd, p.exposureBpsBefore, p.exposureBpsAfter, p.targetNotionalUsd, p.begunAt);
    }

    /// @notice Sets the perp adapter — only once, then locked. The adapter
    ///         is constructed with this vault's address, so it cannot be a
    ///         constructor argument without address prediction.
    function setAdapter(address adapter_) external onlyOwner {
        if (adapter_ == address(0)) revert ZeroAddress();
        if (address(_s.adapter) != address(0)) revert AdapterAlreadySet();
        _s.adapter = ILazyPerpAdapter(adapter_);
        emit AdapterSet(adapter_);
    }

    /// @notice Wires the opt-in exit-swap router and its BTC token —
    ///         only once, then locked. The adopted default payout is
    ///         the stablecoin (docs/OWNER_DECISIONS.md #4); leaving
    ///         this unset keeps every payout there, and wiring it only
    ///         adds the per-claim BTC opt-in.
    function setExitSwap(address router_, address btcToken_) external onlyOwner {
        if (router_ == address(0) || btcToken_ == address(0)) revert ZeroAddress();
        if (address(_s.exitSwap) != address(0)) revert ExitSwapAlreadySet();
        if (IERC20Metadata(btcToken_).decimals() != 8) revert WrongDecimals();
        _s.exitSwap = IExitSwap(router_);
        _s.payoutBtc = IERC20(btcToken_);
        emit ExitSwapSet(router_, btcToken_);
    }

    // --- Insurance fund (excluded from NAV, held as vault cash) ---

    /// @notice Owner sets the share of mint/redemption fees earmarked to
    ///         insurance. Adopted value 2500 (25%, docs/OWNER_DECISIONS.md
    ///         #5), set at deploy; 0 (all fees to NAV) is only the
    ///         unwired constructor state.
    function setInsuranceSplitBps(uint256 splitBps) external onlyOwner {
        if (splitBps > BPS) revert InvalidInsuranceSplit();
        _s.insuranceSplitBps = splitBps;
        emit InsuranceSplitSet(splitBps);
    }

    /// @notice Anyone may top up insurance; it mints nothing and does not
    ///         move the NAV or the DOWN price.
    function depositInsurance(uint256 amount) external nonReentrant {
        VaultAccountingLib.depositInsurance(_s, amount);
    }

    /// @notice Owner withdraws insurance collateral, capped at the
    ///         earmark's marked value and at cash beyond escrow/payouts,
    ///         so holder money can never leave through this path.
    function withdrawInsurance(address to, uint256 amount) external onlyOwner nonReentrant {
        VaultAccountingLib.withdrawInsurance(_s, to, amount);
    }

    // --- Depeg deposit pause (REDESIGN §4; adopted q < 0.98) ---

    /// @notice Owner sets the depeg threshold q (8 dec) below which new
    ///         deposit queueing pauses; 0 disables the pause. Adopted
    ///         value 98_000_000 (q < 0.98, docs/OWNER_DECISIONS.md #3),
    ///         set at deploy; 0 is only the unwired constructor state.
    ///         A threshold
    ///         above the peg (q > 1) would pause deposits at par and
    ///         is rejected as a wiring mistake.
    function setDepegPauseThresholdQ(uint256 thresholdQ) external onlyOwner {
        if (thresholdQ > 1e8) revert InvalidDepegThreshold();
        _s.depegPauseThresholdQ = thresholdQ;
        emit DepegPauseThresholdSet(thresholdQ);
    }

    /// @notice True while new deposit queueing is paused on depeg:
    ///         threshold enabled and (fresh q below it, or q cannot be
    ///         verified fresh — new money does not enter on an
    ///         unverifiable peg). At q == threshold deposits resume.
    ///         Reporting read: never reverts.
    function depegDepositPauseActive() public view returns (bool) {
        return VaultAccountingLib.depegDepositPauseActive(_s);
    }

    // --- Intelligence: opt-in exposure state machine (INTELLIGENCE.md) ---
    // Implementation: contracts/libraries/VaultIntelligenceLib.sol and
    // the cranks in VaultCrankLib.sol (delegatecall; see State).

    /// @notice Council-adopted intelligence thresholds (2026-12-15,
    ///         docs/OWNER_DECISIONS.md #1). See VaultIntelligenceLib.
    function adoptedIntelligenceParams() public pure returns (IntelligenceParams memory) {
        return VaultIntelligenceLib.adoptedParams();
    }

    /// @notice Owner enables the intelligence with explicit thresholds
    ///         and starts a fresh cycle at the current fresh BTC price,
    ///         at full 1x exposure. See VaultIntelligenceLib.enable.
    function enableIntelligence(IntelligenceParams calldata p) external onlyOwner {
        VaultIntelligenceLib.enable(_s, p, pendingBatch[_s.nextEpochToSettle].priced);
    }

    /// @notice Owner disables the intelligence: the target returns to
    ///         pure 1x immediately, and if exposure had been cut the
    ///         deviation crank becomes due at once to resize back.
    function disableIntelligence() external onlyOwner {
        VaultIntelligenceLib.disable(_s);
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
        return VaultIntelligenceLib.cutParams(_s);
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
        return VaultIntelligenceLib.reversalParams(_s);
    }

    /// @notice Permissionless intelligence crank. See VaultCrankLib.
    function crankIntelligence() external nonReentrant {
        VaultCrankLib.crankIntelligence(_s, pendingBatch[_s.nextEpochToSettle].priced);
    }

    /// @notice Async intelligence crank, phase 1. See VaultCrankLib.
    function beginIntelligenceAdjustment() external nonReentrant {
        VaultCrankLib.beginIntelligenceAdjustment(_s, pendingBatch[_s.nextEpochToSettle].priced);
    }

    /// @notice Async intelligence crank, phase 2. See VaultCrankLib.
    function finalizeIntelligenceAdjustment() external nonReentrant {
        VaultCrankLib.finalizeIntelligenceAdjustment(_s);
    }

    /// @notice Permissionless retry after an intelligence ladder ended
    ///         unfilled. See VaultCrankLib.
    function retryIntelligenceResize() external nonReentrant {
        VaultCrankLib.retryIntelligenceResize(_s);
    }

    // --- Epoch clock ---

    function epochEnd(uint256 epoch) public view returns (uint256) {
        return VaultAccountingLib.epochEnd(_s, epoch);
    }

    function currentEpoch() public view returns (uint256) {
        return VaultAccountingLib.currentEpoch(_s);
    }

    /// @notice Epoch a request submitted now belongs to: after the cutoff
    ///         it rolls to the next epoch automatically and is never priced
    ///         in the closing one (WEEKLY_BATCH §1, anti-gaming).
    function queueEpoch() public view returns (uint256) {
        return VaultAccountingLib.queueEpoch(_s);
    }

    // --- NAV identity (REDESIGN §2) ---

    /// @notice Vault cash in USD (18 dec, signed). See VaultAccountingLib.
    function cashUsd() public view returns (int256) {
        return VaultAccountingLib.cashUsd(_s);
    }

    /// @notice The single NAV identity. Reporting read: no freshness checks
    ///         (settlement enforces them before pricing anything).
    function navUsd() public view returns (int256) {
        return VaultAccountingLib.navUsd(_s);
    }

    /// @notice DOWN price in USD (18 dec): NAV / supply, initial price when
    ///         the vault is empty, 0 when NAV is terminal.
    function downPriceUsd() public view returns (uint256) {
        return VaultAccountingLib.downPriceUsd(_s);
    }

    /// @notice Target short notional: NAV at 1x (REDESIGN §3), scaled by
    ///         the intelligence exposure while that opt-in mode is on.
    function targetShortNotionalUsd() public view returns (uint256) {
        return VaultAccountingLib.targetShortNotionalUsd(_s);
    }

    /// @notice Signed drift of the actual notional from target, in bps of
    ///         target (the reconciliation measuring instrument, item 5).
    function notionalDriftBps() external view returns (int256) {
        return VaultAccountingLib.notionalDriftBps(_s);
    }

    /// @notice Actual notional / NAV in bps (10,000 = exactly -1x).
    function effectiveLeverageBps() external view returns (uint256) {
        return VaultAccountingLib.effectiveLeverageBps(_s);
    }

    /// @notice The current gate verdict with every measured value (§5).
    ///         Reporting read: never reverts. See VaultGateLib.
    function gateState() external view returns (GateState memory) {
        return VaultGateLib.gateState(_s);
    }

    // --- Queue (VaultFlowsLib) ---

    function queueDeposit(uint256 amount) external nonReentrant returns (uint256 epoch) {
        return VaultFlowsLib.queueDeposit(_s, epochs, queuedDeposit, amount);
    }

    function queueRedemption(uint256 amount) external nonReentrant returns (uint256 epoch) {
        return VaultFlowsLib.queueRedemption(_s, epochs, queuedRedemption, amount);
    }

    /// @notice Cancellation only before the epoch cutoff; after it the
    ///         request is firm (WEEKLY_BATCH §1).
    function cancelDeposit(uint256 epoch) external nonReentrant {
        VaultFlowsLib.cancelDeposit(_s, epochs, queuedDeposit, epoch);
    }

    function cancelRedemption(uint256 epoch) external nonReentrant {
        VaultFlowsLib.cancelRedemption(_s, epochs, queuedRedemption, epoch);
    }

    // --- Settlement (WEEKLY_BATCH §2; VaultSettlementLib) ---

    /// @notice Permissionless crank: settle the next epoch once ended.
    function settleEpoch(uint256 epoch) external nonReentrant {
        VaultSettlementLib.settleEpoch(_s, epochs, pendingBatch, epoch);
    }

    /// @notice Restatement crank (RECONCILIATION_GATE §4). See
    ///         VaultSettlementLib.restateEpoch.
    function restateEpoch(uint256 epoch) external nonReentrant {
        VaultSettlementLib.restateEpoch(_s, epochs, pendingBatch, epoch);
    }

    /// @notice Async phase 1: strike the batch price, apply flows, place
    ///         the maker-ladder resize. See VaultSettlementLib.
    function beginEpochSettlement(uint256 epoch) external nonReentrant {
        VaultSettlementLib.beginEpochSettlement(_s, epochs, pendingBatch, epoch);
    }

    /// @notice Async phase 2: release a priced batch. See
    ///         VaultSettlementLib.
    function finalizeEpochSettlement(uint256 epoch) external nonReentrant {
        VaultSettlementLib.finalizeEpochSettlement(_s, epochs, pendingBatch, epoch);
    }

    /// @notice Permissionless retry after a ladder ended unfilled.
    function retryEpochResize(uint256 epoch) external nonReentrant {
        VaultSettlementLib.retryEpochResize(_s, epochs, pendingBatch, epoch);
    }

    // --- Deviation trigger (WEEKLY_BATCH §3, MAKER_EXECUTION §2; VaultCrankLib) ---

    /// @notice Whether the intra-epoch deviation crank is due.
    function deviationAdjustmentNeeded() external view returns (bool) {
        return VaultCrankLib.deviationAdjustmentNeeded(_s, pendingBatch[_s.nextEpochToSettle].priced);
    }

    /// @notice Permissionless intra-epoch hedge adjustment (synchronous).
    function adjustForDeviation() external nonReentrant {
        VaultCrankLib.adjustForDeviation(_s, pendingBatch[_s.nextEpochToSettle].priced);
    }

    /// @notice Async deviation adjustment, phase 1 (maker ladder).
    function beginDeviationAdjustment() external nonReentrant {
        VaultCrankLib.beginDeviationAdjustment(_s, pendingBatch[_s.nextEpochToSettle].priced);
    }

    /// @notice Async deviation adjustment, phase 2 (reconcile/release).
    function finalizeDeviationAdjustment() external nonReentrant {
        VaultCrankLib.finalizeDeviationAdjustment(_s);
    }

    /// @notice Permissionless retry after a deviation ladder ended
    ///         unfilled.
    function retryDeviationResize() external nonReentrant {
        VaultCrankLib.retryDeviationResize(_s);
    }

    // --- Claims (VaultFlowsLib) ---

    /// @notice Claims a settled epoch's minted DOWN and/or redemption
    ///         payout in the stablecoin (full deposit refund on a
    ///         terminal epoch). Unclaimed amounts do not expire into
    ///         the vault.
    function claim(uint256 epoch) external nonReentrant {
        VaultFlowsLib.claim(_s, epochs, queuedDeposit, queuedRedemption, claimed, epoch, false, 0);
    }

    /// @notice Exact amounts `claim(epoch)` would pay `user` now:
    ///         (DOWN from a settled deposit, stablecoin payout).
    ///         (0, 0) if unsettled, already claimed, or nothing queued.
    function claimPreview(uint256 epoch, address user)
        external
        view
        returns (uint256 downAmount, uint256 payoutAmount)
    {
        return VaultFlowsLib.claimPreview(_s, epochs, queuedDeposit, queuedRedemption, claimed, epoch, user);
    }

    /// @notice Estimated DOWN for a deposit priced right now (fee and
    ///         collateral mark applied). Estimate only: the weekly
    ///         batch settles at its own later snapshot price.
    function previewDeposit(uint256 amount) external view returns (uint256) {
        return VaultFlowsLib.previewDeposit(_s, amount);
    }

    /// @notice Estimated stablecoin payout for redeeming `amount` DOWN
    ///         priced right now. Estimate only, like previewDeposit.
    function previewRedemption(uint256 amount) external view returns (uint256) {
        return VaultFlowsLib.previewRedemption(_s, amount);
    }

    /// @notice Opt-in BTC payout (REDESIGN §5): same claim as `claim`,
    ///         but the stablecoin payout is swapped into BTC through
    ///         the wired router at the redeemer's cost, reverting
    ///         below `minBtcOut`.
    function claimInBtc(uint256 epoch, uint256 minBtcOut) external nonReentrant {
        VaultFlowsLib.claim(_s, epochs, queuedDeposit, queuedRedemption, claimed, epoch, true, minBtcOut);
    }

    /// @notice BTC the exit swap would pay for this user's settled
    ///         payout right now (0 when unset, unclaimable, or the
    ///         router cannot price). Reporting read: never reverts.
    function exitSwapQuote(uint256 epoch, address user) external view returns (uint256) {
        return VaultFlowsLib.exitSwapQuote(_s, epochs, queuedDeposit, queuedRedemption, claimed, epoch, user);
    }

    /// @notice Emergency full close of the short (owner). Risk-reducing
    ///         actions are never gated by the reconciliation checks.
    function emergencyClose() external onlyOwner {
        VaultCrankLib.emergencyClose(_s);
    }

    /// @notice True after `emergencyClose` until the owner resumes: the
    ///         weekly settlement then prices flows at the unhedged NAV
    ///         and targets a zero short — it never reopens by itself.
    function emergencyClosed() external view returns (bool) {
        return _s.emergencyClosed;
    }

    event HedgeResumed();

    /// @notice Owner-only resume after an emergency close: clears the
    ///         emergency state so the next weekly settlement reopens the
    ///         short at its target. Nothing reopens in this call itself.
    function resumeHedge() external onlyOwner {
        _s.emergencyClosed = false;
        emit HedgeResumed();
    }
}
