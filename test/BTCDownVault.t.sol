// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVault.sol";
import "../contracts/adapters/MockPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockWBTC.sol";

/// @title BTCDownVault tests (Foundry)
/// @notice Initial price: BTC at US$ 90,000 (90_000 * 1e8). wBTC with 8 decimals:
///         1 BTC = 1e8. DOWN with 18 decimals. Fees zeroed in the default setup
///         so the reference example values match exactly;
///         a separate test covers the 10 bps fee (0.10%).
///         Run with: forge test
contract BTCDownVaultTest is Test {
    MockWBTC internal wbtc;
    MockOracle internal oracle;
    MockOracle internal oracle2;
    MockPerpAdapter internal adapter;
    BTCDown internal down;
    BTCDownVault internal vault;

    address internal user = address(0xBEEF);

    uint256 internal constant PRICE_90K = 90_000 * 1e8;
    uint256 internal constant PRICE_45K = 45_000 * 1e8;
    uint256 internal constant PRICE_135K = 135_000 * 1e8;
    uint256 internal constant ONE_BTC = 1e8;

    function setUp() public {
        wbtc = new MockWBTC();
        oracle = new MockOracle(PRICE_90K);
        oracle2 = new MockOracle(PRICE_90K);
        down = new BTCDown();
        // The adapter needs the vault's address, which does not exist yet.
        // At this point wBTC, the primary oracle, the secondary
        // oracle and DOWN have already been deployed (4 deploys), so the next nonce is the
        // adapter's and the following one is the vault's: the vault's predicted address =
        // current nonce + 1.
        address predictedVault = vm.computeCreateAddress(address(this), vm.getNonce(address(this)) + 1);
        adapter = new MockPerpAdapter(predictedVault, address(wbtc));
        vault = new BTCDownVault(address(wbtc), address(down), address(oracle), address(oracle2), address(adapter), PRICE_90K);
        assertEq(address(vault), predictedVault, "predicted vault address diverged");
        down.setVault(address(vault));
        vault.setFees(0, 0); // fees zeroed in the default setup

        // The mock is the short's counterparty: it needs to hold wBTC to pay the
        // short's profit to the vault on settlement (`settlePnl`). Without this fund,
        // redemption after a BTC drop would revert (the vault would have only 1 BTC to
        // pay 3 BTC). On a real perp, the platform's liquidity plays this role.
        wbtc.mint(address(adapter), 10 * ONE_BTC);

        wbtc.mint(user, 10 * ONE_BTC);
        vm.startPrank(user);
        wbtc.approve(address(vault), type(uint256).max);
        vm.stopPrank();
    }

    function _depositOneBtc() internal returns (uint256 minted) {
        vm.prank(user);
        minted = vault.deposit(ONE_BTC);
    }

    /// @notice Move both price sources together. The vault requires
    ///         divergence <= 1% between them, so a test that changes only
    ///         one source would lock the vault with `PriceDivergence`.
    ///         (Calls `setPrice` directly on the mocks — not `_setPrice`,
    ///         to avoid recursing.)
    function _setPrice(uint256 newPrice) internal {
        oracle.setPrice(newPrice);
        oracle2.setPrice(newPrice);
    }

    // ------------------------------------------------------------- mint
    function testMintDeposita1BtcCunha900Down() public {
        uint256 minted = _depositOneBtc();
        assertEq(minted, 900e18, "1 BTC at US$ 90,000 should mint 900 DOWN at US$ 100");
        assertEq(down.balanceOf(user), 900e18);
        assertEq(vault.currentNavUsd(), 90_000e18);
        assertEq(vault.downPriceUsd(), 100e18);
        assertEq(adapter.shortNotionalUsd(), 180_000e18, "short must be 2x the NAV");
    }

    function testMintComTaxa10BpsRecebeMenosDown() public {
        vault.setFees(10, 10); // 0.10%
        uint256 minted = _depositOneBtc();
        // Gross 900 DOWN, fee 0.10% = 0.9 DOWN => 899.1 DOWN.
        assertEq(minted, 899.1e18);
    }

    function testMintZeroReverte() public {
        vm.prank(user);
        vm.expectRevert(BTCDownVault.ZeroAmount.selector);
        vault.deposit(0);
    }

    // ------------------------------------------------------------- NAV / redemption
    function testNavAposQueda50PorCento() public {
        _depositOneBtc();
        _setPrice(PRICE_45K);
        assertEq(vault.currentNavUsd(), 135_000e18, "NAV 90k -> 135k on a 50% drop");
        assertEq(vault.downPriceUsd(), 150e18, "DOWN 100 -> 150 on a 50% drop");
    }

    function testResgateAposQueda50PorCentoDevolve3Btc() public {
        _depositOneBtc();
        _setPrice(PRICE_45K);
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 3 * ONE_BTC, "redemption after a 50% drop = 135,000/45,000 = 3 BTC");
        assertEq(down.balanceOf(user), 0);
    }

    function testNavAposAlta50PorCento() public {
        _depositOneBtc();
        _setPrice(PRICE_135K);
        assertEq(vault.currentNavUsd(), 45_000e18, "NAV 90k -> 45k on a 50% rise");
        assertEq(vault.downPriceUsd(), 50e18, "DOWN 100 -> 50 on a 50% rise");
    }

    function testResgateAposAlta50PorCentoDevolve033Btc() public {
        _depositOneBtc();
        _setPrice(PRICE_135K);
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        // 45,000 / 135,000 = 1/3 BTC = 33,333,333 units (8 decimals, rounds down).
        assertApproxEqAbs(out, ONE_BTC / 3, 1, "redemption after a 50% rise = 0.33 BTC");
    }

    function testNavZeraSeBtcDobrarNumSoPeriodo() public {
        _depositOneBtc();
        _setPrice(180_000 * 1e8);
        assertEq(vault.currentNavUsd(), 0, "BTC at 180k (2x P0) zeroes the NAV without rebalancing");
    }

    function testDepositoAposNavZeroReverteComErroClaro() public {
        _depositOneBtc();
        _setPrice(180_000 * 1e8); // NAV goes to zero (BTC = 2x P0)
        assertEq(vault.currentNavUsd(), 0);
        // The vault is terminal: the deposit reverts with NavZero, rather than with
        // a division-by-zero panic (pricePerDown = 0), and it does not accept the
        // money and "resurrect" the old DOWN at the depositor's expense.
        vm.prank(user);
        vm.expectRevert(BTCDownVault.NavZero.selector);
        vault.deposit(ONE_BTC);
    }

    // ------------------------------------------------------------- rebalancing
    function testRebalanceRedefineReferenciaENaoZeraAposAltaAcumulada() public {
        _depositOneBtc();
        _setPrice(144_000 * 1e8); // +60%
        vault.rebalance(); // NAV 90k * 0.40 = 36k; reference becomes 144k
        assertEq(vault.currentNavUsd(), 36_000e18);
        assertEq(vault.referencePrice(), 144_000 * 1e8);
        _setPrice(230_400 * 1e8); // +60% again (+156% accumulated)
        // With rebalancing: 36k * 0.40 = 14.4k (does not zero). Without it, it would zero.
        assertEq(vault.currentNavUsd(), 14_400e18);
    }

    function testRebalanceSoOwner() public {
        _depositOneBtc();
        vm.prank(user);
        vm.expectRevert();
        vault.rebalance();
    }

    // ------------------------------------------------------------- PnL settlement
    function testSaldoVaultAcompanhaNavAposQueda() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV goes to 135k; short profit = 2 BTC
        vault.rebalance(); // settles the PnL: the mock transfers 2 BTC to the vault
        assertEq(vault.currentNavUsd(), 135_000e18);
        assertEq(wbtc.balanceOf(address(vault)), 3 * ONE_BTC,
            "vault balance must be 3 BTC (1 deposited + 2 of short profit)");
    }

    function testSaldoVaultAcompanhaNavAposAlta() public {
        _depositOneBtc();
        _setPrice(PRICE_135K); // NAV goes to 45k; short loss = 0.666... BTC
        vault.rebalance(); // settles the PnL: the vault transfers the loss to the mock
        assertEq(vault.currentNavUsd(), 45_000e18);
        assertApproxEqAbs(wbtc.balanceOf(address(vault)), ONE_BTC / 3, 2,
            "vault balance must be ~0.33 BTC (1 - 0.666... of short loss)");
    }

    function testFechamentoEmergenciaLiquidaPnl() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // short profit = 2 BTC, not yet settled
        vault.emergencyCloseAndPause(); // closeAll settles the PnL at the current price
        assertEq(wbtc.balanceOf(address(vault)), 3 * ONE_BTC,
            "closing the short must bring the profit into the vault before pausing");
        assertTrue(vault.paused());
    }

    function testFechamentoEmergenciaLiquidaFundingRecebido() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        adapter.setPendingFunding(9_000e18); // US$ 9,000 funding to receive
        vault.emergencyCloseAndPause();
        // Funding settled at US$ 45k: 9,000/45,000 = 0.2 BTC. Without the fix,
        // the funding would stay stuck in the adapter and the NAV after closing would be
        // 135k (3 BTC x 45k) instead of 144k — anyone redeeming before the
        // next rebalancing would lose their share of the funding.
        assertEq(wbtc.balanceOf(address(vault)), 32 * ONE_BTC / 10,
            "balance must be 3.2 BTC (1 + 2 of short profit + 0.2 of funding)");
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on closing");
        vault.unpause();
        assertEq(vault.currentNavUsd(), 144_000e18, "NAV = 3.2 BTC x US$ 45k");
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 32 * ONE_BTC / 10, "redemption includes the settled funding");
    }

    function testFechamentoEmergenciaLiquidaFundingPago() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        adapter.setPendingFunding(-9_000e18); // US$ 9,000 funding to pay
        vault.emergencyCloseAndPause();
        // Funding paid at US$ 45k: 0.2 BTC leaves the vault. Without the fix, the NAV
        // after closing would be 135k (3 BTC x 45k) and redemption would pay
        // 0.2 BTC more, at the perp's expense, until the next rebalancing.
        assertEq(wbtc.balanceOf(address(vault)), 28 * ONE_BTC / 10,
            "balance must be 2.8 BTC (1 + 2 of profit - 0.2 of funding paid)");
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on closing");
        vault.unpause();
        assertEq(vault.currentNavUsd(), 126_000e18, "NAV = 2.8 BTC x US$ 45k");
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 28 * ONE_BTC / 10, "redemption deducts the funding paid");
    }

    function testAposFechamentoEmergenciaNavAcompanhaSaldoEmBtc() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        vault.emergencyCloseAndPause(); // closes the short (balance 3 BTC) and pauses
        assertEq(wbtc.balanceOf(address(vault)), 3 * ONE_BTC);
        vault.unpause();
        _setPrice(PRICE_90K); // BTC goes back to 90k: the vault only holds BTC
        // Without the fix, the open-short formula would say NAV = 135k * (2*45k-90k)/45k = 0,
        // redemption would revert and the 3 BTC would stay locked in the vault (with no
        // function to withdraw wBTC outside the insurance fund). With the fix, NAV = balance x price.
        assertEq(vault.currentNavUsd(), 270_000e18, "NAV = 3 BTC x US$ 90k, with no open short");
        assertEq(vault.downPriceUsd(), 300e18, "DOWN = 270k / 900");
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 3 * ONE_BTC, "redemption after closing the short = BTC balance");
    }

    function testAposFechamentoEmergenciaDepositoReabreShortComNavCerto() public {
        _depositOneBtc();
        _setPrice(PRICE_45K);
        vault.emergencyCloseAndPause();
        vault.unpause();
        _setPrice(22_500 * 1e8); // BTC falls further: NAV = 3 BTC x 22.5k = 67.5k
        assertEq(vault.currentNavUsd(), 67_500e18, "NAV = 3 BTC x US$ 22.5k");
        // Without the fix, the formula would say NAV = 157.5k and the deposit would enter at US$ 175/DOWN
        // (real value US$ 75), transferring value from new holders to old holders.
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC); // 1 BTC = US$ 22.5k at US$ 75/DOWN
        assertEq(minted, 300e18, "deposit after closing the short: 22,500/75 = 300 DOWN");
        assertEq(vault.currentNavUsd(), 90_000e18, "NAV 67.5k + 22.5k = 90k");
        assertEq(adapter.shortNotionalUsd(), 180_000e18, "short reopened at 2x the NAV");
    }

    function testAposFechamentoEmergenciaReaberturaExigeUnpause() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        vault.emergencyCloseAndPause(); // closes the short (balance 3 BTC) and pauses
        assertEq(wbtc.balanceOf(address(vault)), 3 * ONE_BTC);
        assertTrue(vault.paused());
        // Closing pauses the vault: deposit, redeem and rebalance revert
        // while paused — the short is NOT reopened on the "first
        // deposit/redeem/rebalance after closing" without the owner's `unpause()`
        // first (the old docs narrative said that, without the
        // unpause step). Redemption is blocked too, even with the short
        // already closed and no market risk.
        vm.prank(user);
        vm.expectRevert();
        vault.deposit(ONE_BTC);
        vm.prank(user);
        vm.expectRevert();
        vault.redeem(1e18);
        vm.expectRevert();
        vault.rebalance();
        // Only after unpause does the first deposit record the NAV in balance mode
        // (3 BTC x US$ 45k = US$ 135k, DOWN at US$ 150) and reopen the short at 2x.
        vault.unpause();
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC); // 1 BTC = US$ 45k at US$ 150/DOWN
        assertEq(minted, 300e18, "deposit after unpause: 45,000/150 = 300 DOWN");
        assertEq(vault.currentNavUsd(), 180_000e18, "NAV 135k + 45k = 180k");
        assertEq(adapter.shortNotionalUsd(), 360_000e18, "short reopened at 2x the NAV");
    }

    // ------------------------------------------------------------- funding settlement
    function testRebalanceLiquidaFundingRecebidoEmWbtc() public {
        _depositOneBtc();
        // US$ 9,000 funding to receive: rebalancing must settle it in
        // wBTC (0.1 BTC at US$ 90,000) and add it to the NAV — not just add the
        // number to the NAV without backing (before the fix, redemption would ask for 1.1 BTC
        // with only 1 BTC in the vault and would revert).
        adapter.setPendingFunding(9_000e18);
        vault.rebalance();
        assertEq(vault.currentNavUsd(), 99_000e18, "NAV 90k + funding 9k = 99k");
        assertEq(wbtc.balanceOf(address(vault)), 11 * ONE_BTC / 10,
            "vault balance must be 1.1 BTC (1 deposited + 0.1 of funding)");
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 11 * ONE_BTC / 10, "redemption after funding = 99,000/90,000 = 1.1 BTC");
    }

    function testFundingNaoESomadoDuasVezes() public {
        _depositOneBtc();
        adapter.setPendingFunding(9_000e18);
        vault.rebalance();
        assertEq(vault.currentNavUsd(), 99_000e18);
        vault.rebalance(); // 2nd rebalance: funding already settled, pending = 0
        assertEq(vault.currentNavUsd(), 99_000e18,
            "the same funding must not be added to the NAV twice");
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero after settlement");
    }

    function testRebalanceLiquidaFundingPagoEmWbtc() public {
        _depositOneBtc();
        // US$ 9,000 funding to pay: rebalancing must take it out in wBTC
        // (0.1 BTC) from the vault and deduct it from the NAV.
        adapter.setPendingFunding(-9_000e18);
        vault.rebalance();
        assertEq(vault.currentNavUsd(), 81_000e18, "NAV 90k - funding 9k = 81k");
        assertEq(wbtc.balanceOf(address(vault)), 9 * ONE_BTC / 10,
            "vault balance must be 0.9 BTC (1 - 0.1 of funding paid)");
    }

    function testDepositoLiquidaFundingRecebidoAntesDeCunhar() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        adapter.setPendingFunding(9_000e18); // US$ 9,000 funding to receive
        // Without the fix, the deposit would mint at US$ 150/DOWN (NAV without the funding):
        // 1 BTC = US$ 45k => 300 DOWN, and the depositor would capture US$ 2,250
        // of the funding (25% of it, their pro-rata share) when it was
        // settled in the following rebalancing. With the fix, the funding enters
        // the NAV before minting: DOWN at US$ 160.
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 281.25e18, "45,000/160 = 281.25 DOWN");
        assertEq(vault.currentNavUsd(), 189_000e18, "NAV 144k + 45k = 189k");
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on deposit");
        assertEq(wbtc.balanceOf(address(vault)), 42 * ONE_BTC / 10,
            "balance 4.2 BTC (1 + 2 of profit + 0.2 of funding + 1 deposited)");
        assertEq(adapter.shortNotionalUsd(), 378_000e18, "short 2x the NAV");
    }

    function testResgateLiquidaFundingRecebidoAntesDePagar() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        adapter.setPendingFunding(9_000e18); // US$ 9,000 funding to receive
        // Without the fix, redemption would pay 3 BTC (NAV without the funding) and the
        // redeemer would lose their share of the funding, which would only reach the
        // remaining holders at the following rebalancing. With the fix, the
        // funding enters the NAV before paying: 144k/45k = 3.2 BTC.
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 32 * ONE_BTC / 10, "redemption = 144,000/45,000 = 3.2 BTC");
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on redemption");
    }

    function testResgateLiquidaFundingPagoAntesDePagar() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        adapter.setPendingFunding(-9_000e18); // US$ 9,000 funding to pay
        // Without the fix, a full redemption would pay 3 BTC and leave the funding
        // debt to the remaining holders (or to nobody, with zero
        // supply). With the fix, the redeemer bears their share: 2.8 BTC.
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 28 * ONE_BTC / 10, "redemption = 126,000/45,000 = 2.8 BTC");
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on redemption");
        assertEq(wbtc.balanceOf(address(vault)), 0, "balance goes to zero on full redemption");
        assertEq(vault.storedNavUsd(), 0, "with no holders, there is no NAV");
    }

    function testRebalanceComSupplyZeroMandaFundingParaSeguro() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        vm.prank(user);
        uint256 out = vault.redeem(900e18); // full redemption (fees zeroed)
        assertEq(out, 3 * ONE_BTC, "full redemption after a drop = 3 BTC");
        assertEq(down.totalSupply(), 0);
        assertEq(vault.storedNavUsd(), 0, "full redemption zeroes the NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "full redemption closes the short");
        // Redemption settles the pending funding RIGHT AWAY (see
        // `testResgateLiquidaFundingRecebidoAntesDePagar`); for the funding
        // to be orphaned it must arise AFTER the full redemption, with the
        // short already closed — in the mock, by setting it after redemption. Without the
        // fix, rebalancing would add the funding to `storedNavUsd` with no
        // holder (orphaned NAV of US$ 9,000) and would reopen a short of US$ 18,000
        // with no backing — and the next depositor would capture that value for
        // free by minting at a fixed US$ 100 (the price/DOWN would go to US$ 120 with no
        // market movement).
        adapter.setPendingFunding(9_000e18); // funding to receive, after redemption
        vault.rebalance();
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on rebalance");
        assertEq(vault.storedNavUsd(), 0, "with no holders, there is no NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "with no holders, there is no short");
        assertEq(vault.insuranceFundWBTC(), 2 * ONE_BTC / 10,
            "orphaned funding (9,000/45,000 = 0.2 BTC) goes to the insurance fund");
        assertEq(wbtc.balanceOf(address(vault)), 2 * ONE_BTC / 10,
            "vault balance = only the insurance fund");
        // A new cycle starts clean: 1 BTC at US$ 45k mints 450 DOWN at US$ 100.
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 450e18, "45,000/100 = 450 DOWN, without capturing orphaned funding");
        assertEq(vault.storedNavUsd(), 45_000e18, "NAV of the new cycle = only the deposit");
        assertEq(vault.downPriceUsd(), 100e18, "price/DOWN goes back to US$ 100");
        assertEq(adapter.shortNotionalUsd(), 90_000e18, "short reopened at 2x the NAV");
    }

    function testRebalanceComSupplyZeroFundingPagoNaoCriaNavOrfao() public {
        _depositOneBtc();
        _setPrice(PRICE_45K);
        vm.prank(user);
        vault.redeem(900e18); // full redemption = 3 BTC; vault balance goes to zero
        assertEq(down.totalSupply(), 0);
        assertEq(wbtc.balanceOf(address(vault)), 0, "balance goes to zero on full redemption");
        // Funding to pay arising AFTER the full redemption (redemption
        // settles the pending funding right away; see the sibling test): without the
        // fix, rebalancing would add -US$ 9,000 to the NAV (floor at 0, no visible
        // damage here) but would leave the adapter returning the funding with
        // no accounting counterpart; with the fix, funding paid with no holders comes
        // out of the insurance fund — which is zeroed, so nothing leaves — and the NAV stays 0.
        adapter.setPendingFunding(-9_000e18); // funding to pay, after redemption
        vault.rebalance();
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on rebalance");
        assertEq(vault.storedNavUsd(), 0, "with no holders, there is no NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "with no holders, there is no short");
        assertEq(vault.insuranceFundWBTC(), 0, "a zeroed insurance fund does not go negative");
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 450e18, "new cycle starts clean at US$ 100/DOWN");
        assertEq(vault.storedNavUsd(), 45_000e18);
    }

    function testFechamentoEmergenciaComSupplyZeroMandaFundingParaSeguro() public {
        _depositOneBtc();
        _setPrice(PRICE_45K);
        vm.prank(user);
        vault.redeem(900e18); // full redemption; funding does not exist yet
        assertEq(down.totalSupply(), 0);
        // Funding arising AFTER the full redemption (redemption settles the
        // pending funding right away; see
        // `testResgateLiquidaFundingRecebidoAntesDePagar`): the emergency
        // close also goes through `_settleFunding`, so the same
        // destination applies — orphaned funding goes to the insurance fund, not to a
        // NAV with no holders.
        adapter.setPendingFunding(9_000e18); // funding to receive, after redemption
        vault.emergencyCloseAndPause();
        assertTrue(vault.paused());
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on closing");
        assertEq(vault.storedNavUsd(), 0, "with no holders, there is no NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "with no holders, there is no short");
        assertEq(vault.insuranceFundWBTC(), 2 * ONE_BTC / 10,
            "orphaned funding (0.2 BTC) goes to the insurance fund");
        vault.unpause();
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 450e18, "new cycle starts clean at US$ 100/DOWN");
        assertEq(vault.downPriceUsd(), 100e18);
    }

    // ------------------------------------------------------------- pause
    function testPausaBloqueiaDepositoEResgate() public {
        _depositOneBtc();
        vault.pause();
        vm.prank(user);
        vm.expectRevert();
        vault.deposit(ONE_BTC);
        vm.prank(user);
        vm.expectRevert();
        vault.redeem(1e18);
        vault.unpause();
        vm.prank(user);
        vault.deposit(ONE_BTC); // works again after unpause
    }

    // ------------------------------------------------------------- insurance
    function testFundoDeSeguroNaoCunhaDown() public {
        uint256 supplyAntes = down.totalSupply();
        vm.prank(user);
        vault.depositInsurance(ONE_BTC / 10);
        assertEq(vault.insuranceFundWBTC(), ONE_BTC / 10);
        assertEq(down.totalSupply(), supplyAntes, "insurance fund does not mint DOWN");
    }

    function testFundoDeSeguroReconciliadoAposNavZero() public {
        // Insurance 0.5 BTC first, then the 1 BTC deposit (NAV 90k, short 180k).
        vm.prank(user);
        vault.depositInsurance(ONE_BTC / 2);
        assertEq(vault.insuranceFundWBTC(), ONE_BTC / 2);
        _depositOneBtc();
        assertEq(wbtc.balanceOf(address(vault)), 15 * ONE_BTC / 10,
            "1.5 BTC: 1 of collateral + 0.5 of insurance");
        // BTC triples in one period: the NAV zeroes (terminal) and the short loss
        // (US$ 360k = 1.333... BTC) exceeds the 1 BTC of collateral, so the
        // adapter's capped withdrawal eats 0.333... BTC of the insurance fund.
        _setPrice(270_000 * 1e8);
        assertEq(vault.currentNavUsd(), 0, "NAV zeroes at 3x P0");
        vault.rebalance(); // settles the PnL; the loss leaves the vault in wBTC
        assertEq(wbtc.balanceOf(address(vault)), 16_666_667,
            "balance 1.5 - 1.333... = 0.1666... BTC");
        // Without the fix, the bookkeeping still said 0.5 BTC of insurance while
        // the vault only holds 0.1666... BTC — the owner could not withdraw the
        // fund (the full amount would revert for insufficient balance).
        assertEq(vault.insuranceFundWBTC(), 16_666_667,
            "with NAV zero, every wBTC left in the vault is insurance remainder");
        // And the reconciled fund is actually withdrawable.
        vault.withdrawInsurance(address(this), 16_666_667);
        assertEq(vault.insuranceFundWBTC(), 0);
        assertEq(wbtc.balanceOf(address(vault)), 0);
    }

    // ------------------------------------------------------------- full redemption
    function testResgateTotalComTaxaVarreSaldoOrfaoParaSeguro() public {
        vault.setFees(10, 10); // 0.10% on mint and redemption
        uint256 minted = _depositOneBtc();
        assertEq(minted, 899.1e18, "1 BTC at 90k with a 0.10% fee mints 899.1 DOWN");
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        vm.prank(user);
        uint256 out = vault.redeem(899.1e18);
        assertEq(out, 299_700_000, "full redemption = 2.997 BTC (0.10% fee = 0.003 BTC)");
        // Without the fix, storedNavUsd would stay at ~US$ 135 (the redemption fee)
        // with supply 0, and the next depositor would capture that value for
        // free by minting at a fixed US$ 100 (price/DOWN would go to US$ 100.40 with
        // no market movement) — and the short would stay open at 2x
        // US$ 135 with no holder. With the fix, the orphaned fee goes to the
        // insurance fund (that is what fees are for) and the short closes.
        assertEq(down.totalSupply(), 0);
        assertEq(vault.storedNavUsd(), 0, "with no holders, there is no NAV");
        assertEq(vault.currentNavUsd(), 0);
        assertEq(adapter.shortNotionalUsd(), 0, "with no holders, there is no short");
        assertEq(vault.insuranceFundWBTC(), 300_000, "orphaned fee 0.003 BTC goes to the insurance fund");
        assertEq(wbtc.balanceOf(address(vault)), 300_000, "vault balance = only the insurance fund");

        // A new cycle starts clean: 1 BTC at US$ 45k mints 449.55 DOWN at
        // US$ 100, NAV US$ 45,000 and price/DOWN US$ 100.10 (only the mint fee).
        vm.prank(user);
        uint256 minted2 = vault.deposit(ONE_BTC);
        assertEq(minted2, 449.55e18);
        assertEq(vault.storedNavUsd(), 45_000e18, "NAV of the new cycle = only the deposit");
        assertEq(vault.downPriceUsd(), 100100100100100100100, "price/DOWN = 45,000/449.55");
        assertEq(adapter.shortNotionalUsd(), 90_000e18, "short reopened at 2x the NAV");
    }

    // ------------------------------------------------------------- second price source
    function testDivergenciaAcimaDe1PorCentoReverte() public {
        _depositOneBtc();
        // Secondary source at US$ 91,000: divergence (91,000-90,000)/90,000
        // = 1.11% > 1% — price reading and deposit revert.
        oracle2.setPrice(91_000 * 1e8);
        vm.expectRevert(BTCDownVault.PriceDivergence.selector);
        vault.currentPrice();
        vm.prank(user);
        vm.expectRevert(BTCDownVault.PriceDivergence.selector);
        vault.deposit(ONE_BTC);
    }

    function testDivergenciaExatamente1PorCentoAceita() public {
        _depositOneBtc();
        // Strict limit: divergence of exactly 1% (100 bps) is accepted.
        // (90,900-90,000)/90,000 = 1.00%.
        oracle2.setPrice(90_900 * 1e8);
        assertEq(vault.currentPrice(), PRICE_90K, "price used is the primary source's");
        assertEq(vault.currentNavUsd(), 90_000e18);
    }

    function testDivergenciaAbaixoDe1PorCentoAceita() public {
        _depositOneBtc();
        // Secondary source at US$ 90,500: divergence 0.55% < 1% — accepted.
        oracle2.setPrice(90_500 * 1e8);
        assertEq(vault.currentPrice(), PRICE_90K);
        _setPrice(PRICE_45K); // both sources together: NAV 135k, no divergence
        assertEq(vault.currentNavUsd(), 135_000e18);
    }

    function testSegundaFonteObsoletaReverte() public {
        _depositOneBtc();
        // Advance 2 hours: both sources become stale; update only the
        // primary — the secondary stays stale and the vault reverts,
        // because without it there is no way to check the divergence.
        vm.warp(block.timestamp + 2 hours);
        oracle.setPrice(PRICE_90K);
        vm.expectRevert(BTCDownVault.StalePrice.selector);
        vault.currentPrice();
    }

    function testPrecoPrimarioComTimestampFuturoReverteStalePrice() public {
        _depositOneBtc();
        // Timestamp in the future (e.g. the publisher's clock ahead of
        // the block): without the check, `block.timestamp - updatedAt`
        // underflows and panics (0x11) instead of reverting `StalePrice`.
        // `vm.getBlockTimestamp()` instead of `block.timestamp` after the warp,
        // to avoid triggering the `environment-read-across-mutation` lint.
        uint256 t0 = vm.getBlockTimestamp();
        vm.warp(t0 + 2 hours);
        oracle.setPrice(PRICE_90K); // updatedAt = now + 2h
        vm.warp(vm.getBlockTimestamp() - 1 hours); // go back 1h: primary 1h in the future
        vm.expectRevert(BTCDownVault.StalePrice.selector);
        vault.currentPrice();
    }

    function testPrecoSecundarioComTimestampFuturoReverteStalePrice() public {
        _depositOneBtc();
        // Same case on the secondary source: the primary stays fresh
        // (exactly 1h, no more than 1h), but the secondary is 1h in the future.
        uint256 t0 = vm.getBlockTimestamp();
        vm.warp(t0 + 2 hours);
        oracle2.setPrice(PRICE_90K); // updatedAt = now + 2h
        vm.warp(vm.getBlockTimestamp() - 1 hours); // go back 1h: secondary 1h in the future
        vm.expectRevert(BTCDownVault.StalePrice.selector);
        vault.currentPrice();
    }

    function testPrecoZeroNaFontePrimariaReverte() public {
        _depositOneBtc();
        // A zero price from the primary source must revert with ZeroPrice:
        // a zero slipping through would corrupt every NAV computation
        // downstream (and divide by zero in the funding settlement).
        oracle.setPrice(0);
        vm.expectRevert(BTCDownVault.ZeroPrice.selector);
        vault.currentPrice();
        vm.prank(user);
        vm.expectRevert(BTCDownVault.ZeroPrice.selector);
        vault.deposit(ONE_BTC);
    }

    function testPrecoZeroNaFonteSecundariaReverte() public {
        _depositOneBtc();
        // Same guard on the secondary source: the primary stays at US$ 90k
        // and fresh, but a zero from the secondary must revert too —
        // the divergence check cannot run on a zero price.
        oracle2.setPrice(0);
        vm.expectRevert(BTCDownVault.ZeroPrice.selector);
        vault.currentPrice();
        vm.prank(user);
        vm.expectRevert(BTCDownVault.ZeroPrice.selector);
        vault.deposit(ONE_BTC);
    }
}
