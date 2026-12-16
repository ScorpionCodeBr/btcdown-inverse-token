// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "../BTCDownVaultV2.sol";
import "./VaultAccountingLib.sol";

/// @title VaultFlowsLib — queue, cancel and claim user flows
/// @notice External library (delegatecall) split out of `BTCDownVaultV2`
///         for the EIP-170 runtime limit; behaviour unchanged (see
///         VaultAccountingLib header). Queued collateral is escrow, not
///         NAV; queued DOWN stays in supply until burned at settlement.
///         The nonReentrant gate stays on the vault wrappers.
library VaultFlowsLib {
    using SafeERC20 for IERC20;

    uint256 internal constant BPS = 10_000;

    event ClaimedInBtc(uint256 indexed epoch, address indexed user, uint256 payoutCollateral, uint256 btcOut);
    event DepositQueued(uint256 indexed epoch, address indexed user, uint256 amount);
    event RedemptionQueued(uint256 indexed epoch, address indexed user, uint256 amount);
    event DepositCancelled(uint256 indexed epoch, address indexed user, uint256 amount);
    event RedemptionCancelled(uint256 indexed epoch, address indexed user, uint256 amount);
    event Claimed(uint256 indexed epoch, address indexed user, uint256 downAmount, uint256 payoutAmount);

    error ZeroAmount();
    error CutoffPassed();
    error NothingQueued();
    error EpochNotSettled();
    error AlreadyClaimed();
    error DepositsPaused();
    error DepegDepositPause(uint256 q, uint256 thresholdQ);
    error ExitSwapNotSet();
    error NoPayoutToSwap();
    error ExitSwapSlippage(uint256 btcOut, uint256 minBtcOut);

    function queueDeposit(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => mapping(address => uint256)) storage queuedDeposit,
        uint256 amount
    ) external returns (uint256 epoch) {
        if (amount == 0) revert ZeroAmount();
        // Restated drift (§4): new money must not buy a mis-hedged vault
        // unknowingly. Redemption queueing never pauses.
        if (s.depositsPaused) revert DepositsPaused();
        // Depeg (REDESIGN §4, only when the owner enabled a threshold):
        // new money does not enter while the collateral trades below
        // the threshold or its price cannot be verified fresh.
        // Deposits queued before the depeg still settle at marked q.
        if (VaultAccountingLib.depegDepositPauseActiveInternal(s)) {
            (uint256 q,) = s.collateralOracle.getPrice();
            revert DepegDepositPause(q, s.depegPauseThresholdQ);
        }
        epoch = VaultAccountingLib.queueEpochInternal(s);
        s.collateral.safeTransferFrom(msg.sender, address(this), amount);
        queuedDeposit[epoch][msg.sender] += amount;
        epochs[epoch].totalDeposits += amount;
        s.totalQueuedDeposits += amount;
        emit DepositQueued(epoch, msg.sender, amount);
    }

    function queueRedemption(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => mapping(address => uint256)) storage queuedRedemption,
        uint256 amount
    ) external returns (uint256 epoch) {
        if (amount == 0) revert ZeroAmount();
        epoch = VaultAccountingLib.queueEpochInternal(s);
        // DOWN escrows in the vault and stays in totalSupply until burned
        // at settlement; its owner keeps the price exposure until then.
        IERC20(address(s.down)).safeTransferFrom(msg.sender, address(this), amount);
        queuedRedemption[epoch][msg.sender] += amount;
        epochs[epoch].totalRedemptions += amount;
        emit RedemptionQueued(epoch, msg.sender, amount);
    }

    /// @notice Cancellation only before the epoch cutoff; after it the
    ///         request is firm (WEEKLY_BATCH §1).
    function cancelDeposit(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => mapping(address => uint256)) storage queuedDeposit,
        uint256 epoch
    ) external {
        if (block.timestamp >= VaultAccountingLib.epochEndInternal(s, epoch) - s.cutoffSeconds) {
            revert CutoffPassed();
        }
        uint256 amount = queuedDeposit[epoch][msg.sender];
        if (amount == 0) revert NothingQueued();
        queuedDeposit[epoch][msg.sender] = 0;
        epochs[epoch].totalDeposits -= amount;
        s.totalQueuedDeposits -= amount;
        s.collateral.safeTransfer(msg.sender, amount);
        emit DepositCancelled(epoch, msg.sender, amount);
    }

    function cancelRedemption(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => mapping(address => uint256)) storage queuedRedemption,
        uint256 epoch
    ) external {
        if (block.timestamp >= VaultAccountingLib.epochEndInternal(s, epoch) - s.cutoffSeconds) {
            revert CutoffPassed();
        }
        uint256 amount = queuedRedemption[epoch][msg.sender];
        if (amount == 0) revert NothingQueued();
        queuedRedemption[epoch][msg.sender] = 0;
        epochs[epoch].totalRedemptions -= amount;
        IERC20(address(s.down)).safeTransfer(msg.sender, amount);
        emit RedemptionCancelled(epoch, msg.sender, amount);
    }

    /// @notice Claims a settled epoch's minted DOWN and/or redemption
    ///         payout in the stablecoin (full deposit refund on a
    ///         terminal epoch), or — opt-in per claim, REDESIGN §5 —
    ///         with the stablecoin payout swapped into BTC through the
    ///         wired router at the redeemer's cost, reverting below
    ///         `minBtcOut` so a bad fill never consumes the claim.
    ///         Minted DOWN from a same-epoch deposit is still delivered
    ///         as DOWN. The stablecoin claim is the adopted default
    ///         payout (docs/OWNER_DECISIONS.md #4); BTC is opt-in only.
    ///         Unclaimed amounts
    ///         do not expire into the vault.
    function claim(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => mapping(address => uint256)) storage queuedDeposit,
        mapping(uint256 => mapping(address => uint256)) storage queuedRedemption,
        mapping(uint256 => mapping(address => bool)) storage claimed,
        uint256 epoch,
        bool inBtc,
        uint256 minBtcOut
    ) external {
        if (inBtc && address(s.exitSwap) == address(0)) revert ExitSwapNotSet();
        BTCDownVaultV2.Epoch storage e = epochs[epoch];
        if (!e.settled) revert EpochNotSettled();
        if (claimed[epoch][msg.sender]) revert AlreadyClaimed();
        if (queuedDeposit[epoch][msg.sender] == 0 && queuedRedemption[epoch][msg.sender] == 0) {
            revert NothingQueued();
        }
        (uint256 downAmount, uint256 payoutAmount) =
            claimAmountsInternal(s, epochs, queuedDeposit, queuedRedemption, claimed, epoch, msg.sender);
        if (inBtc && payoutAmount == 0) revert NoPayoutToSwap();
        claimed[epoch][msg.sender] = true;
        if (downAmount > 0) IERC20(address(s.down)).safeTransfer(msg.sender, downAmount);
        if (payoutAmount > 0) {
            s.totalClaimablePayouts -= payoutAmount;
            if (inBtc) {
                s.collateral.forceApprove(address(s.exitSwap), payoutAmount);
                // The router is not trusted: neither to honour minBtcOut
                // nor to report honestly what it delivered (AI
                // re-verification finding B2 — a lying return value
                // consumed the claim while delivering 0 BTC). Measure
                // the recipient's actual BTC balance delta; a short
                // delivery reverts and the claim stays open.
                uint256 btcBefore = s.payoutBtc.balanceOf(msg.sender);
                uint256 collateralBefore = s.collateral.balanceOf(address(this));
                s.exitSwap.swapExactIn(payoutAmount, minBtcOut, msg.sender);
                // Never leave a live allowance behind: a router that
                // delivered BTC while pulling nothing kept an allowance
                // over the whole payout and could drain vault cash
                // later (AI re-verification finding B3).
                s.collateral.forceApprove(address(s.exitSwap), 0);
                uint256 btcAfter = s.payoutBtc.balanceOf(msg.sender);
                uint256 btcOut = btcAfter > btcBefore ? btcAfter - btcBefore : 0;
                if (btcOut < minBtcOut) revert ExitSwapSlippage(btcOut, minBtcOut);
                // The interface promises the router pulls exactly
                // collateralIn; anything else leaves the payout in the
                // vault (inflating NAV) or takes holder money.
                uint256 collateralAfter = s.collateral.balanceOf(address(this));
                uint256 pulled = collateralBefore > collateralAfter
                    ? collateralBefore - collateralAfter
                    : 0;
                if (pulled != payoutAmount) revert ExitSwapSlippage(btcOut, minBtcOut);
                emit ClaimedInBtc(epoch, msg.sender, payoutAmount, btcOut);
            } else {
                s.collateral.safeTransfer(msg.sender, payoutAmount);
            }
        }
        emit Claimed(epoch, msg.sender, downAmount, payoutAmount);
    }

    /// @notice What `claim(epoch)` would pay `user` right now:
    ///         (DOWN minted by a settled deposit, stablecoin payout of
    ///         a settled redemption or terminal refund). (0, 0) when
    ///         the epoch is unsettled, already claimed, or the user
    ///         queued nothing — a wallet can show the exact amounts
    ///         before the user signs, instead of making them recompute
    ///         the batch price, fee and collateral mark by hand.
    function claimPreview(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => mapping(address => uint256)) storage queuedDeposit,
        mapping(uint256 => mapping(address => uint256)) storage queuedRedemption,
        mapping(uint256 => mapping(address => bool)) storage claimed,
        uint256 epoch,
        address user
    ) external view returns (uint256 downAmount, uint256 payoutAmount) {
        return claimAmountsInternal(s, epochs, queuedDeposit, queuedRedemption, claimed, epoch, user);
    }

    /// @notice Estimated DOWN a deposit of `amount` collateral units
    ///         would mint if the batch priced right now (current NAV
    ///         price, current collateral mark q, mint fee applied).
    ///         Estimate only: the epoch settles later at its own
    ///         snapshot price, so the claimed amount will differ if
    ///         BTC or q moves before settlement. 0 when the DOWN price
    ///         is zero (terminal NAV: deposits refund, nothing mints).
    function previewDeposit(BTCDownVaultV2.State storage s, uint256 amount)
        external
        view
        returns (uint256)
    {
        uint256 price = VaultAccountingLib.downPriceUsd(s);
        if (price == 0 || amount == 0) return 0;
        uint256 q = VaultAccountingLib.collateralPriceInternal(s);
        uint256 depUsd = VaultAccountingLib.collateralToUsdInternal(amount, q);
        return (depUsd * (BPS - s.feeBps) / BPS * 1e18) / price;
    }

    /// @notice Estimated stablecoin units a redemption of `amount`
    ///         DOWN would pay if the batch priced right now (current
    ///         NAV price, current collateral mark q, redemption fee
    ///         applied). Estimate only, exactly like previewDeposit:
    ///         settlement strikes its own snapshot price. 0 when the
    ///         DOWN price is zero.
    function previewRedemption(BTCDownVaultV2.State storage s, uint256 amount)
        external
        view
        returns (uint256)
    {
        uint256 price = VaultAccountingLib.downPriceUsd(s);
        if (price == 0 || amount == 0) return 0;
        uint256 q = VaultAccountingLib.collateralPriceInternal(s);
        uint256 payoutUsd = (amount * price / 1e18) * (BPS - s.feeBps) / BPS;
        return VaultAccountingLib.usdToCollateralInternal(payoutUsd, q);
    }

    /// @notice BTC the exit swap would pay for this user's settled
    ///         payout right now (0 when unset, unclaimable, or the
    ///         router cannot price). Reporting read: never reverts.
    function exitSwapQuote(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => mapping(address => uint256)) storage queuedDeposit,
        mapping(uint256 => mapping(address => uint256)) storage queuedRedemption,
        mapping(uint256 => mapping(address => bool)) storage claimed,
        uint256 epoch,
        address user
    ) external view returns (uint256) {
        if (address(s.exitSwap) == address(0)) return 0;
        (, uint256 payoutAmount) =
            claimAmountsInternal(s, epochs, queuedDeposit, queuedRedemption, claimed, epoch, user);
        if (payoutAmount == 0) return 0;
        try s.exitSwap.quoteBtcOut(payoutAmount) returns (uint256 btcOut) {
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
    function claimAmountsInternal(
        BTCDownVaultV2.State storage s,
        mapping(uint256 => BTCDownVaultV2.Epoch) storage epochs,
        mapping(uint256 => mapping(address => uint256)) storage queuedDeposit,
        mapping(uint256 => mapping(address => uint256)) storage queuedRedemption,
        mapping(uint256 => mapping(address => bool)) storage claimed,
        uint256 epoch,
        address user
    ) internal view returns (uint256 downAmount, uint256 payoutAmount) {
        BTCDownVaultV2.Epoch storage e = epochs[epoch];
        if (!e.settled || claimed[epoch][user]) return (0, 0);
        uint256 dep = queuedDeposit[epoch][user];
        uint256 red = queuedRedemption[epoch][user];
        if (e.terminal) {
            payoutAmount = dep; // full refund; redemption shares a zero residual
        } else {
            uint256 q = e.collateralQ;
            if (dep > 0) {
                uint256 depUsd = VaultAccountingLib.collateralToUsdInternal(dep, q);
                downAmount = (depUsd * (BPS - s.feeBps) / BPS * 1e18) / e.priceUsd;
            }
            if (red > 0) {
                uint256 payoutUsd = (red * e.priceUsd / 1e18) * (BPS - s.feeBps) / BPS;
                payoutAmount = VaultAccountingLib.usdToCollateralInternal(payoutUsd, q);
            }
        }
    }
}
