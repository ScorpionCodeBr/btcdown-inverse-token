// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "./BTCDown.sol";
import "./interfaces/IOracle.sol";
import "./interfaces/IPerpAdapter.sol";

/// @title BTCDownVault — vault of the bitcoin inverse token (-1x daily)
/// @notice HOW IT WORKS (summary; the detail is in WHITEPAPER.md):
///         The user deposits wBTC/tBTC and receives DOWN. The vault uses the BTC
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
///         18 decimals; wBTC with 8 decimals. Initial reference price:
///         1 DOWN = US$ 100 when BTC = US$ 90,000.
/// @notice Standard fees: 10 bps (0.10%) on mint and on redeem; maximum 10 bps.
///         The insurance fund is separate wBTC, with no DOWN minting.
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
    /// @notice Maximum fee: 10 bps (0.10%). The project range is 0.05%-0.10%.
    uint256 public constant MAX_FEE_BPS = 10;
    uint256 public constant BPS_DENOMINATOR = 10_000;

    // ------------------------------------------------------------------ state
    /// @notice Reference price of the current period, 8 decimals.
    uint256 public referencePrice;
    /// @notice NAV at the last rebalance (or at deploy), USD 18 decimals.
    uint256 public storedNavUsd;
    /// @notice Mint fee in bps (default 10 = 0.10%).
    uint256 public mintFeeBps = 10;
    /// @notice Redeem fee in bps (default 10 = 0.10%).
    uint256 public redeemFeeBps = 10;
    /// @notice wBTC in the insurance fund (does not mint DOWN, not part of the NAV).
    uint256 public insuranceFundWBTC;

    // ------------------------------------------------------------------ events
    event Deposited(address indexed user, uint256 wbtcIn, uint256 downMinted, uint256 feeDown);
    event Redeemed(address indexed user, uint256 downBurned, uint256 wbtcOut, uint256 feeWbtc);
    event Rebalanced(uint256 indexed oldReferencePrice, uint256 indexed newReferencePrice, uint256 newNavUsd, uint256 newShortNotionalUsd);
    event FeesSet(uint256 mintFeeBps, uint256 redeemFeeBps);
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
    error StalePrice();
    /// @notice The two price sources diverged by more than 1% (100 bps).
    ///         Fail-closed: the operation reverts until the sources agree
    ///         again (see the oracle warning in the contract header).
    error PriceDivergence();
    error ZeroPrice();
    error InsufficientOutput();
    error FeeTooHigh();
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
        require(wbtc_ != address(0) && down_ != address(0) && oracle_ != address(0) && secondaryOracle_ != address(0) && perpAdapter_ != address(0), "zero address");
        if (initialReferencePrice == 0) revert ZeroPrice();
        wbtc = IERC20(wbtc_);
        down = BTCDown(down_);
        oracle = IOracle(oracle_);
        secondaryOracle = IOracle(secondaryOracle_);
        perpAdapter = IPerpAdapter(perpAdapter_);
        referencePrice = initialReferencePrice;
        storedNavUsd = 0;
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
    ///      If the NAV zeroed (BTC >= 2x P0 in a single period), reverts `NavZero`:
    ///      the vault is terminal and accepts no new deposits.
    function deposit(uint256 wbtcAmount) external nonReentrant whenNotPaused returns (uint256 downMinted) {
        if (wbtcAmount == 0) revert ZeroAmount();
        uint256 price = _currentPrice(); // 8 decimals
        _settle(price);
        uint256 price18 = price * 1e10; // USD 18 decimals per BTC
        // usdValue (18 dec) = wbtcAmount (8 dec) * price18 / 1e8
        uint256 usdValue = (wbtcAmount * price18) / 1e8;
        uint256 pricePerDown = downPriceUsd();
        // NAV zeroed (BTC >= 2x P0 in the period): the vault is terminal.
        // Without this check, the division below would fall into a panic (division by
        // zero) instead of reverting with a clear error.
        if (pricePerDown == 0) revert NavZero();
        uint256 grossDown = (usdValue * 1e18) / pricePerDown;
        uint256 fee = (grossDown * mintFeeBps) / BPS_DENOMINATOR;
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
        uint256 fee = (grossWbtc * redeemFeeBps) / BPS_DENOMINATOR;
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
    /// @dev Owner only (in the MVP; in production, a keeper with permission + timelock).
    ///      1x a day, or hourly in high volatility. The PnL and the
    ///      pending funding are settled in wBTC inside `_settle`
    ///      (funding enters the NAV already realized — see `_settle`).
    ///      `nonReentrant` because `_settle` moves wBTC.
    function rebalance() external nonReentrant onlyOwner whenNotPaused {
        uint256 price = _currentPrice();
        uint256 oldReferencePrice = referencePrice;
        _settle(price);
        uint256 targetShort = SHORT_MULTIPLIER * storedNavUsd;
        perpAdapter.adjustShort(targetShort, price);
        emit Rebalanced(oldReferencePrice, price, storedNavUsd, targetShort);
    }

    // ------------------------------------------------------------------ admin / security
    function setFees(uint256 newMintFeeBps, uint256 newRedeemFeeBps) external onlyOwner {
        if (newMintFeeBps > MAX_FEE_BPS || newRedeemFeeBps > MAX_FEE_BPS) revert FeeTooHigh();
        mintFeeBps = newMintFeeBps;
        redeemFeeBps = newRedeemFeeBps;
        emit FeesSet(newMintFeeBps, newRedeemFeeBps);
    }

    /// @notice Deposits wBTC into the insurance fund (without minting DOWN).
    function depositInsurance(uint256 amount) external nonReentrant {
        if (amount == 0) revert ZeroAmount();
        wbtc.safeTransferFrom(msg.sender, address(this), amount);
        insuranceFundWBTC += amount;
        emit InsuranceDeposited(msg.sender, amount);
    }

    /// @notice Withdraws from the insurance fund (owner only, emergencies only).
    function withdrawInsurance(address to, uint256 amount) external onlyOwner {
        require(amount <= insuranceFundWBTC, "insufficient insurance balance");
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
    function emergencyCloseAndPause() external nonReentrant onlyOwner {
        uint256 price = _currentPrice();
        _settle(price);
        perpAdapter.closeAll(price);
        _pause();
    }
}
