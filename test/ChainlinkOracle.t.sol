// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/ChainlinkOracle.sol";

/// @notice Controllable Chainlink price feed (8 decimals) for tests.
contract MockPriceFeed is AggregatorV3Interface {
    int256 internal _answer;
    uint256 internal _updatedAt;
    uint8 internal _decimals = 8;
    uint80 internal _roundId;
    uint80 internal _answeredInRound;

    function setPrice(int256 answer_, uint256 updatedAt_) external {
        _answer = answer_;
        _updatedAt = updatedAt_;
    }

    function setRound(uint80 roundId_, uint80 answeredInRound_) external {
        _roundId = roundId_;
        _answeredInRound = answeredInRound_;
    }

    function setDecimals(uint8 decimals_) external {
        _decimals = decimals_;
    }

    function decimals() external view returns (uint8) {
        return _decimals;
    }

    function description() external pure returns (string memory) {
        return "BTC / USD";
    }

    function version() external pure returns (uint256) {
        return 1;
    }

    function latestRoundData() external view returns (uint80, int256, uint256, uint256, uint80) {
        return (_roundId, _answer, _updatedAt, _updatedAt, _answeredInRound);
    }
}

/// @notice Controllable L2 Sequencer Uptime Feed for tests: answer 0 =
///         sequencer up, 1 = down; `startedAt` = when the status began.
contract MockSequencerFeed is AggregatorV3Interface {
    int256 internal _answer;
    uint256 internal _startedAt;
    uint80 internal _roundId;
    uint80 internal _answeredInRound;

    function setStatus(int256 answer_, uint256 startedAt_) external {
        _answer = answer_;
        _startedAt = startedAt_;
    }

    function setRound(uint80 roundId_, uint80 answeredInRound_) external {
        _roundId = roundId_;
        _answeredInRound = answeredInRound_;
    }

    function decimals() external pure returns (uint8) {
        return 0;
    }

    function description() external pure returns (string memory) {
        return "L2 Sequencer Uptime Status Feed";
    }

    function version() external pure returns (uint256) {
        return 1;
    }

    function latestRoundData() external view returns (uint80, int256, uint256, uint256, uint80) {
        return (_roundId, _answer, _startedAt, _startedAt, _answeredInRound);
    }
}

/// @title ChainlinkOracle tests — L2 Sequencer Uptime Feed check
/// @notice The sequencer check is fail-closed: while the sequencer is down,
///         or within the 1-hour grace period after it comes back up,
///         `getPrice()` reverts and `isFresh()` returns false. The boundary
///         follows Chainlink's official example: `now - startedAt <= 3600`
///         still reverts, 3601 seconds after the restart is accepted.
contract ChainlinkOracleTest is Test {
    MockPriceFeed internal feed;
    MockSequencerFeed internal sequencer;
    ChainlinkOracle internal oracle;
    ChainlinkOracle internal oracleNoSequencer;

    uint256 internal constant NOW = 1_800_000_000;
    uint256 internal constant PRICE = 90_000 * 1e8;

    function setUp() public {
        vm.warp(NOW);
        feed = new MockPriceFeed();
        feed.setPrice(int256(PRICE), NOW);
        sequencer = new MockSequencerFeed();
        // Sequencer up since long ago: grace period passed.
        sequencer.setStatus(0, NOW - 86_400);
        oracle = new ChainlinkOracle(address(feed), address(sequencer));
        oracleNoSequencer = new ChainlinkOracle(address(feed), address(0));
    }

    function testConstrutorComFeedZeroReverte() public {
        vm.expectRevert(ChainlinkOracle.ZeroAddress.selector);
        new ChainlinkOracle(address(0), address(0));
    }

    /// @notice The vault's math assumes an 8-decimal feed: a feed with
    ///         different decimals is rejected in the constructor instead
    ///         of silently mispricing every deposit and redemption.
    function testConstrutorComFeedDe18DecimaisReverte() public {
        feed.setDecimals(18);
        vm.expectRevert(abi.encodeWithSelector(ChainlinkOracle.WrongDecimals.selector, uint8(18)));
        new ChainlinkOracle(address(feed), address(0));
    }

    /// @notice `decimals()` is the only function of the oracle the vault
    ///         never calls — it is a pure constant, not a read — so it had
    ///         no test pinning it. It must stay 8: the constructor rejects
    ///         any feed with different decimals, and the vault's math (and
    ///         `IOracle`) assumes 8. Without this test, changing the
    ///         constant would silently break that assumption everywhere.
    function testDecimalsRetorna8() public view {
        assertEq(oracle.decimals(), 8);
        assertEq(oracleNoSequencer.decimals(), 8);
        assertEq(oracle.decimals(), feed.decimals());
    }

    /// @notice A zero or negative answer must never be cast to a huge
    ///         uint256 and reach the vault as a price: `getPrice` reverts
    ///         `InvalidAnswer` instead (the vault would reject a zero price
    ///         too, but a negative one must not arrive as 2**256 - 1).
    function testRespostaZeroOuNegativaReverte() public {
        feed.setPrice(0, NOW);
        vm.expectRevert(ChainlinkOracle.InvalidAnswer.selector);
        oracle.getPrice();
        feed.setPrice(-1, NOW);
        vm.expectRevert(ChainlinkOracle.InvalidAnswer.selector);
        oracle.getPrice();
    }

    /// @notice An incomplete round (`answeredInRound < roundId`) means the
    ///         answer was not computed in the latest round — Chainlink's
    ///         own consumption guidance is to reject it. Before this check
    ///         `getPrice` returned such an answer as if it were final and
    ///         `isFresh` called it fresh (and also called a zero/negative
    ///         answer fresh, since it only looked at the timestamp).
    function testRodadaIncompletaReverteEIsFreshFalso() public {
        feed.setRound(10, 9);
        vm.expectRevert(ChainlinkOracle.IncompleteRound.selector);
        oracle.getPrice();
        assertFalse(oracle.isFresh(3600));
        // Complete round again: accepted; invalid answer is never fresh.
        feed.setRound(10, 10);
        (uint256 price,) = oracle.getPrice();
        assertEq(price, PRICE);
        feed.setPrice(0, NOW);
        assertFalse(oracle.isFresh(3600));
    }

    /// @notice Without a sequencer feed (e.g. Ethereum L1) no check runs.
    function testSemFeedDeSequencerFunciona() public view {
        (uint256 price, uint256 updatedAt) = oracleNoSequencer.getPrice();
        assertEq(price, PRICE);
        assertEq(updatedAt, NOW);
        assertTrue(oracleNoSequencer.isFresh(3600));
    }

    /// @notice Sequencer up for a day: price reads normally.
    function testSequencerUpComGracePassadaFunciona() public view {
        (uint256 price,) = oracle.getPrice();
        assertEq(price, PRICE);
        assertTrue(oracle.isFresh(3600));
    }

    /// @notice Sequencer down (answer 1): price reverts, freshness is false.
    function testSequencerDownReverte() public {
        sequencer.setStatus(1, NOW);
        vm.expectRevert(ChainlinkOracle.SequencerDown.selector);
        oracle.getPrice();
        assertFalse(oracle.isFresh(3600));
    }

    /// @notice Sequencer just came back (100 s ago): still inside the grace period.
    function testSequencerRecemVoltouReverteGracePeriod() public {
        sequencer.setStatus(0, NOW - 100);
        vm.expectRevert(ChainlinkOracle.GracePeriodNotOver.selector);
        oracle.getPrice();
        assertFalse(oracle.isFresh(3600));
    }

    /// @notice Exactly 3600 s after the restart: the grace period is not over
    ///         yet (the check is `now - startedAt <= 3600`, Chainlink's example).
    function testGracePeriodExatamente3600Reverte() public {
        sequencer.setStatus(0, NOW - 3600);
        vm.expectRevert(ChainlinkOracle.GracePeriodNotOver.selector);
        oracle.getPrice();
        assertFalse(oracle.isFresh(3600));
    }

    /// @notice 3601 s after the restart: the grace period has passed.
    function testGracePeriod3601Aceita() public {
        sequencer.setStatus(0, NOW - 3601);
        (uint256 price,) = oracle.getPrice();
        assertEq(price, PRICE);
        assertTrue(oracle.isFresh(3600));
    }

    /// @notice `startedAt` in the future is not trusted — and must not panic
    ///         with an underflow (same class of bug as the vault's freshness
    ///         check, fixed 2026-12-07).
    function testStartedAtFuturoReverte() public {
        sequencer.setStatus(0, NOW + 100);
        vm.expectRevert(ChainlinkOracle.GracePeriodNotOver.selector);
        oracle.getPrice();
        assertFalse(oracle.isFresh(3600));
    }

    /// @notice `startedAt` zero means the uptime feed never initialized:
    ///         fail closed instead of trusting an unknown restart time.
    function testStartedAtZeroReverte() public {
        sequencer.setStatus(0, 0);
        vm.expectRevert(ChainlinkOracle.GracePeriodNotOver.selector);
        oracle.getPrice();
        assertFalse(oracle.isFresh(3600));
    }

    /// @notice An incomplete round on the SEQUENCER feed is not trusted
    ///         either: the "up" answer (with an old `startedAt`, grace
    ///         long passed) was not computed in the latest round, so a
    ///         status change may be pending unanswered. Before this check
    ///         the sequencer path ignored `roundId`/`answeredInRound`
    ///         entirely — the price path rejected incomplete rounds, the
    ///         sequencer path trusted them (fail-open in the one check
    ///         whose whole job is failing closed during an outage).
    function testSequencerRodadaIncompletaReverteEIsFreshFalso() public {
        sequencer.setRound(10, 9);
        vm.expectRevert(ChainlinkOracle.IncompleteRound.selector);
        oracle.getPrice();
        assertFalse(oracle.isFresh(3600));
        // Complete round again: accepted.
        sequencer.setRound(10, 10);
        (uint256 price,) = oracle.getPrice();
        assertEq(price, PRICE);
        assertTrue(oracle.isFresh(3600));
    }

    /// @notice The feed only ever answers 0 (up) or 1 (down): any other
    ///         value means the feed itself is broken — treat it as down.
    function testRespostaDiferenteDeZeroEUmReverte() public {
        sequencer.setStatus(2, NOW - 86_400);
        vm.expectRevert(ChainlinkOracle.SequencerDown.selector);
        oracle.getPrice();
        assertFalse(oracle.isFresh(3600));
    }
}
