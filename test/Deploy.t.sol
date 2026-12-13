// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVault.sol";
import "../contracts/adapters/MockPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockWBTC.sol";
import "../script/Deploy.s.sol";

/// @title Deploy script tests (Foundry)
/// @notice The deploy script was the only production path without a test:
///         a wrong nonce offset in the vault-address prediction, or a wrong
///         wiring order, would only surface at deploy time — the script
///         would revert "vault address diverged" on a real network, or
///         worse, deploy a miswired vault. These tests run `Deploy.run()`
///         for real and assert the deployed wiring end to end, including a
///         first deposit through the deployed vault.
///         The script reads the broadcaster nonce from `tx.origin`, so the
///         test calls `run()` directly (no prank/broadcast wrapper: `run()`
///         calls `vm.startBroadcast()` itself, which is incompatible with
///         an active prank or broadcast).
///         All three scenarios live in ONE test function on purpose: the
///         script reads its config from process env vars (`vm.setEnv`) and
///         deploys from the shared default broadcaster account, and forge
///         runs test functions in parallel — separate test functions would
///         race on both the env vars and the broadcaster nonce. Inside one
///         function the scenarios run sequentially and each one reads the
///         broadcaster nonce fresh (see `_runDeploy`).
///         Run with: forge test --match-contract DeployTest
contract DeployTest is Test {
    MockWBTC internal wbtc;
    MockOracle internal oracle;
    MockOracle internal oracle2;

    /// @notice Default broadcaster of `vm.startBroadcast()` with no argument
    ///         (private key 0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f3ff80).
    ///         It is also `tx.origin` in tests, which is what the script
    ///         predicts the vault address from.
    address internal constant BROADCASTER = 0x1804c8AB1F12E6bbf3894d4083f33e07309d1f38;

    address internal user = address(0xBEEF);
    address internal keeperAddr = address(0xCAFE);

    uint256 internal constant PRICE_90K = 90_000 * 1e8;
    uint256 internal constant PRICE_50K = 50_000 * 1e8;
    uint256 internal constant ONE_BTC = 1e8;

    function setUp() public {
        wbtc = new MockWBTC();
        oracle = new MockOracle(PRICE_90K);
        oracle2 = new MockOracle(PRICE_90K);
    }

    /// @notice Set every env var the script reads, so no scenario depends
    ///         on another scenario's env. `keeper_` / `maxDepositUsd` /
    ///         `navCapUsd` / `initialPrice` / `perpAdapter` are the raw
    ///         env strings the script parses.
    function _setEnv(
        address keeper_,
        string memory maxDepositUsd,
        string memory navCapUsd,
        string memory initialPrice,
        address perpAdapter
    ) internal {
        vm.setEnv("WBTC", vm.toString(address(wbtc)));
        vm.setEnv("ORACLE", vm.toString(address(oracle)));
        vm.setEnv("ORACLE_SECONDARY", vm.toString(address(oracle2)));
        vm.setEnv("KEEPER", vm.toString(keeper_));
        vm.setEnv("MAX_DEPOSIT_USD", maxDepositUsd);
        vm.setEnv("NAV_CAP_USD", navCapUsd);
        vm.setEnv("INITIAL_PRICE", initialPrice);
        vm.setEnv("PERP_ADAPTER", vm.toString(perpAdapter));
    }

    /// @notice Run the script and return the addresses the script itself
    ///         predicts: DOWN at nonce N, mock at N+1, vault at N+2 (no
    ///         external adapter). The nonce is read fresh on every call, so
    ///         several deploys in one test work.
    function _runDeploy() internal returns (address downAddr, address mockAddr, address vaultAddr) {
        uint256 nonce = vm.getNonce(BROADCASTER);
        downAddr = vm.computeCreateAddress(BROADCASTER, nonce);
        mockAddr = vm.computeCreateAddress(BROADCASTER, nonce + 1);
        vaultAddr = vm.computeCreateAddress(BROADCASTER, nonce + 2);
        Deploy deploy = new Deploy();
        deploy.run();
    }

    /// @notice The three deploy scenarios, sequential in one test (see the
    ///         contract NatSpec for why they cannot be separate tests).
    function testDeployScript() public {
        _cenarioPadraoSemKeeperSemLimites();
        _cenarioComKeeperLimitesEPrecoInicial();
        _cenarioComAdapterExterno();
    }

    /// @notice Default deploy: no keeper, no limits, initial price US$ 90k.
    ///         Asserts the whole wiring and a first deposit through it:
    ///         1 BTC mints 900 DOWN gross, minus the default 0.10% mint fee
    ///         = 899.1 DOWN, and the short is opened at 2x the NAV. The DOWN
    ///         price after the deposit is NOT US$ 100: the 0.9 DOWN of fee
    ///         are not minted but their wBTC stays in the vault, so the NAV
    ///         (US$ 90,000) is spread over 899.1 DOWN = US$ 100.1001...
    ///         (the fee accrues to the holders, as in the vault tests).
    function _cenarioPadraoSemKeeperSemLimites() internal {
        _setEnv(address(0), "0", "0", "9000000000000", address(0));
        (address downAddr, address mockAddr, address vaultAddr) = _runDeploy();

        BTCDown down = BTCDown(downAddr);
        BTCDownVault vault = BTCDownVault(vaultAddr);
        MockPerpAdapter mock = MockPerpAdapter(mockAddr);

        assertEq(down.vault(), vaultAddr, "DOWN must point at the deployed vault");
        assertEq(address(vault.wbtc()), address(wbtc), "vault wBTC");
        assertEq(address(vault.down()), downAddr, "vault DOWN");
        assertEq(address(vault.oracle()), address(oracle), "vault primary oracle");
        assertEq(address(vault.secondaryOracle()), address(oracle2), "vault secondary oracle");
        assertEq(address(vault.perpAdapter()), mockAddr, "vault adapter");
        assertEq(mock.vault(), vaultAddr, "mock must point at the deployed vault");
        assertEq(vault.referencePrice(), PRICE_90K, "reference price");
        assertEq(vault.keeper(), address(0), "no keeper by default");
        assertEq(vault.maxDepositUsd(), 0, "no deposit limit by default");
        assertEq(vault.navCapUsd(), 0, "no NAV cap by default");
        assertEq(vault.owner(), BROADCASTER, "deployer owns the vault");
        assertEq(down.owner(), BROADCASTER, "deployer owns DOWN");

        // End to end through the deployed wiring: the mock is the short's
        // counterparty and needs wBTC to pay the short's profit.
        wbtc.mint(mockAddr, 10 * ONE_BTC);
        wbtc.mint(user, ONE_BTC);
        vm.prank(user);
        wbtc.approve(vaultAddr, type(uint256).max);
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 899.1 ether, "1 BTC at US$ 90k mints 899.1 DOWN after the 0.10% fee");
        assertEq(down.balanceOf(user), 899.1 ether, "user DOWN balance");
        assertEq(
            vault.downPriceUsd(),
            100100100100100100100,
            "DOWN US$ 100.1001...: the 0.10% fee stays in the vault and accrues to holders"
        );
        assertEq(mock.shortNotionalUsd(), 180_000 ether, "short opened at 2x the US$ 90k NAV");
    }

    /// @notice Deploy with keeper, exposure limits and a custom initial
    ///         price: the optional admin wiring must land on the vault.
    function _cenarioComKeeperLimitesEPrecoInicial() internal {
        _setEnv(keeperAddr, "1000", "100000", "5000000000000", address(0));
        (,, address vaultAddr) = _runDeploy();

        BTCDownVault vault = BTCDownVault(vaultAddr);
        assertEq(vault.keeper(), keeperAddr, "keeper");
        assertEq(vault.maxDepositUsd(), 1000 ether, "max deposit US$ 1,000");
        assertEq(vault.navCapUsd(), 100_000 ether, "NAV cap US$ 100,000");
        assertEq(vault.referencePrice(), PRICE_50K, "custom initial price US$ 50k");
    }

    /// @notice Deploy with an already deployed adapter: the script must use
    ///         it (vault at nonce N+1, no mock deployed) instead of
    ///         deploying its own mock.
    function _cenarioComAdapterExterno() internal {
        uint256 nonce = vm.getNonce(BROADCASTER);
        address predictedVault = vm.computeCreateAddress(BROADCASTER, nonce + 1);
        MockPerpAdapter externalAdapter = new MockPerpAdapter(predictedVault, address(wbtc));

        _setEnv(address(0), "0", "0", "9000000000000", address(externalAdapter));
        // With an external adapter the vault is at nonce N+1, not N+2.
        address downAddr = vm.computeCreateAddress(BROADCASTER, nonce);
        Deploy deploy = new Deploy();
        deploy.run();

        BTCDownVault vault = BTCDownVault(predictedVault);
        assertEq(address(vault.perpAdapter()), address(externalAdapter), "vault must use the external adapter");
        assertEq(BTCDown(downAddr).vault(), predictedVault, "DOWN must point at the deployed vault");
        assertEq(vault.referencePrice(), PRICE_90K, "reference price");
    }
}
