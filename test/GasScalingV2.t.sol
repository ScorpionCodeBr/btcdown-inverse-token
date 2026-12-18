// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @title Gas scaling tests (docs/GAS_AND_LIMITS.md)
/// @notice Response cost is quality: these tests pin that the weekly
///         batch and a claim do not get more expensive when third
///         parties pile into the same epoch, and that a long backlog
///         of unsettled epochs is a count of bounded transactions,
///         never one unbounded transaction. The vault aggregates an
///         epoch into two totals at queue time and contains no loop
///         over users, claims or epochs; these tests measure that
///         claim instead of trusting it. Gas here is `gasleft()`
///         around the call inside a test (execution only, no 21,000
///         intrinsic cost, mock adapter/oracles/tokens), so the
///         comparison across sizes is the evidence, not a quote for
///         any real chain or venue.
contract GasScalingV2Test is Test {
    uint256 internal constant USD = 1e18;
    uint256 internal constant PRICE = 1e8;
    uint256 internal constant USDC6 = 1e6;

    struct Fixture {
        MockUSDC usdc;
        BTCDown down;
        MockOracle btcOracle;
        MockOracle usdcOracle;
        BTCDownVaultV2 vault;
        MockLazyPerpAdapter adapter;
    }

    function _deploy() internal returns (Fixture memory f) {
        f.usdc = new MockUSDC();
        f.down = new BTCDown();
        f.btcOracle = new MockOracle(90_000 * PRICE);
        f.usdcOracle = new MockOracle(1 * PRICE);
        f.vault = new BTCDownVaultV2(
            address(f.usdc),
            address(f.down),
            address(f.btcOracle),
            address(f.usdcOracle),
            1 hours,
            10, // feeBps at the adopted band top, so the fee path runs
            100 * USD,
            1000,
            100,
            10 * USD,
            500
        );
        f.adapter = new MockLazyPerpAdapter(address(f.vault), 10 * USD, 500);
        f.adapter.setCollateral(address(f.usdc));
        f.adapter.setCollateralOracle(address(f.usdcOracle));
        f.adapter.setMarkPrice(90_000 * PRICE);
        f.vault.setAdapter(address(f.adapter));
        f.down.setVault(address(f.vault));
    }

    function _refresh(Fixture memory f) internal {
        f.btcOracle.setPrice(90_000 * PRICE);
        f.usdcOracle.setPrice(1 * PRICE);
        f.adapter.setMarkPrice(90_000 * PRICE);
    }

    /// @dev One epoch, the same US$ 90,000 total split over `n`
    ///      depositors, settled and claimed by the first depositor.
    ///      Returns the execution gas of the settlement and the claim.
    function _settleAndClaimGas(uint256 n) internal returns (uint256 settleGas, uint256 claimGas) {
        Fixture memory f = _deploy();
        uint256 each = (90_000 * USDC6) / n;
        assertEq(each * n, 90_000 * USDC6, "total must be identical at every size");
        for (uint256 i = 0; i < n; i++) {
            address user = address(uint160(0x100000 + i));
            f.usdc.mint(user, each);
            vm.startPrank(user);
            f.usdc.approve(address(f.vault), each);
            f.vault.queueDeposit(each);
            vm.stopPrank();
        }
        vm.warp(block.timestamp + 7 days);
        _refresh(f);
        uint256 before = gasleft();
        f.vault.settleEpoch(0);
        settleGas = before - gasleft();
        vm.prank(address(uint160(0x100000)));
        before = gasleft();
        f.vault.claim(0);
        claimGas = before - gasleft();
        assertEq(f.vault.nextEpochToSettle(), 1);
    }

    /// Settlement reads the epoch's two aggregate totals, never the
    /// per-user mappings, so 200 depositors (or 200 dust sybils) cost
    /// the crank the same as 1, and one user's claim cannot be made
    /// more expensive by the others. Equality is exact, not a
    /// tolerance: the same total takes the same code path over the
    /// same storage shape, so any per-user term a future change
    /// introduces fails this test at once.
    function testGasDoLoteEDoClaimIndependenteDoNumeroDeDepositantes() public {
        (uint256 settle1, uint256 claim1) = _settleAndClaimGas(1);
        (uint256 settle25, uint256 claim25) = _settleAndClaimGas(25);
        (uint256 settle200, uint256 claim200) = _settleAndClaimGas(200);
        emit log_named_uint("settle gas, 1 depositor", settle1);
        emit log_named_uint("settle gas, 25 depositors", settle25);
        emit log_named_uint("settle gas, 200 depositors", settle200);
        emit log_named_uint("claim gas, 1 depositor", claim1);
        emit log_named_uint("claim gas, 25 depositors", claim25);
        emit log_named_uint("claim gas, 200 depositors", claim200);
        assertEq(settle25, settle1);
        assertEq(settle200, settle1);
        assertEq(claim25, claim1);
        assertEq(claim200, claim1);
    }

    /// Epochs settle strictly in order, one transaction each, and no
    /// function settles a backlog in a loop. A year with no crank is
    /// therefore 52 bounded transactions — measured here epoch by
    /// epoch — not one transaction that grows past the block gas
    /// limit and bricks the vault. The honest cost of the backlog is
    /// liveness (someone must send those transactions before the
    /// current epoch can settle), never an unbounded call.
    function testUmAnoDeEpocasAtrasadasSaoTransacoesLimitadas() public {
        Fixture memory f = _deploy();
        address alice = address(0xA11CE);
        f.usdc.mint(alice, 90_000 * USDC6);
        vm.startPrank(alice);
        f.usdc.approve(address(f.vault), 90_000 * USDC6);
        f.vault.queueDeposit(90_000 * USDC6);
        vm.stopPrank();
        vm.warp(block.timestamp + 7 days);
        _refresh(f);
        f.vault.settleEpoch(0);

        // Nobody cranks for a year. Price is refreshed once at the end:
        // every late epoch prices at its actual snapshot, in order.
        vm.warp(block.timestamp + 52 * 7 days);
        _refresh(f);
        uint256 worst;
        uint256 total;
        for (uint256 epoch = 1; epoch <= 52; epoch++) {
            uint256 before = gasleft();
            f.vault.settleEpoch(epoch);
            uint256 used = before - gasleft();
            total += used;
            if (used > worst) worst = used;
            // Well under one million gas per epoch with the mock
            // adapter, however late the epoch is.
            assertLt(used, 1_000_000);
        }
        emit log_named_uint("worst late-epoch settle gas", worst);
        emit log_named_uint("total gas, 52 late epochs", total);
        assertEq(f.vault.nextEpochToSettle(), 53);
        // The backlog cleared: the live epoch is reachable again.
        assertEq(f.vault.currentEpoch(), 53);
    }
}
