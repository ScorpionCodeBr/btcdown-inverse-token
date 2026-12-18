// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/extensions/IERC20Metadata.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "./BTCDown.sol";
import "./interfaces/IOracle.sol";
import "./interfaces/IPerpAdapter.sol";

// =====================================================================
// LEGACY / SUPERSEDED — this is NOT the current product.
// On 2026-12-15 the author adopted the credible package: USDC
// collateral, a 1x short, weekly batched rebalancing and lazy
// settlement. That design lives in contracts/BTCDownVaultV2.sol
// (with contracts/interfaces/ILazyPerpAdapter.sol); start there.
// This file is the Phase 1 design it replaced — wBTC collateral, a
// 2x short, daily rebalancing, redemption always in BTC — kept as
// history and as a tested reference skeleton. Its tests still run
// in the suite (test/BTCDownVault.t.sol and test/Deploy.t.sol; the
// fork test is skipped without an RPC URL), so do not delete or
// silently break it, but do not build new product work on it and do
// not treat its gaps or TODOs as the current queue. The technical
// description below documents the legacy design as built, not the
// adopted one. No mainnet and no real money without a separate,
// express decision by the author.
// =====================================================================

/// @title BTCDownVault — vault of the bitcoin inverse token (-1x daily)
/// @notice HOW IT WORKS (summary; the detail is in WHITEPAPER.md):
///         The user deposits wBTC and receives DOWN. Only 8-decimal
///         collateral is accepted — the constructor reverts `WrongDecimals`
///         otherwise, and the same check applies to both oracles.
///         tBTC has 18 decimals, so despite being the design's named
///         alternative collateral it cannot be plugged in directly: it
///         needs an 8-decimal wrapper first. The vault uses the BTC
///         as margin to hold a perpetual short of 2x the NAV. Since the
///         collateral is already long 1x, the net is -1x: DOWN rises when BTC falls
///         and falls when BTC rises. Redemption is always in BTC:
///         burn DOWN and receive NAV / BTC price.
/// @notice FORMULA BETWEEN REBALANCES (P0 = reference price):
///         NAV(P) = NAV0 * (2 - P / P0). Implemented in `currentNavUsd()`
///         as storedNavUsd * (2*referencePrice - price) / referencePrice.
///         If P >= 2*P0 in a single period, the NAV goes to zero (floor at 0).
/// @notice REBALANCING: `rebalance()` realizes the PnL, records the current NAV
///         as the new `storedNavUsd`, resets `referencePrice` to the current
///         price and resizes the short to 2x the NAV. Called 1x a day (or
///         hourly in high volatility). Without it, an accumulated BTC rally
///         would zero the vault; with it, the token has volatility decay
///         (see simulation: sideways BTC for 10 days => NAV -8.77%).
/// @notice KEEPER: `rebalance()` is callable by the owner or by the address
///         set with `setKeeper` (0 = no keeper) — the keeper is the
///         Chainlink Automation registry (or Gelato executor) in production,
///         so rebalancing does not depend on the owner being online. The
///         keeper moves no value to itself and it cannot extract anything
///         from the vault — but extra rebalances are not free to the vault:
///         each one settles PnL, and on a real adapter the settlement cost
///         is paid from the NAV (up to ~0.20-0.28% of NAV per full
///         settlement on GMX, per the project's cost model — zero on the
///         mock, so no test measures the cost itself). Keeper guard
///         (2026-12-12, local hardening of the documented keeper gap): a
///         non-owner keeper may call `rebalance()` only while
///         `rebalanceNeeded()` is true (otherwise `UpkeepNotNeeded`, the
///         same check `performUpkeep` always made), so a compromised
///         keeper cannot force repeated settlements; and a keeper
///         rebalance does NOT re-anchor a tripped circuit breaker — only
///         an owner rebalance clears it (the keeper still rebalances the
///         hedge during the move, deposits just stay blocked until the
///         owner re-anchors or the price returns inside the band). The
///         owner may rebalance at any time. `rebalanceNeeded()` is true when a day passed since the
///         reference was last reset (any deposit/redeem also resets it, via
///         `_settle`) or when the price moved more than 5% from the
///         reference; `checkUpkeep`/`performUpkeep` expose the same check in
///         the Chainlink Automation interface (`checkUpkeep` never reverts —
///         a stale/divergent price reads as "not needed", because a
///         rebalance would revert on that price anyway).
/// @notice PNL SETTLEMENT: the formula NAV already includes the short's
///         profit/loss, but the vault's wBTC balance only tracks the NAV if the PnL
///         is actually settled. That is why `_settle()` calls
///         `perpAdapter.settlePnl(price)` on every deposit/redeem/rebalance:
///         short profit enters the vault in wBTC, loss leaves. Without this, a
///         redemption after a BTC fall would ask for more wBTC than the vault has
///         (e.g.: 3 BTC of redemption with only 1 BTC deposited) and revert.
///         The vault approves the adapter in the constructor (only to withdraw the
///         settled loss); the adapter is immutable and chosen at deploy.
/// @notice ORACLE: two sources (primary Chainlink, secondary Pyth in
///         production). `_currentPrice()` rejects a stale price (> 1 hour,
///         or with a timestamp in the future) from either source and reverts
///         `PriceDivergence` if the sources diverge by more than 1% (100 bps). Rejection is fail-closed:
///         while they diverge, every operation and every price read
///         reverts — the equivalent of a pause — and recovers on its own
///         when the sources agree again, with no owner action.
///         The price used is always the primary source's.
/// @notice SCALE: oracle price with 8 decimals; internal USD and DOWN price with
///         18 decimals; wBTC with 8 decimals. The 8-decimal assumption is
///         enforced in the constructor (`WrongDecimals`) for the collateral
///         and for both oracles — every conversion in the vault divides by
///         1e8. Initial reference price:
///         1 DOWN = US$ 100 when BTC = US$ 90,000.
/// @notice Standard fees: 10 bps (0.10%) on mint and on redeem; maximum 10 bps.
///         The insurance fund is separate wBTC, with no DOWN minting.
/// @notice EXPOSURE LIMITS: `setLimits` caps a single deposit (`maxDepositUsd`)
///         and the total NAV (`navCapUsd`); 0 disables a limit. Redemptions are
///         never limited — holders can always exit (subject to pause).
/// @notice Educational MVP, NOT AUDITED. Do not use with real money.
///         The real adapter (GMX/Hyperliquid) is a stub; in the MVP the vault runs
///         with the MockPerpAdapter in tests.
contract BTCDownVault is Pausable, ReentrancyGuard, Ownable {
    using SafeERC20 for IERC20;

    // ------------------------------------------------------------------ immutables
    IERC20 public immutable wbtc; // 8 decimals
    BTCDown public immutable down;
    IOracle public immutable oracle;
    /// @notice Second price source (Pyth in production). See `_currentPrice`.
    IOracle public immutable secondaryOracle;
    IPerpAdapter public immutable perpAdapter;

    // ------------------------------------------------------------------ constants
    /// @notice Inverse target: 1 = -1x. Required short = (1 + target) * NAV.
    uint256 public constant TARGET_LEVERAGE = 1;
    /// @notice Short / NAV: 2 for the -1x target (generalization: 1 + target).
    uint256 public constant SHORT_MULTIPLIER = 1 + TARGET_LEVERAGE; // 2
    /// @notice Initial DOWN price: US$ 100 (18 decimals).
    uint256 public constant INITIAL_DOWN_PRICE_USD = 100e18;
    /// @notice Maximum oracle price age: 1 hour.
    uint256 public constant MAX_PRICE_AGE = 1 hours;
    /// @notice Maximum divergence between the two price sources: 1% (100 bps).
    uint256 public constant MAX_DIVERGENCE_BPS = 100;
    /// @notice Maximum fee: 10 bps (0.10%), enforced on-chain by `setFees`.
    ///         The project range is 0.05%-0.10%: the 0.05% floor is the
    ///         intended operating range (governance policy), not an on-chain
    ///         bound — the owner can set fees down to 0 (e.g. a fee holiday).
    ///         Only the ceiling is guaranteed by the contract (see
    ///         WHITEPAPER.md §8).
    uint256 public constant MAX_FEE_BPS = 10;
    uint256 public constant BPS_DENOMINATOR = 10_000;
    /// @notice Keeper cadence: a rebalance is due once a day since the
    ///         reference was last reset (see `rebalanceNeeded`).
    uint256 public constant REBALANCE_INTERVAL = 1 days;
    /// @notice Keeper deviation: a rebalance is also due when the price moved
    ///         more than 5% from the reference price, even inside the day.
    uint256 public constant REBALANCE_DEVIATION_BPS = 500;
    /// @notice Circuit breaker: a deposit is blocked while the price moved
    ///         more than 15% from the price at the last rebalance
    ///         (`circuitBreakerReferencePrice`). Redemptions are never
    ///         blocked by it. An owner rebalance resets the anchor and
    ///         clears it; a keeper rebalance while it is tripped settles
    ///         and resizes the hedge but leaves the anchor alone, so only
    ///         the owner re-opens deposits after a >15% move (see
    ///         `circuitBreakerActive`).
    uint256 public constant CIRCUIT_BREAKER_BPS = 1500;

    // ------------------------------------------------------------------ state
    /// @notice Reference price of the current period, 8 decimals.
    uint256 public referencePrice;
    /// @notice Price at the last rebalance (8 decimals) — the anchor of the
    ///         circuit breaker. Only `rebalance()` (and the deploy) moves
    ///         it: deposits and redemptions settle the NAV reference
    ///         (`referencePrice`) on every operation, but they must NOT move
    ///         this one — otherwise any redemption, however small, would
    ///         clear the breaker, and a dust redemption would unblock
    ///         deposits at the "blocked" price. The breaker therefore
    ///         measures the move since the last rebalance. A keeper
    ///         rebalance re-anchors it only while it is NOT tripped (the
    ///         normal cadence, so slow drift never trips it spuriously);
    ///         once tripped, only an owner rebalance clears it.
    uint256 public circuitBreakerReferencePrice;
    /// @notice NAV at the last rebalance (or at deploy), USD 18 decimals.
    uint256 public storedNavUsd;
    /// @notice Mint fee in bps (default 10 = 0.10%).
    uint256 public mintFeeBps = 10;
    /// @notice Redeem fee in bps (default 10 = 0.10%).
    uint256 public redeemFeeBps = 10;
    /// @notice wBTC in the insurance fund (does not mint DOWN, not part of the NAV).
    uint256 public insuranceFundWBTC;
    /// @notice Maximum USD value (18 decimals) of a single deposit; 0 = no limit.
    ///         Launch guard against one depositor sizing the vault alone at the start.
    uint256 public maxDepositUsd;
    /// @notice Maximum total NAV in USD (18 decimals); 0 = no limit.
    ///         Launch guard: the vault refuses deposits that would take the NAV above
    ///         the cap. Both limits are set by the owner (multisig/timelock in
    ///         production) and are 0 by default — the launch values are a
    ///         governance decision, not baked into the contract.
    uint256 public navCapUsd;
    /// @notice Keeper allowed to call `rebalance()` besides the owner
    ///         (Chainlink Automation registry or Gelato executor in
    ///         production); address(0) = no keeper. Set by the owner.
    address public keeper;
    /// @notice Timestamp of the last reference reset — updated by `_settle`,
    ///         so any deposit/redeem/rebalance/emergency close resets the
    ///         keeper's 1-day timer, not only `rebalance()` itself.
    uint256 public lastReferenceResetAt;

    // ------------------------------------------------------------------ events
    event Deposited(address indexed user, uint256 wbtcIn, uint256 downMinted, uint256 feeDown);
    event Redeemed(address indexed user, uint256 downBurned, uint256 wbtcOut, uint256 feeWbtc);
    event Rebalanced(
        uint256 indexed oldReferencePrice,
        uint256 indexed newReferencePrice,
        uint256 newNavUsd,
        uint256 newShortNotionalUsd
    );
    event FeesSet(uint256 mintFeeBps, uint256 redeemFeeBps);
    event LimitsSet(uint256 maxDepositUsd, uint256 navCapUsd);
    event KeeperSet(address keeper);
    event InsuranceDeposited(address indexed from, uint256 amount);
    event InsuranceWithdrawn(address indexed to, uint256 amount);
    /// @notice Emitted when a full redemption sweeps the orphaned NAV (accumulated
    ///         fees) into the insurance fund (see `redeem`).
    event OrphanedFeesSweptToInsurance(uint256 amount);
    /// @notice Emitted when realized funding with no holders (zero supply)
    ///         goes to the insurance fund instead of the NAV (see
    ///         `_settleFunding`). `wbtcAmount` is the wBTC that entered (positive
    ///         funding) or left (negative funding) the insurance fund.
    event OrphanedFundingSweptToInsurance(int256 fundingUsd, uint256 wbtcAmount);

    // ------------------------------------------------------------------ errors
    error ZeroAmount();
    /// @notice A zero address was passed where a real contract is required
    ///         (constructor). The same error is used by BTCDown,
    ///         ChainlinkOracle and the adapters — the vault used to revert
    ///         with a `require` string here, the only place left doing so.
    error ZeroAddress();
    /// @notice `withdrawInsurance` asked for more than the insurance fund holds.
    error InsufficientInsuranceBalance();
    error StalePrice();
    /// @notice The collateral token or one of the oracles does not use
    ///         8 decimals, so its amounts/prices cannot feed the vault's
    ///         math (every conversion divides by 1e8). Same guard as the
    ///         ChainlinkOracle's own `WrongDecimals`, applied here at the
    ///         gate: the vault is where an external token or a custom
    ///         oracle gets wired in.
    error WrongDecimals(uint8 decimals);
    /// @notice The two price sources diverged by more than 1% (100 bps).
    ///         Fail-closed: the operation reverts until the sources agree
    ///         again (see the oracle warning in the contract header).
    error PriceDivergence();
    error ZeroPrice();
    error InsufficientOutput();
    error FeeTooHigh();
    /// @notice A single deposit above `maxDepositUsd` (0 = no limit).
    error DepositTooLarge();
    /// @notice The deposit would take the NAV above `navCapUsd` (0 = no limit).
    error NavCapExceeded();
    /// @notice `rebalance()` called by an address that is neither the owner
    ///         nor the keeper set with `setKeeper`.
    error NotKeeperOrOwner();
    /// @notice `performUpkeep` — or `rebalance()` called by the keeper —
    ///         while `rebalanceNeeded()` is false (the schedule or the
    ///         deviation did not trigger, or a deposit/redeem just reset
    ///         the reference). The owner is exempt: an owner `rebalance()`
    ///         is always allowed.
    error UpkeepNotNeeded();
    /// @notice A deposit was attempted while the price moved more than
    ///         `CIRCUIT_BREAKER_BPS` (15%) from the reference price.
    ///         Redemptions are never blocked by the breaker; only an owner
    ///         rebalance resets the anchor and clears it.
    error CircuitBreakerTripped();
    /// @notice NAV zeroed (BTC >= 2x the reference price in a single period).
    ///         The vault is terminal: new deposits revert with this error
    ///         (before, the deposit fell into a division-by-zero panic in
    ///         `grossDown / pricePerDown`). There is no "revival" with new
    ///         money — reviving the vault would make the old DOWN, which are worth
    ///         zero, worth something again at the new depositor's expense.
    ///         Only a new vault restarts the token (see WHITEPAPER.md §4).
    error NavZero();

    constructor(
        address wbtc_,
        address down_,
        address oracle_,
        address secondaryOracle_,
        address perpAdapter_,
        uint256 initialReferencePrice
    ) Ownable(msg.sender) {
        if (
            wbtc_ == address(0) || down_ == address(0) || oracle_ == address(0) || secondaryOracle_ == address(0)
                || perpAdapter_ == address(0)
        ) revert ZeroAddress();
        if (initialReferencePrice == 0) revert ZeroPrice();
        // The vault's math hardcodes 8 decimals for the collateral and
        // for both oracle prices (e.g. `usdValue = wbtcAmount * price18
        // / 1e8`). A token or oracle with other decimals would silently
        // misprice every deposit, redemption and NAV by orders of
        // magnitude, so the deploy is rejected instead of deploying a
        // vault that misprices from day one. The check reads the token's
        // own `decimals()` (a token without the metadata extension
        // reverts here, fail-closed) and the oracles' `decimals()` from
        // the IOracle interface they must implement.
        uint8 wbtcDecimals = IERC20Metadata(wbtc_).decimals();
        if (wbtcDecimals != 8) revert WrongDecimals(wbtcDecimals);
        uint8 oracleDecimals = IOracle(oracle_).decimals();
        if (oracleDecimals != 8) revert WrongDecimals(oracleDecimals);
        uint8 secondaryOracleDecimals = IOracle(secondaryOracle_).decimals();
        if (secondaryOracleDecimals != 8) revert WrongDecimals(secondaryOracleDecimals);
        wbtc = IERC20(wbtc_);
        down = BTCDown(down_);
        oracle = IOracle(oracle_);
        secondaryOracle = IOracle(secondaryOracle_);
        perpAdapter = IPerpAdapter(perpAdapter_);
        referencePrice = initialReferencePrice;
        circuitBreakerReferencePrice = initialReferencePrice;
        storedNavUsd = 0;
        lastReferenceResetAt = block.timestamp;
        // The adapter is immutable and chosen at deploy: the vault authorizes it to
        // withdraw wBTC only to settle the short's loss in `settlePnl`
        // (profit flows the other way, from the adapter to the vault).
        wbtc.forceApprove(address(perpAdapter_), type(uint256).max);
    }

    // ------------------------------------------------------------------ price / NAV
    /// @notice Current oracle price (primary source), rejecting a stale
    ///         price from either source and divergence between the sources.
    ///         A timestamp in the future is also treated as stale: without
    ///         the check, `block.timestamp - updatedAt` would underflow and
    ///         panic (0x11) instead of reverting `StalePrice` — a price with
    ///         an early `publishTime` (e.g.: Pyth publisher clock)
    ///         would lock the vault with a panic until the timestamp passed.
    /// @dev Divergence is measured on the lower price:
    ///      |p1 - p2| * 10,000 / min(p1, p2) > 100 bps reverts
    ///      `PriceDivergence`. The limit is strict: divergence of
    ///      exactly 1% (100 bps) is accepted. Both sources must be
    ///      fresh — a stale secondary source locks the vault just
    ///      like the primary, because without it there is no way to check
    ///      divergence. The returned price is always the primary source's.
    function _currentPrice() internal view returns (uint256 price) {
        // Capture the timestamp once: besides saving a read, it avoids
        // the two freshness checks seeing different instants.
        uint256 now_ = block.timestamp;
        uint256 updatedAt;
        (price, updatedAt) = oracle.getPrice();
        if (price == 0) revert ZeroPrice();
        if (updatedAt > now_ || now_ - updatedAt > MAX_PRICE_AGE) revert StalePrice();
        (uint256 price2, uint256 updatedAt2) = secondaryOracle.getPrice();
        if (price2 == 0) revert ZeroPrice();
        if (updatedAt2 > now_ || now_ - updatedAt2 > MAX_PRICE_AGE) revert StalePrice();
        uint256 hi = price > price2 ? price : price2;
        uint256 lo = price > price2 ? price2 : price;
        if (((hi - lo) * BPS_DENOMINATOR) / lo > MAX_DIVERGENCE_BPS) revert PriceDivergence();
        return price;
    }

    /// @notice Current BTC price (8 decimals), with freshness check.
    function currentPrice() external view returns (uint256) {
        return _currentPrice();
    }

    /// @notice Current NAV in USD (18 decimals), via the formula NAV0 * (2 - P/P0).
    /// @dev If P >= 2*P0 in the period, returns 0. Perp funding and unrealized
    ///      PnL enter the NAV via `storedNavUsd` on every operation
    ///      (`_settle`, called at the start of deposit/redeem/rebalance and on
    ///      emergency close); between operations the NAV follows the
    ///      linear formula and funding accrued since the last operation is not
    ///      in it yet — it only enters when the next operation settles it.
    ///      EXCEPTION — SHORT CLOSED: if the short is closed (notional 0,
    ///      e.g.: after `emergencyCloseAndPause`), the formula no longer holds,
    ///      because it assumes the short open at 2x the NAV. In that case the vault
    ///      only holds BTC and the NAV is the wBTC balance (minus the insurance fund,
    ///      which is not part of the NAV) times the current price. Without this, after
    ///      closing the short the NAV would keep following the open-short
    ///      formula: if the price rose again, the NAV would go to zero (or the
    ///      deposit would revert `NavZero`) with the vault full of BTC, and the
    ///      BTC would be stuck with no function to withdraw them; if the price
    ///      fell, the NAV would be overestimated and the deposit would enter at
    ///      the wrong price. NOTE — reopening is NOT immediate:
    ///      `emergencyCloseAndPause` also pauses the vault, and deposit,
    ///      redeem and rebalance revert while paused. Only after the
    ///      owner calls `unpause()` does the first deposit/redeem/
    ///      rebalance record that NAV via `_settle` and reopen the short at 2x,
    ///      and the formula holds again. While paused, not even redemption
    ///      works — holders depend on the owner to resume the vault.
    function currentNavUsd() public view returns (uint256) {
        if (down.totalSupply() == 0) return storedNavUsd;
        uint256 price = _currentPrice();
        if (perpAdapter.shortNotionalUsd() == 0) {
            uint256 balance = wbtc.balanceOf(address(this));
            uint256 navBalance = balance > insuranceFundWBTC ? balance - insuranceFundWBTC : 0;
            // USD 18 dec = balance (8 dec) * price (8 dec) * 1e10 / 1e8
            return (navBalance * price * 1e10) / 1e8;
        }
        if (price >= 2 * referencePrice) return 0;
        return (storedNavUsd * (2 * referencePrice - price)) / referencePrice;
    }

    /// @notice Price of 1 DOWN in USD (18 decimals). US$ 100 before the 1st deposit.
    function downPriceUsd() public view returns (uint256) {
        uint256 supply = down.totalSupply();
        if (supply == 0) return INITIAL_DOWN_PRICE_USD;
        return (currentNavUsd() * 1e18) / supply;
    }

    /// @notice Target short notional in USD (18 decimals) for the current NAV.
    /// @dev Notional reconciliation (approved direction, 2026-12-15): the
    ///      accounting must be checked against the notional the venue
    ///      actually holds, never assumed. In this legacy MVP the target is
    ///      `SHORT_MULTIPLIER` times the NAV; the approved redesign keeps
    ///      the same reconciliation against its 1x target.
    function targetShortNotionalUsd() public view returns (uint256) {
        return SHORT_MULTIPLIER * currentNavUsd();
    }

    /// @notice Drift between the venue's actual short notional and the
    ///         target, in bps of the target (10,000 = 100%).
    /// @dev Zero right after a deposit/rebalance on a synchronous adapter;
    ///      it grows as the price moves the NAV away from the open notional
    ///      and, on an async venue, while an adjustment order is pending or
    ///      after one fails. A closed short against a positive NAV reads
    ///      10,000 (the whole hedge is missing). If the target is zero
    ///      (no holders, or a zero NAV) any open notional also reads
    ///      10,000, and no open notional reads 0.
    function notionalDriftBps() public view returns (uint256) {
        uint256 target = targetShortNotionalUsd();
        uint256 actual = perpAdapter.shortNotionalUsd();
        if (target == 0) return actual == 0 ? 0 : BPS_DENOMINATOR;
        uint256 diff = actual > target ? actual - target : target - actual;
        return (diff * BPS_DENOMINATOR) / target;
    }

    // ------------------------------------------------------------------ internal settlement
    /// @notice Realizes the PnL and the funding up to the current price: records the live NAV
    ///         as the new `storedNavUsd` and resets `referencePrice` to the
    ///         current price.
    /// @dev Called at the start of deposit/redeem and by `rebalance()`. Without
    ///      this, a deposit made after the price moved would be added
    ///      to the old NAV on the wrong basis and the NAV would be distorted
    ///      (the new money would enter worth 2 - P/P0 times its value).
    ///      After settlement, the factor (2 - P/P0) is 1, so adding or
    ///      subtracting the USD value is exact.
    ///      Settling the PnL in wBTC (`settlePnl`) is part of the settlement:
    ///      it moves the short's profit/loss into/out of the vault, so
    ///      that the vault's wBTC balance tracks the NAV and redemption
    ///      can be paid (see the warning in the contract header).
    ///      Pending funding (`settleFunding`) is also settled here, on
    ///      EVERY operation — not only on rebalance: the mint and
    ///      redeem price must include the accrued funding, otherwise whoever enters or
    ///      exits transfers value with the old holders. With US$ 9,000 of funding
    ///      to receive and a NAV of US$ 135,000 (BTC at US$ 45k), a
    ///      deposit of 1 BTC would mint 300 DOWN at US$ 150 instead of 281.25
    ///      DOWN at US$ 160 — the depositor would capture US$ 2,250 of the funding
    ///      (25% of it, their pro-rata share) when settling it at the next
    ///      rebalance; and with US$ 9,000 of funding to pay, a full redemption
    ///      would leave with 3 BTC instead of 2.8 BTC, leaving the debt to the
    ///      remaining holders (or to nobody, with zero supply). With no holders
    ///      the funding goes to the insurance fund (see `_settleFunding`).
    function _settle(uint256 price) internal {
        storedNavUsd = currentNavUsd();
        referencePrice = price;
        // The reference was just reset: the keeper's 1-day timer restarts
        // here, on every operation — not only on `rebalance()`.
        lastReferenceResetAt = block.timestamp;
        perpAdapter.settlePnl(price);
        storedNavUsd = _settleFunding(storedNavUsd, price);
        // TERMINAL NAV: with no NAV backing, every wBTC in the vault is
        // insurance remainder. A short loss (or funding paid) larger than
        // the NAV backing eats the insurance fund's wBTC — the adapter
        // withdraws from the vault's total balance, capped at it — but
        // `insuranceFundWBTC` is only bookkeeping and would keep saying
        // the old amount. Without this reconciliation the public view
        // overstates the fund and `withdrawInsurance` for the full
        // bookkeeping amount reverts for insufficient balance.
        // (With NAV > 0 the balance is NAV backing + insurance, so the
        // reconciliation only applies here, where the NAV is exactly 0.)
        if (storedNavUsd == 0) {
            insuranceFundWBTC = wbtc.balanceOf(address(this));
        }
    }

    /// @notice Settles the perp's pending funding in wBTC and adds the realized
    ///         value to the NAV (called by `_settle`, on every operation).
    /// @dev Funding only enters the NAV after being settled (`settleFunding`),
    ///      which also zeroes the pending amount on the adapter. Adding the funding read
    ///      (`pendingFundingUsd`) without settling would have two problems: the NAV
    ///      would count money the vault does not have in wBTC (redemption
    ///      would ask for more BTC than the balance) and the same funding would be added
    ///      again at every rebalance, because nothing would mark it as
    ///      consumed. Funding paid that exceeds the NAV zeroes the NAV (floor at 0).
    ///      NO HOLDERS (zero supply), the realized funding does NOT go to the NAV:
    ///      redemption settles the funding before paying, so orphaned funding
    ///      only arises if it accrues after a full redemption (with
    ///      the short closed and no new holders); adding it to `storedNavUsd`
    ///      with no holders would create orphaned NAV and reopen a short with no backing —
    ///      and the next depositor would capture that value for free when minting
    ///      at a fixed US$ 100 (e.g.: US$ 9,000 of funding after a full redemption,
    ///      with BTC at US$ 45k, would leave the NAV at US$ 9,000 and the next
    ///      deposit of 1 BTC would mint 450 DOWN at US$ 120 effective, not
    ///      US$ 100).
    ///      With no holders the funding belongs to the insurance fund, like the
    ///      orphaned fees of a full redemption: funding received enters in wBTC
    ///      into the insurance fund; funding paid leaves the insurance fund (the vault balance with no
    ///      holders is only the insurance fund, so that is where the adapter withdraws from),
    ///      capped at the insurance fund balance.
    function _settleFunding(uint256 nav, uint256 price) internal returns (uint256) {
        int256 funding = perpAdapter.settleFunding(price);
        if (funding == 0) return nav;
        if (down.totalSupply() == 0) {
            uint256 wbtcAmount = (uint256(funding > 0 ? funding : -funding) * 1e8) / (price * 1e10);
            if (funding > 0) {
                insuranceFundWBTC += wbtcAmount;
            } else if (wbtcAmount > 0) {
                insuranceFundWBTC = wbtcAmount >= insuranceFundWBTC ? 0 : insuranceFundWBTC - wbtcAmount;
            }
            emit OrphanedFundingSweptToInsurance(funding, wbtcAmount);
            return nav;
        }
        if (funding > 0) return nav + uint256(funding);
        uint256 owed = uint256(-funding);
        return owed >= nav ? 0 : nav - owed;
    }

    // ------------------------------------------------------------------ mint / burn
    /// @notice Deposits `wbtcAmount` (8 decimals) and mints DOWN at the current price.
    /// @dev The mint fee is charged in DOWN (the user receives less DOWN).
    ///      On the 1st deposit the price is US$ 100: 1 BTC at US$ 90,000 mints 900 DOWN.
    ///      CIRCUIT BREAKER: while the price moved more than 15% from the
    ///      price at the last rebalance, deposits revert
    ///      `CircuitBreakerTripped` — no new money enters at a possibly
    ///      manipulated or flash-moved price. Redemptions are never blocked
    ///      by it, and only a rebalance re-anchors the breaker and clears
    ///      it (a redemption — even a dust one — does not).
    ///      If the NAV zeroed (BTC >= 2x P0 in a single period), reverts `NavZero`:
    ///      the vault is terminal and accepts no new deposits.
    function deposit(uint256 wbtcAmount) external nonReentrant whenNotPaused returns (uint256 downMinted) {
        if (wbtcAmount == 0) revert ZeroAmount();
        uint256 price = _currentPrice(); // 8 decimals
        // TERMINAL NAV outranks the breaker: with holders and a zero live
        // NAV the vault is terminal — the deposit reverts `NavZero`, not
        // `CircuitBreakerTripped`. The NAV is read live, not inferred from
        // the price alone: with the short closed (e.g. after
        // `emergencyCloseAndPause` + `unpause`), the NAV is the wBTC
        // balance times the price, so a price above 2x the reference does
        // NOT mean terminal — the breaker handles that case, and a
        // rebalance re-anchors the reference. With no holders there is no
        // NAV to zero, so a first deposit at a moved price is still allowed
        // (it mints at the US$ 100 reference).
        if (down.totalSupply() > 0 && currentNavUsd() == 0) revert NavZero();
        // The check reads the reference BEFORE `_settle` resets it to the
        // current price — after settlement the deviation would always be 0.
        if (_circuitBreakerTripped(price)) revert CircuitBreakerTripped();
        _settle(price);
        uint256 price18 = price * 1e10; // USD 18 decimals per BTC
        // usdValue (18 dec) = wbtcAmount (8 dec) * price18 / 1e8
        uint256 usdValue = (wbtcAmount * price18) / 1e8;
        // EXPOSURE LIMITS: a single deposit above the cap, or one that would
        // take the NAV above the cap, reverts. Both limits are 0 = no limit
        // by default; the check uses the NAV after `_settle` (the live NAV),
        // so a deposit at a moved price is measured against the real NAV,
        // not the stale stored one. The limits do NOT stop redemptions:
        // holders can always exit (subject to pause), even at the cap.
        if (maxDepositUsd != 0 && usdValue > maxDepositUsd) revert DepositTooLarge();
        if (navCapUsd != 0 && storedNavUsd + usdValue > navCapUsd) revert NavCapExceeded();
        uint256 pricePerDown = downPriceUsd();
        // NAV zeroed (BTC >= 2x P0 in the period): the vault is terminal.
        // Without this check, the division below would fall into a panic (division by
        // zero) instead of reverting with a clear error.
        if (pricePerDown == 0) revert NavZero();
        uint256 grossDown = (usdValue * 1e18) / pricePerDown;
        // Fee rounds UP (ceil): with floor division a redemption split
        // into 999-sat chunks would pay zero fee at 10 bps (Tese 63).
        // Ceil keeps a zero bps fee at zero (9999 / 10000 = 0).
        uint256 fee = (grossDown * mintFeeBps + BPS_DENOMINATOR - 1) / BPS_DENOMINATOR;
        downMinted = grossDown - fee;
        if (downMinted == 0) revert InsufficientOutput();

        wbtc.safeTransferFrom(msg.sender, address(this), wbtcAmount);
        storedNavUsd += usdValue;
        down.mint(msg.sender, downMinted);
        // Keeps the short at 2x the NAV after the deposit.
        perpAdapter.adjustShort(SHORT_MULTIPLIER * storedNavUsd, price);
        emit Deposited(msg.sender, wbtcAmount, downMinted, fee);
    }

    /// @notice Burns `downAmount` and redeems in wBTC: NAV / BTC price.
    /// @dev The redeem fee is charged in wBTC (the user receives less BTC).
    ///      Example (zero fee): 900 DOWN after a 50% fall are worth US$ 135,000
    ///      and redeem 135,000 / 45,000 = 3 BTC; after a 50% rise they are worth
    ///      US$ 45,000 and redeem 45,000 / 135,000 = 0.33 BTC.
    function redeem(uint256 downAmount) external nonReentrant whenNotPaused returns (uint256 wbtcOut) {
        if (downAmount == 0) revert ZeroAmount();
        uint256 price = _currentPrice(); // 8 decimals
        _settle(price);
        uint256 price18 = price * 1e10;
        uint256 pricePerDown = downPriceUsd();
        // usdValue (18 dec) = downAmount * pricePerDown / 1e18
        uint256 usdValue = (downAmount * pricePerDown) / 1e18;
        // wbtcOut (8 dec) = usdValue * 1e8 / price18
        uint256 grossWbtc = (usdValue * 1e8) / price18;
        // Fee rounds UP (ceil), never down: floor division made every
        // redemption below 1,000 sats fee-free at 10 bps, so splitting
        // 1 BTC into 100,101 chunks of 999 sats erased the whole
        // US$ 90 fee (Tese 63). With ceil the split pays 100,101 sats,
        // more than the 100,000-sat single-redemption fee; the minimum
        // redeemable gross rises from 1 to 2 sats. Zero bps stays zero.
        uint256 fee = (grossWbtc * redeemFeeBps + BPS_DENOMINATOR - 1) / BPS_DENOMINATOR;
        wbtcOut = grossWbtc - fee;
        if (wbtcOut == 0) revert InsufficientOutput();

        // Burn before transferring (checks-effects-interactions).
        // The fee stays in the vault in wBTC and keeps belonging to the remaining
        // holders, so the NAV falls only by the net redeemed value.
        uint256 feeUsd = (fee * price18) / 1e8;
        down.burn(msg.sender, downAmount);
        storedNavUsd -= (usdValue - feeUsd);
        wbtc.safeTransfer(msg.sender, wbtcOut);
        // FULL REDEMPTION: if the supply zeroed, the remaining NAV is only accumulated
        // redeem fees (and rounding dust) with no holders.
        // Without this sweep, that value would be left orphaned in `storedNavUsd` and
        // the next depositor would capture it for free when minting at a fixed US$ 100
        // — e.g.: a full redemption with a 0.10% fee leaves US$ 135 orphaned
        // and the new cycle's price/DOWN would go to US$ 100.40 with no
        // market move — and the short would stay open at 2x that NAV
        // with no holders. The value goes to the insurance fund (that is what
        // the fees are for) and the short closes in the `adjustShort(0)` below.
        if (down.totalSupply() == 0) {
            uint256 balance = wbtc.balanceOf(address(this));
            uint256 leftover = balance > insuranceFundWBTC ? balance - insuranceFundWBTC : 0;
            if (leftover > 0) {
                insuranceFundWBTC += leftover;
                emit OrphanedFeesSweptToInsurance(leftover);
            }
            storedNavUsd = 0;
        }
        perpAdapter.adjustShort(SHORT_MULTIPLIER * storedNavUsd, price);
        emit Redeemed(msg.sender, downAmount, wbtcOut, fee);
    }

    // ------------------------------------------------------------------ rebalancing
    /// @notice Realizes the period PnL, resets the reference and resizes the short.
    /// @dev Owner any time; keeper only while `rebalanceNeeded()` (see the
    ///      KEEPER note in the contract header — each settlement costs the
    ///      NAV on a real adapter, so the keeper cannot force extras).
    ///      1x a day, or hourly in high volatility. The PnL and the
    ///      pending funding are settled in wBTC inside `_settle`
    ///      (funding enters the NAV already realized — see `_settle`).
    ///      `nonReentrant` because `_settle` moves wBTC.
    function rebalance() external nonReentrant whenNotPaused {
        bool callerIsOwner = msg.sender == owner();
        if (!callerIsOwner && msg.sender != keeper) revert NotKeeperOrOwner();
        if (!callerIsOwner && !rebalanceNeeded()) revert UpkeepNotNeeded();
        _rebalance(callerIsOwner);
    }

    /// @notice The rebalance body, shared by `rebalance()` and
    ///         `performUpkeep()` (an external self-call via `this.rebalance()`
    ///         would make `msg.sender` the vault itself and fail the keeper
    ///         check, so the check lives in the entry points, not here).
    /// @param callerIsOwner Whether the entry point was called by the
    ///        owner. Only an owner rebalance re-anchors a TRIPPED circuit
    ///        breaker; a keeper rebalance re-anchors it only while it is
    ///        not tripped (normal cadence). Either way the hedge is
    ///        settled and resized — the guard never blocks protecting it.
    function _rebalance(bool callerIsOwner) internal {
        uint256 price = _currentPrice();
        uint256 oldReferencePrice = referencePrice;
        _settle(price);
        // Only a rebalance re-anchors the circuit breaker: deposits and
        // redemptions settle the NAV reference in `_settle`, but they
        // leave this anchor alone (see `circuitBreakerReferencePrice`).
        // And a keeper rebalance does not clear a tripped breaker: the
        // anchor stays, deposits stay blocked, until the owner
        // re-anchors or the price returns inside the 15% band.
        if (callerIsOwner || !_circuitBreakerTripped(price)) {
            circuitBreakerReferencePrice = price;
        }
        uint256 targetShort = SHORT_MULTIPLIER * storedNavUsd;
        perpAdapter.adjustShort(targetShort, price);
        emit Rebalanced(oldReferencePrice, price, storedNavUsd, targetShort);
    }

    /// @notice Whether the circuit breaker is active at the current price:
    ///         the price moved more than `CIRCUIT_BREAKER_BPS` (15%) from
    ///         the price at the last rebalance
    ///         (`circuitBreakerReferencePrice`). Strict limit: exactly 15%
    ///         does not trip (same convention as the 1% oracle divergence
    ///         and the 5% rebalance deviation). Reverts on a stale/divergent
    ///         price, like `rebalanceNeeded` — the breaker reads the live
    ///         price. Only a rebalance re-anchors the breaker: deposits and
    ///         redemptions settle the NAV reference but leave this anchor
    ///         alone, so a dust redemption cannot clear it. Once tripped,
    ///         only an OWNER rebalance re-anchors it (a keeper rebalance
    ///         still settles and resizes the hedge, but deposits stay
    ///         blocked); while not tripped, a keeper rebalance re-anchors
    ///         as part of the normal cadence. The owner can also rebalance
    ///         an empty vault to reset the deploy reference.
    function circuitBreakerActive() public view returns (bool) {
        return _circuitBreakerTripped(_currentPrice());
    }

    function _circuitBreakerTripped(uint256 price) internal view returns (bool) {
        uint256 anchor = circuitBreakerReferencePrice;
        uint256 diff = price > anchor ? price - anchor : anchor - price;
        return (diff * BPS_DENOMINATOR) / anchor > CIRCUIT_BREAKER_BPS;
    }

    /// @notice Whether a rebalance is due: a day passed since the reference
    ///         was last reset, or the price moved more than
    ///         `REBALANCE_DEVIATION_BPS` (5%) from the reference.
    /// @dev False with no holders (nothing to rebalance) and while paused.
    ///      Reverts on a stale/divergent price, like `currentPrice()` —
    ///      a rebalance on that price would revert anyway. The price is
    ///      read BEFORE the 1-day shortcut: returning true on the interval
    ///      alone made `checkUpkeep` report "needed" on a stale price once
    ///      a day had passed, so Automation would call a `performUpkeep`
    ///      that reverts `StalePrice` — the opposite of the documented
    ///      "stale reads as not needed". A deposit or redeem resets the
    ///      timer, so a vault with user activity does not need a keeper
    ///      call. The deviation limit is strict: exactly 5% is not enough
    ///      (same convention as the 1% oracle divergence).
    function rebalanceNeeded() public view returns (bool) {
        if (paused()) return false;
        if (down.totalSupply() == 0) return false;
        uint256 price = _currentPrice();
        if (block.timestamp - lastReferenceResetAt >= REBALANCE_INTERVAL) return true;
        uint256 diff = price > referencePrice ? price - referencePrice : referencePrice - price;
        return (diff * BPS_DENOMINATOR) / referencePrice > REBALANCE_DEVIATION_BPS;
    }

    /// @notice Chainlink Automation: whether `performUpkeep` should run.
    /// @dev Never reverts: a stale/divergent price (which would make
    ///      `rebalanceNeeded()` revert) reads as "not needed", because a
    ///      rebalance would revert on that price anyway — the keeper just
    ///      retries when the price is readable again.
    function checkUpkeep(
        bytes calldata /* checkData */
    )
        external
        view
        returns (bool upkeepNeeded, bytes memory performData)
    {
        try this.rebalanceNeeded() returns (bool needed) {
            return (needed, "");
        } catch {
            return (false, "");
        }
    }

    /// @notice Chainlink Automation: runs the rebalance.
    /// @dev Called by the Automation registry, so the registry address must
    ///      be the keeper set with `setKeeper` — `performUpkeep` is keeper-
    ///      gated like `rebalance()`. Re-checks the need first: a deposit/
    ///      redeem between `checkUpkeep` and this call may have already
    ///      reset the reference.
    function performUpkeep(
        bytes calldata /* performData */
    )
        external
        nonReentrant
        whenNotPaused
    {
        bool callerIsOwner = msg.sender == owner();
        if (!callerIsOwner && msg.sender != keeper) revert NotKeeperOrOwner();
        if (!rebalanceNeeded()) revert UpkeepNotNeeded();
        _rebalance(callerIsOwner);
    }

    /// @notice Sets the keeper allowed to call `rebalance()` besides the
    ///         owner (Chainlink Automation registry or Gelato executor in
    ///         production); address(0) revokes the keeper.
    /// @dev Owner only. The keeper moves no value to itself and cannot
    ///      extract funds — but extra rebalances are not free to the vault
    ///      (each settlement is paid from the NAV on a real adapter, up to
    ///      ~0.20-0.28% of NAV per full settlement on GMX, zero on the
    ///      mock), so since 2026-12-12 the keeper is guarded: it may
    ///      rebalance only while `rebalanceNeeded()` is true, and its
    ///      rebalance never clears a tripped circuit breaker — only the
    ///      owner re-anchors that. See the KEEPER note in the header.
    function setKeeper(address keeper_) external onlyOwner {
        keeper = keeper_;
        emit KeeperSet(keeper_);
    }

    // ------------------------------------------------------------------ admin / security
    /// @notice Sets the mint/redeem fees in bps (owner only).
    /// @dev Only the 10 bps ceiling is enforced on-chain (`FeeTooHigh`
    ///      above it). The 0.05% floor in the whitepaper is the intended
    ///      operating range, not a bound: 0 is allowed, so the owner can
    ///      waive fees. See WHITEPAPER.md §8.
    function setFees(uint256 newMintFeeBps, uint256 newRedeemFeeBps) external onlyOwner {
        if (newMintFeeBps > MAX_FEE_BPS || newRedeemFeeBps > MAX_FEE_BPS) revert FeeTooHigh();
        mintFeeBps = newMintFeeBps;
        redeemFeeBps = newRedeemFeeBps;
        emit FeesSet(newMintFeeBps, newRedeemFeeBps);
    }

    /// @notice Sets the exposure limits (USD, 18 decimals); 0 disables a limit.
    /// @dev Owner only (multisig/timelock in production). The limits are a launch
    ///      guard, not a sybil-proof cap: one actor can split across addresses,
    ///      so they bound a single deposit and the total NAV, not an identity.
    ///      Lowering the NAV cap below the current NAV only blocks new deposits —
    ///      it never blocks redemptions.
    function setLimits(uint256 maxDepositUsd_, uint256 navCapUsd_) external onlyOwner {
        maxDepositUsd = maxDepositUsd_;
        navCapUsd = navCapUsd_;
        emit LimitsSet(maxDepositUsd_, navCapUsd_);
    }

    /// @notice Deposits wBTC into the insurance fund (without minting DOWN).
    function depositInsurance(uint256 amount) external nonReentrant {
        if (amount == 0) revert ZeroAmount();
        wbtc.safeTransferFrom(msg.sender, address(this), amount);
        insuranceFundWBTC += amount;
        emit InsuranceDeposited(msg.sender, amount);
    }

    /// @notice Withdraws from the insurance fund (owner only, emergencies only).
    /// @dev Reverts on a zero `to`: this is the vault's only transfer to a
    ///      caller-supplied address, and the check must not depend on the
    ///      collateral token's own zero-address behaviour — the vault's own
    ///      `ZeroAddress` error applies to any 8-decimal collateral.
    function withdrawInsurance(address to, uint256 amount) external onlyOwner {
        if (to == address(0)) revert ZeroAddress();
        if (amount > insuranceFundWBTC) revert InsufficientInsuranceBalance();
        insuranceFundWBTC -= amount;
        wbtc.safeTransfer(to, amount);
        emit InsuranceWithdrawn(to, amount);
    }

    /// @notice Pauses deposits, redeems and rebalancing (emergency).
    function pause() external onlyOwner {
        _pause();
    }

    function unpause() external onlyOwner {
        _unpause();
    }

    /// @notice Closes the short and pauses (extreme emergency). Does not redeem by itself.
    /// @dev `nonReentrant` because `closeAll` now settles the PnL in wBTC.
    ///      Settles first (`_settle`): records the live NAV and resets the
    ///      reference to the current price before closing the short, so
    ///      `storedNavUsd` is not left stale. After closing, the NAV
    ///      becomes the wBTC balance times the price (see `currentNavUsd`),
    ///      because without an open short the linear formula no longer holds.
    ///      `_settle` also settles the
    ///      pending funding: without this, the accrued funding would stay stuck
    ///      in the adapter — with funding to receive, whoever redeemed before the
    ///      next rebalance would lose their share (the balance-mode NAV
    ///      would not include the funding); with funding to pay, redemption
    ///      would overpay at the perp's expense.
    ///      Funding is only zeroed by `settleFunding`, so no other
    ///      path would realize it after closing.
    ///      The pause locks EVERYTHING until the owner calls `unpause()` — deposit,
    ///      redeem and rebalance revert while paused, including redemption
    ///      (the short is already closed, with no market risk, but redemption
    ///      stays blocked). Only after `unpause()` does the first deposit/
    ///      redeem/rebalance reopen the short at 2x the NAV (see `currentNavUsd`).
    ///      The close does NOT re-anchor the circuit breaker (only a rebalance
    ///      does): after `unpause()`, deposits can still be blocked until a
    ///      rebalance if the price moved more than 15% since the last rebalance.
    ///      ALREADY PAUSED: pausing first is the natural incident sequence
    ///      (stop the flows, then close the short), so the close must work
    ///      while paused — the final `_pause()` is conditional. An
    ///      unconditional `_pause()` reverts `EnforcedPause` when already
    ///      paused, rolling back the whole close and leaving the short
    ///      open until the owner unpaused, reopening deposits/redemptions
    ///      in the middle of the incident.
    function emergencyCloseAndPause() external nonReentrant onlyOwner {
        uint256 price = _currentPrice();
        _settle(price);
        perpAdapter.closeAll(price);
        if (!paused()) _pause();
    }
}
