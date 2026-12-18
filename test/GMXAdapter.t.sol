// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/adapters/GMXAdapter.sol";

/// @title GMXAdapter stub tests (Foundry)
/// @notice The GMXAdapter is a legacy Phase 1 stub (superseded;
///         the adopted V2 design uses ILazyPerpAdapter): every function reverts
///         `NotImplemented`, so a vault wired to it by mistake fails loudly
///         instead of silently misbehaving. These tests pin that fail-closed
///         behaviour — if a future edit makes any stub function return a
///         value instead of reverting, the matching test fails.
///         Run with: forge test
contract GMXAdapterTest is Test {
    GMXAdapter internal adapter;

    address internal vaultAddr = address(0xBEEF);

    function setUp() public {
        adapter = new GMXAdapter(vaultAddr);
    }

    function testConstrutorComEnderecoZeroReverte() public {
        vm.expectRevert(GMXAdapter.ZeroAddress.selector);
        new GMXAdapter(address(0));
    }

    function testConstrutorGuardaVault() public view {
        assertEq(adapter.vault(), vaultAddr);
    }

    function testAdjustShortReverteNaoImplementado() public {
        vm.expectRevert(GMXAdapter.NotImplemented.selector);
        adapter.adjustShort(2 * 90_000 * 1e18, 90_000 * 1e8);
    }

    function testCloseAllReverteNaoImplementado() public {
        vm.expectRevert(GMXAdapter.NotImplemented.selector);
        adapter.closeAll(90_000 * 1e8);
    }

    function testShortNotionalUsdReverteNaoImplementado() public {
        vm.expectRevert(GMXAdapter.NotImplemented.selector);
        adapter.shortNotionalUsd();
    }

    function testEntryPriceReverteNaoImplementado() public {
        vm.expectRevert(GMXAdapter.NotImplemented.selector);
        adapter.entryPrice();
    }

    function testUnrealizedPnlUsdReverteNaoImplementado() public {
        vm.expectRevert(GMXAdapter.NotImplemented.selector);
        adapter.unrealizedPnlUsd(90_000 * 1e8);
    }

    function testPendingFundingUsdReverteNaoImplementado() public {
        vm.expectRevert(GMXAdapter.NotImplemented.selector);
        adapter.pendingFundingUsd();
    }

    function testSettlePnlReverteNaoImplementado() public {
        vm.expectRevert(GMXAdapter.NotImplemented.selector);
        adapter.settlePnl(90_000 * 1e8);
    }

    function testSettleFundingReverteNaoImplementado() public {
        vm.expectRevert(GMXAdapter.NotImplemented.selector);
        adapter.settleFunding(90_000 * 1e8);
    }
}
