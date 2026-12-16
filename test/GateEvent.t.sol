// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVaultV2.sol";
import "../contracts/adapters/MockLazyPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockUSDC.sol";

/// @notice Gate-evaluation event and public verdict view
///         (RECONCILIATION_GATE §5): every non-reverting evaluation
///         emits GateEvaluated carrying each §2 measured value, and
///         `gateState()` reproduces the verdict — including a failing
///         one — without reverting.
contract GateEventTest is Test {
    struct GateData {
        bool accountingPass;
        bool driftInBand;
        uint256 target;
        uint256 actual;
        int256 signedDrift;
        uint256 leverage;
        int256 pnlReported;
        int256 pnlImplied;
        uint256 tolerance;
        uint256 mark;
        uint256 oracle;
        uint256 divergence;
        uint256 q;
        uint256 pending;
    }

    MockUSDC internal usdc;
    BTCDown internal down;
    MockOracle internal btcOracle;
    MockOracle internal usdcOracle;
    BTCDownVaultV2 internal vault;
    MockLazyPerpAdapter internal adapter;
    address internal alice = address(0xA11CE);
    uint256 internal constant USD = 1e18;
    uint256 internal constant PRICE = 1e8;
    uint256 internal constant USDC6 = 1e6;
    bytes32 internal constant GATE_TOPIC = keccak256(
        "GateEvaluated(uint8,bool,bool,uint256,uint256,int256,uint256,int256,int256,uint256,uint256,uint256,uint256,uint256,uint256)"
    );

    function setUp() public {
        usdc = new MockUSDC();
        down = new BTCDown();
        btcOracle = new MockOracle(90_000 * PRICE);
        usdcOracle = new MockOracle(1 * PRICE);
        vault = new BTCDownVaultV2(
            address(usdc), address(down), address(btcOracle), address(usdcOracle),
            1 hours, 10, 100 * USD, 1000, 100, 10 * USD, 500
        );
        adapter = new MockLazyPerpAdapter(address(vault), 10 * USD, 500);
        adapter.setCollateral(address(usdc));
        adapter.setCollateralOracle(address(usdcOracle));
        adapter.setMarkPrice(90_000 * PRICE);
        vault.setAdapter(address(adapter));
        down.setVault(address(vault));
        usdc.mint(alice, 1_000_000 * USDC6);
        vm.prank(alice);
        usdc.approve(address(vault), type(uint256).max);
    }

    function _refresh() internal {
        btcOracle.setPrice(90_000 * PRICE);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(90_000 * PRICE);
    }

    function _bootstrap() internal {
        vm.prank(alice);
        vault.queueDeposit(90_000 * USDC6);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vault.settleEpoch(0);
    }

    function _gateLogs(Vm.Log[] memory logs)
        internal
        pure
        returns (uint256 count, uint256 firstTrigger, uint256 lastTrigger, bytes memory lastData)
    {
        for (uint256 i = 0; i < logs.length; i++) {
            if (logs[i].topics[0] == GATE_TOPIC) {
                if (count == 0) firstTrigger = uint256(logs[i].topics[1]);
                lastTrigger = uint256(logs[i].topics[1]);
                lastData = logs[i].data;
                count++;
            }
        }
    }

    /// Bootstrap settlement evaluates the gate twice — pricing (§2)
    /// then release (§3) — and the release event carries the measured
    /// values: target = actual = US$ 90,000 (the 10 bp fee stays in the vault),
    /// drift 0, d.leverage 10,000 bps, q = 1, no pending order.
    function testSettleEmitsPricingAndReleaseGateEvents() public {
        vm.prank(alice);
        vault.queueDeposit(90_000 * USDC6);
        vm.warp(block.timestamp + 7 days);
        _refresh();
        vm.recordLogs();
        vault.settleEpoch(0);
        (uint256 count, uint256 first, uint256 last, bytes memory data) = _gateLogs(vm.getRecordedLogs());
        assertEq(count, 2);
        assertEq(first, uint256(BTCDownVaultV2.GateTrigger.BatchPricing));
        assertEq(last, uint256(BTCDownVaultV2.GateTrigger.BatchRelease));
        GateData memory d = abi.decode(data, (GateData));
        assertTrue(d.accountingPass);
        assertTrue(d.driftInBand);
        assertEq(d.target, 90_000 * USD);
        assertEq(d.actual, d.target);
        assertEq(d.signedDrift, 0);
        assertEq(d.leverage, 10_000);
        assertEq(d.tolerance, 9 * USD); // 1 bp of the US$ 90,000 NAV
        assertEq(d.mark, 90_000 * PRICE);
        assertEq(d.oracle, 90_000 * PRICE);
        assertEq(d.divergence, 0);
        assertEq(d.q, 1 * PRICE);
        assertEq(d.pending, 0);
    }

    /// The view reproduces the passing verdict after bootstrap.
    function testGateStatePassing() public {
        _bootstrap();
        BTCDownVaultV2.GateState memory g = vault.gateState();
        assertTrue(g.accountingPass);
        assertTrue(g.driftInBand);
        assertEq(g.signedDriftBps, vault.notionalDriftBps());
        assertEq(g.effectiveLeverageBps, vault.effectiveLeverageBps());
        assertEq(g.pendingOrderId, 0);
        assertEq(g.collateralQ, 1 * PRICE);
    }

    /// A failing verdict is readable without a reverting transaction:
    /// stale oracle and a divergent mark each flip d.accountingPass
    /// with the offending value in place (§5).
    function testGateStateFailingWithoutRevert() public {
        _bootstrap();
        vm.warp(block.timestamp + 2 hours); // oracle + mark go stale
        BTCDownVaultV2.GateState memory g = vault.gateState();
        assertFalse(g.accountingPass);
        _refresh();
        adapter.setMarkPrice(100_000 * PRICE); // +11.1% vs oracle
        g = vault.gateState();
        assertFalse(g.accountingPass);
        assertGt(g.divergenceBps, 100);
        assertEq(g.markPrice, 100_000 * PRICE);
        assertEq(g.oraclePrice, 90_000 * PRICE);
    }

    /// Zero target with an open short reads 10,000 bps signed drift
    /// (§1), in the view and in notionalDriftBps alike — BTC doubling
    /// zeroes the NAV while the 1x short is still open.
    function testZeroTargetOpenShortReadsFullDrift() public {
        _bootstrap();
        btcOracle.setPrice(180_000 * PRICE);
        usdcOracle.setPrice(1 * PRICE);
        adapter.setMarkPrice(180_000 * PRICE);
        assertLe(vault.navUsd(), 0);
        assertGt(adapter.shortNotionalUsd(), 0);
        assertEq(vault.notionalDriftBps(), 10_000);
        BTCDownVaultV2.GateState memory g = vault.gateState();
        assertEq(g.targetNotionalUsd, 0);
        assertEq(g.signedDriftBps, 10_000);
        assertFalse(g.driftInBand);
    }
}
