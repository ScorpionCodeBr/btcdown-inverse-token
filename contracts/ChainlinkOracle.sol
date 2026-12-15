// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./interfaces/IOracle.sol";

/// @title AggregatorV3Interface — minimal Chainlink Data Feed interface
/// @notice Only the reads the vault needs. The full interface also has
///         `getRoundData`, `latestAnswer` and `latestTimestamp`; they are
///         not used here.
interface AggregatorV3Interface {
    function decimals() external view returns (uint8);
    function description() external view returns (string memory);
    function version() external view returns (uint256);
    function latestRoundData()
        external
        view
        returns (uint80 roundId, int256 answer, uint256 startedAt, uint256 updatedAt, uint80 answeredInRound);
}

/// @title ChainlinkOracle — IOracle adapter over a Chainlink Data Feed
/// @notice Wraps `latestRoundData()` so the vault can read the real BTC/USD
///         feed. The feed must use 8 decimals (checked in the constructor);
///         `decimals()` returns 8 as a constant because `IOracle.decimals`
///         is `pure`. A non-positive answer reverts instead of being cast to
///         a huge uint256: the vault would reject a zero price, but a
///         negative answer must never reach it as a large number. An
///         incomplete round (`answeredInRound < roundId`) reverts
///         `IncompleteRound` for the same fail-closed reason — on the
///         sequencer uptime feed too: an "up" answer not computed in
///         the latest round may hide a pending status change.
///         On an L2 (e.g. Arbitrum) the adapter can also read the Chainlink
///         L2 Sequencer Uptime Feed: while the sequencer is down the price
///         feed stops updating while its last price stays "fresh" for up to
///         1 hour, so the vault could mint/redeem at a stale price during
///         an outage. The check is fail-closed — `getPrice()` reverts while
///         the sequencer is down or within the grace period after it comes
///         back up — and follows the official Chainlink example (grace
///         period of 1 hour). Pass `address(0)` as the sequencer feed on
///         chains without one (e.g. Ethereum L1): then no sequencer check
///         runs. The feed address is chain-specific and must be verified
///         against docs.chain.link before deployment — on Arbitrum One it
///         is 0xFdB631F5EE196F0ed6FAa767959853A9F217697D (verified on-chain:
///         description "L2 Sequencer Uptime Status Feed", 0 decimals).
contract ChainlinkOracle is IOracle {
    AggregatorV3Interface public immutable feed;
    /// @notice L2 Sequencer Uptime Feed, or address(0) when the chain has none.
    AggregatorV3Interface public immutable sequencerUptimeFeed;

    /// @notice Grace period after the sequencer comes back up, during which
    ///         prices are still not trusted (Chainlink's example value).
    uint256 public constant SEQUENCER_GRACE_PERIOD = 3600;

    /// @notice A zero address was passed where a real feed is required
    ///         (constructor). Same error as in BTCDown, the vault and the
    ///         adapters — this was the last `require` string in the oracle.
    error ZeroAddress();
    /// @notice The feed answered zero or a negative price.
    error InvalidAnswer();
    /// @notice The latest round is incomplete (`answeredInRound < roundId`):
    ///         the answer was not computed in the latest round, so it is
    ///         not trusted as the current price (Chainlink's consumption
    ///         guidance). `isFresh` returns false for it too.
    error IncompleteRound();
    /// @notice The feed does not use 8 decimals, so it cannot feed this vault.
    error WrongDecimals(uint8 feedDecimals);
    /// @notice The L2 sequencer is down (the uptime feed answered non-zero).
    error SequencerDown();
    /// @notice The sequencer came back less than the grace period ago, or
    ///         the uptime feed's `startedAt` is zero (never initialized) or
    ///         in the future: the price is not trusted yet.
    error GracePeriodNotOver();

    constructor(address feed_, address sequencerUptimeFeed_) {
        if (feed_ == address(0)) revert ZeroAddress();
        uint8 feedDecimals = AggregatorV3Interface(feed_).decimals();
        if (feedDecimals != 8) revert WrongDecimals(feedDecimals);
        feed = AggregatorV3Interface(feed_);
        sequencerUptimeFeed = AggregatorV3Interface(sequencerUptimeFeed_);
    }

    /// @notice Reverts `SequencerDown` when the uptime feed answers anything
    ///         other than 0, and `GracePeriodNotOver` when the sequencer came
    ///         back within the grace period. Any non-zero answer counts as
    ///         down: the feed only ever answers 0 (up) or 1 (down), so a
    ///         different value means something is wrong with the feed itself.
    ///         A `startedAt` of zero (feed never initialized) or in the
    ///         future is not trusted either — same underflow guard as the
    ///         price-freshness check (see `_currentPrice` in the vault).
    ///         An incomplete round (`answeredInRound < roundId`) reverts
    ///         `IncompleteRound`, like the price feed: the "up" answer
    ///         was not computed in the latest round, so a status change
    ///         may be pending unanswered — trusting it would be
    ///         fail-open in the check whose job is failing closed.
    function _checkSequencer() internal view {
        if (address(sequencerUptimeFeed) == address(0)) return;
        (uint80 roundId, int256 answer, uint256 startedAt,, uint80 answeredInRound) =
            sequencerUptimeFeed.latestRoundData();
        if (answeredInRound < roundId) revert IncompleteRound();
        if (answer != 0) revert SequencerDown();
        uint256 now_ = block.timestamp;
        if (startedAt == 0 || startedAt > now_ || now_ - startedAt <= SEQUENCER_GRACE_PERIOD) {
            revert GracePeriodNotOver();
        }
    }

    function getPrice() external view override returns (uint256 price, uint256 updatedAt) {
        _checkSequencer();
        (uint80 roundId, int256 answer,, uint256 updatedAt_, uint80 answeredInRound) = feed.latestRoundData();
        if (answer <= 0) revert InvalidAnswer();
        if (answeredInRound < roundId) revert IncompleteRound();
        return (uint256(answer), updatedAt_);
    }

    function decimals() external pure override returns (uint8) {
        return 8;
    }

    function isFresh(uint256 maxAgeSeconds) external view override returns (bool) {
        uint256 now_ = block.timestamp;
        if (address(sequencerUptimeFeed) != address(0)) {
            (uint80 seqRoundId, int256 seqAnswer, uint256 startedAt,, uint80 seqAnsweredInRound) =
                sequencerUptimeFeed.latestRoundData();
            // Incomplete sequencer round: not fresh, agreeing with
            // `getPrice` (which reverts `IncompleteRound` on it).
            if (seqAnsweredInRound < seqRoundId) return false;
            if (seqAnswer != 0) return false;
            if (startedAt == 0 || startedAt > now_ || now_ - startedAt <= SEQUENCER_GRACE_PERIOD) {
                return false;
            }
        }
        (uint80 roundId, int256 answer,, uint256 updatedAt_, uint80 answeredInRound) = feed.latestRoundData();
        // A zero/negative answer or an incomplete round is never fresh,
        // however recent the timestamp: `isFresh` must agree with
        // `getPrice`, which reverts on both. A future timestamp is not
        // fresh either: without the check the subtraction would underflow
        // and panic (same case as the vault, see `_currentPrice`).
        if (answer <= 0 || answeredInRound < roundId) return false;
        return updatedAt_ <= now_ && now_ - updatedAt_ <= maxAgeSeconds;
    }
}
