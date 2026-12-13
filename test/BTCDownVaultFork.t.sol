// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVault.sol";
import "../contracts/ChainlinkOracle.sol";
import "../contracts/adapters/MockPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";

/// @title BTCDownVault fork test (Arbitrum)
/// @notice Runs against a real Arbitrum RPC: real wBTC and the real Chainlink
///         BTC/USD feed. The RPC URL comes from `ARBITRUM_RPC_URL`; without it
///         the test is skipped, so `forge test` still passes offline:
///             ARBITRUM_RPC_URL=https://arb1.arbitrum.io/rpc forge test --match-contract BTCDownVaultForkTest
///         No RPC URL or API key is committed; any public Arbitrum RPC works.
///         The two oracle sources point at the same Chainlink feed here: this
///         first fork test validates the real price path, not the divergence
///         check between independent sources (that stays covered by the mock
///         tests, which use two separately controlled prices). The perp
///         adapter stays the mock: the real GMX adapter is Phase 2
///         (see `docs/ROADMAP.md`). A second fork test below covers the
///         redemption path with real wBTC: it deploys a second vault with
///         controllable mock oracles seeded at the live Chainlink price
///         (the live feed cannot be moved on a fork), drops the price 50%
///         and redeems — the wBTC that moves is the real token in both
///         directions.
contract BTCDownVaultForkTest is Test {
    /// @notice wBTC on Arbitrum One (verified on-chain: symbol "WBTC", 8 decimals).
    address internal constant WBTC = 0x2f2a2543B76A4166549F7aaB2e75Bef0aefC5B0f;
    /// @notice Chainlink BTC/USD feed on Arbitrum One (docs.chain.link;
    ///         verified on-chain: description "BTC / USD", 8 decimals).
    address internal constant CHAINLINK_BTC_USD = 0x6ce185860a4963106506C203335A2910413708e9;
    /// @notice Chainlink L2 Sequencer Uptime Feed on Arbitrum One
    ///         (docs.chain.link/data-feeds/l2-sequencer-feeds; verified
    ///         on-chain: description "L2 Sequencer Uptime Status Feed",
    ///         0 decimals, answer 0 = sequencer up). The oracle reverts
    ///         while the sequencer is down or within the 1-hour grace
    ///         period after it comes back up (see `ChainlinkOracle`).
    address internal constant SEQUENCER_UPTIME_FEED = 0xFdB631F5EE196F0ed6FAa767959853A9F217697D;

    ChainlinkOracle internal oracle;
    ChainlinkOracle internal oracle2;
    MockPerpAdapter internal adapter;
    BTCDown internal down;
    BTCDownVault internal vault;

    address internal user = address(0xBEEF);

    uint256 internal constant ONE_BTC = 1e8;

    function setUp() public {
        string memory rpcUrl = vm.envOr("ARBITRUM_RPC_URL", string(""));
        if (bytes(rpcUrl).length == 0) vm.skip(true);
        vm.createSelectFork(rpcUrl);

        oracle = new ChainlinkOracle(CHAINLINK_BTC_USD, SEQUENCER_UPTIME_FEED);
        oracle2 = new ChainlinkOracle(CHAINLINK_BTC_USD, SEQUENCER_UPTIME_FEED);
        down = new BTCDown();
        // The adapter needs the vault's address, which does not exist yet:
        // same predicted-address pattern as the mock test setUp.
        address predictedVault = vm.computeCreateAddress(address(this), vm.getNonce(address(this)) + 1);
        adapter = new MockPerpAdapter(predictedVault, WBTC);
        (uint256 price,) = oracle.getPrice();
        vault = new BTCDownVault(WBTC, address(down), address(oracle), address(oracle2), address(adapter), price);
        assertEq(address(vault), predictedVault, "predicted vault address diverged");
        down.setVault(address(vault));
        vault.setFees(0, 0); // fees zeroed so the reference-example numbers match exactly

        // The mock is the short's counterparty: it needs to hold wBTC to pay the
        // short's profit to the vault on settlement (`settlePnl`). Without this
        // fund, redemption after a BTC drop would revert (the vault would have
        // only 1 BTC to pay 3 BTC). On a real perp, the platform's liquidity
        // plays this role. `deal` sets the balance of the real wBTC token
        // on the fork.
        deal(WBTC, address(adapter), 10 * ONE_BTC);
        deal(WBTC, user, 10 * ONE_BTC);
        vm.startPrank(user);
        IERC20(WBTC).approve(address(vault), type(uint256).max);
        vm.stopPrank();
    }

    /// @notice Deposit 1 real wBTC at the real Chainlink price: the minted
    ///         DOWN must match the NAV formula exactly (fees zeroed in setUp).
    ///         The price is read live from the feed, never hardcoded.
    function testDepositoComWbtcRealEPrecoChainlink() public {
        (uint256 price,) = oracle.getPrice();
        assertGt(price, 0, "Chainlink price must be positive");
        assertEq(vault.currentPrice(), price, "vault price must be the Chainlink price");

        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);

        // First deposit: DOWN starts at US$ 100, so 1 BTC mints price/100 DOWN.
        // price has 8 decimals, DOWN has 18: minted = price * 1e8.
        uint256 expectedMinted = price * 1e8;
        assertEq(minted, expectedMinted, "minted DOWN must match the NAV formula at the real price");
        assertEq(down.balanceOf(user), expectedMinted);
        // NAV = 1 BTC * price, in 18 decimals: 1e8 * price * 1e10 / 1e8 = price * 1e10.
        assertEq(vault.currentNavUsd(), price * 1e10, "NAV must be 1 BTC at the real price");
        assertEq(vault.downPriceUsd(), 100e18, "DOWN starts at US$ 100");
        assertEq(adapter.shortNotionalUsd(), 2 * price * 1e10, "short must be 2x the NAV");
    }

    /// @notice Redemption after a 50% drop with real wBTC: deposit 1 real
    ///         wBTC, halve the price, redeem all DOWN — the user must get
    ///         3 BTC back (NAV 2*P0 - P = 1.5*P0, at P = P0/2).
    /// @dev The live Chainlink price cannot move on a fork, so this test
    ///         deploys a second vault with two controllable mock oracles
    ///         seeded at the live price (read from the feed, never
    ///         hardcoded). Everything that moves value is the real wBTC
    ///         token: the deposit, the short's profit paid by the mock
    ///         adapter, and the redemption payout. The first fork test
    ///         above covers the real-price deposit path; the mock tests
    ///         cover the same redemption math with MockWBTC.
    ///         Tolerances (not exact equality): halving an odd live price
    ///         rounds down (`price / 2`), which shifts the NAV by at most
    ///         5e9 (US$ 5e-9, 18 decimals) and the payout by at most 2
    ///         wBTC units (1 unit = 0.00000001 BTC).
    function testResgateAposQueda50PorCentoComWbtcReal() public {
        (uint256 price,) = oracle.getPrice();
        assertGt(price, 0, "Chainlink price must be positive");

        // Second vault: mock oracles (controllable price) + real wBTC.
        // Same predicted-address pattern as setUp: down2 is deployed
        // first, then the adapter, then the vault.
        BTCDown down2 = new BTCDown();
        MockOracle mockOracle = new MockOracle(price);
        MockOracle mockOracle2 = new MockOracle(price);
        address predictedVault2 = vm.computeCreateAddress(address(this), vm.getNonce(address(this)) + 1);
        MockPerpAdapter adapter2 = new MockPerpAdapter(predictedVault2, WBTC);
        BTCDownVault vault2 =
            new BTCDownVault(WBTC, address(down2), address(mockOracle), address(mockOracle2), address(adapter2), price);
        assertEq(address(vault2), predictedVault2, "predicted vault address diverged");
        down2.setVault(address(vault2));
        vault2.setFees(0, 0); // fees zeroed so the reference-example numbers match exactly

        // The mock adapter is the short's counterparty: it needs wBTC to
        // pay the short's profit to the vault on settlement (see setUp).
        deal(WBTC, address(adapter2), 10 * ONE_BTC);
        vm.prank(user);
        IERC20(WBTC).approve(address(vault2), type(uint256).max);

        vm.prank(user);
        uint256 minted = vault2.deposit(ONE_BTC);
        assertEq(minted, price * 1e8, "minted DOWN must match the NAV formula at the live price");
        assertEq(IERC20(WBTC).balanceOf(user), 9 * ONE_BTC, "user paid 1 real wBTC");

        // BTC halves: NAV 2*P0 - P0/2 = 1.5*P0, DOWN US$ 100 -> US$ 150.
        mockOracle.setPrice(price / 2);
        mockOracle2.setPrice(price / 2);
        assertApproxEqAbs(
            vault2.currentNavUsd(), (3 * price * 1e10) / 2, 1e10, "NAV must be 1.5x the deposit value after a 50% drop"
        );
        assertApproxEqAbs(vault2.downPriceUsd(), 150e18, 1e9, "DOWN must be US$ 150 after a 50% drop");

        vm.prank(user);
        uint256 out = vault2.redeem(minted);
        assertApproxEqAbs(out, 3 * ONE_BTC, 2, "redemption after a 50% drop = 135,000/45,000 = 3 BTC");
        assertEq(down2.balanceOf(user), 0, "all DOWN burned");
        assertEq(IERC20(WBTC).balanceOf(user), 9 * ONE_BTC + out, "user gets the redeemed wBTC back");
        assertApproxEqAbs(IERC20(WBTC).balanceOf(address(vault2)), 0, 2, "vault keeps no wBTC after a full redemption");
    }
}
