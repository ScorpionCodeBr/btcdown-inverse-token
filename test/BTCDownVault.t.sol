// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVault.sol";
import "../contracts/interfaces/IOracle.sol";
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
    address internal keeperAddr = address(0xCAFE);

    uint256 internal constant PRICE_90K = 90_000 * 1e8;
    uint256 internal constant PRICE_45K = 45_000 * 1e8;
    uint256 internal constant PRICE_135K = 135_000 * 1e8;
    uint256 internal constant ONE_BTC = 1e8;

    /// @notice Mirrors `BTCDownVault.LimitsSet` so `vm.expectEmit` can match it.
    event LimitsSet(uint256 maxDepositUsd, uint256 navCapUsd);
    /// @notice Mirrors `BTCDownVault.KeeperSet` so `vm.expectEmit` can match it.
    event KeeperSet(address keeper);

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
        vault = new BTCDownVault(
            address(wbtc), address(down), address(oracle), address(oracle2), address(adapter), PRICE_90K
        );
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

    /// @notice Tese 63: the fee rounds UP. With floor division a
    ///         redemption grossing 999 sats paid zero fee at 10 bps, so
    ///         splitting 1 BTC into 999-sat chunks erased the fee.
    ///         0.008991 DOWN at US$ 100 with BTC at US$ 90,000 grosses
    ///         exactly 999 sats; ceil charges 1 sat, paying out 998.
    function testTaxaResgateArredondaParaCimaSemFatiaGratis() public {
        _depositOneBtc(); // fees zeroed: 900 DOWN at US$ 100
        vault.setFees(10, 10); // 0.10%
        vm.prank(user);
        uint256 out = vault.redeem(0.008991e18);
        assertEq(out, 998, "999-sat gross redemption must pay a 1-sat fee");
    }

    /// @notice Only the 10 bps fee ceiling is enforced on-chain: the 0.05%
    ///         floor in the whitepaper is the intended operating range
    ///         (governance policy), not a bound — the owner can set fees
    ///         down to 0 (see WHITEPAPER.md §8). These two tests pin the
    ///         actual rule: above the ceiling reverts, 0 is allowed.
    function testTaxaAcimaDoMaximoReverte() public {
        vm.expectRevert(BTCDownVault.FeeTooHigh.selector);
        vault.setFees(11, 10);
        vm.expectRevert(BTCDownVault.FeeTooHigh.selector);
        vault.setFees(10, 11);
        vault.setFees(10, 10); // the 10 bps ceiling itself is accepted
        assertEq(vault.mintFeeBps(), 10);
        assertEq(vault.redeemFeeBps(), 10);
    }

    function testTaxaZeroPermitida() public {
        vault.setFees(0, 0);
        assertEq(vault.mintFeeBps(), 0);
        assertEq(vault.redeemFeeBps(), 0);
        uint256 minted = _depositOneBtc();
        assertEq(minted, 900e18, "zero fee mints the full 900 DOWN");
    }

    function testMintZeroReverte() public {
        vm.prank(user);
        vm.expectRevert(BTCDownVault.ZeroAmount.selector);
        vault.deposit(0);
    }

    /// @notice The same `ZeroAmount` guard exists on `redeem` and on
    ///         `depositInsurance`, but only the deposit one was pinned by
    ///         `testMintZeroReverte`. Without these two tests, removing
    ///         either guard would pass silently: `redeem(0)` would fall
    ///         through to `InsufficientOutput` (a less clear error) and
    ///         `depositInsurance(0)` would emit `InsuranceDeposited` for
    ///         nothing. One behaviour per test, same style as the deposit one.
    function testResgateZeroReverte() public {
        vm.prank(user);
        vm.expectRevert(BTCDownVault.ZeroAmount.selector);
        vault.redeem(0);
    }

    function testDepositoSeguroZeroReverte() public {
        vm.prank(user);
        vm.expectRevert(BTCDownVault.ZeroAmount.selector);
        vault.depositInsurance(0);
    }

    function testConstrutorComEnderecoZeroReverte() public {
        vm.expectRevert(BTCDownVault.ZeroAddress.selector);
        new BTCDownVault(address(0), address(down), address(oracle), address(oracle2), address(adapter), PRICE_90K);
    }

    /// @notice The same `ZeroPrice` error is used for a zero oracle price
    ///         at runtime, but the constructor has its own guard on the
    ///         initial reference price — and it had no test pinning it.
    ///         Without this test, removing the guard would pass silently
    ///         and deploy a stillborn vault: `referencePrice` 0 makes
    ///         every NAV computation divide by zero (`currentNavUsd`
    ///         divides by `referencePrice`), so the first deposit would
    ///         panic instead of minting. A deploy must be rejected, not
    ///         a vault that can never work.
    function testConstrutorComPrecoZeroReverte() public {
        vm.expectRevert(BTCDownVault.ZeroPrice.selector);
        new BTCDownVault(address(wbtc), address(down), address(oracle), address(oracle2), address(adapter), 0);
    }

    /// @notice The vault's math hardcodes 8 decimals for the collateral
    ///         and for both oracle prices (`usdValue = wbtcAmount *
    ///         price18 / 1e8` and friends). A token with other decimals
    ///         would silently misprice every deposit, redemption and NAV
    ///         by orders of magnitude — tBTC, the design's named
    ///         alternative collateral, has 18 decimals. The constructor
    ///         must reject it (and any oracle with other decimals)
    ///         instead of deploying a vault that misprices from day one.
    ///         The ChainlinkOracle already guards its own feed the same
    ///         way (`WrongDecimals`); the vault is the gate for the
    ///         collateral and for any custom oracle wired to it.
    ///         Until this fix nothing ever read the token's or the
    ///         mock oracle's `decimals()` — both showed 0 coverage hits.
    function testConstrutorComColateralDe18DecimaisReverte() public {
        Token18Decimais token18 = new Token18Decimais();
        vm.expectRevert(abi.encodeWithSelector(BTCDownVault.WrongDecimals.selector, 18));
        new BTCDownVault(
            address(token18), address(down), address(oracle), address(oracle2), address(adapter), PRICE_90K
        );
    }

    function testConstrutorComOraculoDeDecimaisDiferentesReverte() public {
        OraculoDecimaisErrados oracleErrado = new OraculoDecimaisErrados();
        vm.expectRevert(abi.encodeWithSelector(BTCDownVault.WrongDecimals.selector, 6));
        new BTCDownVault(
            address(wbtc), address(down), address(oracleErrado), address(oracle2), address(adapter), PRICE_90K
        );
        vm.expectRevert(abi.encodeWithSelector(BTCDownVault.WrongDecimals.selector, 6));
        new BTCDownVault(
            address(wbtc), address(down), address(oracle), address(oracleErrado), address(adapter), PRICE_90K
        );
    }

    // ------------------------------------------------------------- token access control
    /// @notice The token's mint/burn belongs to the vault alone: DOWN has an
    ///         elastic supply, and only the vault may create or destroy it.
    ///         These guards had no test pinning them — the vault and oracle
    ///         constructors had one, the token's own guards had none.
    function testMintSoVaultReverte() public {
        vm.prank(user);
        vm.expectRevert(BTCDown.OnlyVault.selector);
        down.mint(user, 1e18);
    }

    function testBurnSoVaultReverte() public {
        _depositOneBtc();
        vm.prank(user);
        vm.expectRevert(BTCDown.OnlyVault.selector);
        down.burn(user, 1e18);
    }

    function testSetVaultSoOwner() public {
        vm.prank(user);
        vm.expectRevert();
        down.setVault(address(0x1234));
    }

    function testSetVaultEnderecoZeroReverte() public {
        vm.expectRevert(BTCDown.ZeroAddress.selector);
        down.setVault(address(0));
    }

    function testSetVaultTravaAposPrimeiroSet() public {
        // The vault was already set once in setUp: a second set — even by
        // the owner, to a non-zero address — reverts `VaultAlreadySet`.
        vm.expectRevert(BTCDown.VaultAlreadySet.selector);
        down.setVault(address(0x1234));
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

    /// @notice The vault burns DOWN directly from the redeemer's balance:
    ///         `redeem` never receives DOWN and needs no DOWN allowance
    ///         (see `BTCDown.burn`). If the vault ever changed to a
    ///         transfer-then-burn flow, this test would fail on the zero
    ///         allowance / zero vault balance.
    function testResgateQueimaDiretoDoSaldoDoUsuarioSemTransferencia() public {
        _depositOneBtc();
        assertEq(down.allowance(user, address(vault)), 0, "no DOWN allowance to the vault");
        assertEq(down.balanceOf(address(vault)), 0, "vault never holds DOWN");
        _setPrice(PRICE_45K);
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 3 * ONE_BTC, "redemption after a 50% drop = 135,000/45,000 = 3 BTC");
        assertEq(down.balanceOf(user), 0);
        assertEq(down.balanceOf(address(vault)), 0, "vault still holds no DOWN after redeem");
        assertEq(down.allowance(user, address(vault)), 0, "still no DOWN allowance");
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

    /// @notice A redemption that rounds to zero wBTC reverts instead of
    ///         burning DOWN for nothing: 1 wei of DOWN is worth US$ 100 / 1e18
    ///         at the reference price, which converts to 0 satoshis
    ///         (100 * 1e8 / 9e14 = 0 by integer division).
    function testResgateDe1WeiReverteSaidaInsuficiente() public {
        _depositOneBtc();
        vm.prank(user);
        vm.expectRevert(BTCDownVault.InsufficientOutput.selector);
        vault.redeem(1);
    }

    /// @notice The deposit-side mirror of the dust redemption above: a
    ///         1-satoshi deposit that would mint 0 DOWN reverts
    ///         `InsufficientOutput` instead of taking the satoshi for nothing.
    ///         It is reachable only when the BTC price is dust: the deposit's
    ///         USD value scales with the BTC price, so at BTC = US$ 0.00000001
    ///         (price 1, the smallest nonzero 8-decimal price) 1 satoshi is
    ///         worth US$ 1e-16, which mints 100 * 1e18 / pricePerDown DOWN —
    ///         0 once DOWN is above US$ 100. A ~100% crash takes DOWN from
    ///         US$ 100 to ~US$ 200 (NAV doubles to ~US$ 180,000), so after
    ///         rebalancing at the dust price the 1-satoshi deposit mints 0.
    ///         (An earlier analysis called this branch unreachable because it
    ///         fixed the BTC price at US$ 90,000, where DOWN above ~US$ 9e14
    ///         would be needed; the dust price is the missing variable.)
    ///         Extreme on purpose: at that price the short's ~US$ 180,000
    ///         profit is ~1.8e13 BTC, more than exists — the mock is funded
    ///         with 2e13 mock BTC just to pay it. The guard is defensive and
    ///         the scenario is not a realistic market move; the test pins the
    ///         guard so removing it fails loudly.
    function testDepositoDe1SatoshiComBtcEmPoReverteSaidaInsuficiente() public {
        _depositOneBtc();
        // Fund the mock so it can pay the short's profit at the dust price:
        // ~US$ 180,000 at US$ 1e-8 per BTC = ~1.8e21 satoshis.
        wbtc.mint(address(adapter), 2e21);
        _setPrice(1); // BTC crashes to US$ 0.00000001 in one period
        vault.rebalance(); // NAV ~US$ 180,000; reference becomes 1
        assertEq(vault.storedNavUsd(), 179999999999990000000000, "NAV doubles on a ~100% crash");
        assertEq(vault.downPriceUsd(), 199999999999988888888, "DOWN ~US$ 200 after the crash");
        assertEq(
            wbtc.balanceOf(address(vault)),
            1799999999999900000000,
            "vault balance tracks the NAV: 1 BTC + ~1.8e13 BTC of short profit"
        );
        // 1 satoshi at US$ 1e-8 is worth US$ 1e-16: grossDown =
        // 100 * 1e18 / 199999999999988888888 = 0 (integer division).
        vm.prank(user);
        vm.expectRevert(BTCDownVault.InsufficientOutput.selector);
        vault.deposit(1);
        assertEq(down.balanceOf(user), 900e18, "failed deposit must not mint DOWN");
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

    function testResgateAposNavZeroReverteSaidaInsuficiente() public {
        _depositOneBtc();
        _setPrice(180_000 * 1e8); // NAV goes to zero (BTC = 2x P0)
        assertEq(vault.currentNavUsd(), 0);
        assertEq(vault.downPriceUsd(), 0, "worthless DOWN: price per DOWN is zero");
        // The mirror of the deposit guard above: redeeming worthless DOWN must
        // revert `InsufficientOutput` (payout would be 0 wBTC) instead of
        // burning the DOWN for nothing — the holder keeps the (worthless) DOWN.
        vm.prank(user);
        vm.expectRevert(BTCDownVault.InsufficientOutput.selector);
        vault.redeem(900e18);
        assertEq(down.balanceOf(user), 900e18, "failed redemption must not burn DOWN");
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
        assertEq(
            wbtc.balanceOf(address(vault)), 3 * ONE_BTC, "vault balance must be 3 BTC (1 deposited + 2 of short profit)"
        );
    }

    function testSaldoVaultAcompanhaNavAposAlta() public {
        _depositOneBtc();
        _setPrice(PRICE_135K); // NAV goes to 45k; short loss = 0.666... BTC
        vault.rebalance(); // settles the PnL: the vault transfers the loss to the mock
        assertEq(vault.currentNavUsd(), 45_000e18);
        assertApproxEqAbs(
            wbtc.balanceOf(address(vault)),
            ONE_BTC / 3,
            2,
            "vault balance must be ~0.33 BTC (1 - 0.666... of short loss)"
        );
    }

    function testFechamentoEmergenciaLiquidaPnl() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // short profit = 2 BTC, not yet settled
        vault.emergencyCloseAndPause(); // closeAll settles the PnL at the current price
        assertEq(
            wbtc.balanceOf(address(vault)),
            3 * ONE_BTC,
            "closing the short must bring the profit into the vault before pausing"
        );
        assertTrue(vault.paused());
    }

    /// @notice Pausing first must not block the emergency close: the natural
    ///         incident sequence is pause() to stop flows, then close the
    ///         short. Before the fix, `emergencyCloseAndPause` ended with an
    ///         unconditional `_pause()`, which reverts `EnforcedPause` when
    ///         already paused — rolling back the whole close and leaving the
    ///         short open until the owner unpaused (reopening deposits and
    ///         redemptions in the middle of the incident).
    function testFechamentoEmergenciaComVaultJaPausado() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // short profit = 2 BTC, not yet settled
        vault.pause();
        vault.emergencyCloseAndPause();
        assertTrue(vault.paused(), "vault stays paused after the emergency close");
        assertEq(adapter.shortNotionalUsd(), 0, "short must be closed even when already paused");
        assertEq(
            wbtc.balanceOf(address(vault)),
            3 * ONE_BTC,
            "closing the short must bring the profit into the vault (1 + 2 BTC)"
        );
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
        assertEq(
            wbtc.balanceOf(address(vault)),
            32 * ONE_BTC / 10,
            "balance must be 3.2 BTC (1 + 2 of short profit + 0.2 of funding)"
        );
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
        assertEq(
            wbtc.balanceOf(address(vault)),
            28 * ONE_BTC / 10,
            "balance must be 2.8 BTC (1 + 2 of profit - 0.2 of funding paid)"
        );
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
        // The move from the 90k reference is -75%, so the circuit breaker
        // blocks the deposit first: the owner re-anchors the reference
        // with a rebalance, and only then the deposit enters at the right NAV.
        vm.prank(user);
        vm.expectRevert(BTCDownVault.CircuitBreakerTripped.selector);
        vault.deposit(ONE_BTC);
        vault.rebalance();
        // Without the fix, the formula would say NAV = 157.5k and the deposit would enter at US$ 175/DOWN
        // (real value US$ 75), transferring value from new holders to old holders.
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC); // 1 BTC = US$ 22.5k at US$ 75/DOWN
        assertEq(minted, 300e18, "deposit after closing the short: 22,500/75 = 300 DOWN");
        assertEq(vault.currentNavUsd(), 90_000e18, "NAV 67.5k + 22.5k = 90k");
        assertEq(adapter.shortNotionalUsd(), 180_000e18, "short reopened at 2x the NAV");
    }

    /// @notice Mirror of `testAposFechamentoEmergenciaDepositoReabreShortComNavCerto`,
    ///         in the other direction: after the emergency close the short is
    ///         closed, so a price above 2x the close price does NOT mean the
    ///         vault is terminal — the vault holds 3 BTC and the NAV is the
    ///         balance times the price. The deposit must revert with the
    ///         circuit breaker (a rebalance clears it), not with `NavZero`:
    ///         the old pre-check in `deposit()` compared the price alone
    ///         (`price >= 2 * referencePrice`) and declared the vault
    ///         terminal in a state where it is not. The breaker anchor is
    ///         the price at the last rebalance (US$ 90k, the deploy — the
    ///         close does not re-anchor it), so US$ 110k is +22.2% from it.
    function testDepositoComShortFechadoEPrecoAcimaDe2xReverteBreaker() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        vault.emergencyCloseAndPause(); // closes the short (balance 3 BTC) and pauses
        vault.unpause();
        _setPrice(110_000 * 1e8); // above 2x the close price of US$ 45k, +22.2% from the US$ 90k anchor
        assertEq(vault.currentNavUsd(), 330_000e18, "NAV = 3 BTC x US$ 110k, with no open short");
        assertEq(vault.downPriceUsd(), 366666666666666666666, "DOWN = 330k / 900");
        // The vault is not terminal, so the deposit must hit the breaker,
        // not NavZero — and a rebalance (owner) clears it.
        vm.prank(user);
        vm.expectRevert(BTCDownVault.CircuitBreakerTripped.selector);
        vault.deposit(ONE_BTC);
        vault.rebalance();
        assertEq(vault.storedNavUsd(), 330_000e18, "rebalance records the balance-mode NAV");
        assertEq(vault.referencePrice(), 110_000 * 1e8, "reference re-anchored at US$ 110k");
        assertEq(vault.circuitBreakerReferencePrice(), 110_000 * 1e8, "breaker anchor re-anchored at US$ 110k");
        assertEq(adapter.shortNotionalUsd(), 660_000e18, "short reopened at 2x the NAV");
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC); // 1 BTC = US$ 110k at US$ 366.67/DOWN
        assertEq(minted, 300e18, "deposit after closing the short: 110,000/366.67 = 300 DOWN");
        assertEq(vault.currentNavUsd(), 440_000e18, "NAV 330k + 110k = 440k");
        assertEq(adapter.shortNotionalUsd(), 880_000e18, "short resized to 2x the NAV");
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
        // One extra step since the breaker anchor moved to the last rebalance:
        // the close does not re-anchor it, so the deposit at US$ 45k (-50%
        // from the US$ 90k anchor) hits the breaker first and a rebalance
        // (owner) re-anchors it before the deposit.
        vault.unpause();
        vm.prank(user);
        vm.expectRevert(BTCDownVault.CircuitBreakerTripped.selector);
        vault.deposit(ONE_BTC);
        vault.rebalance();
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC); // 1 BTC = US$ 45k at US$ 150/DOWN
        assertEq(minted, 300e18, "deposit after unpause: 45,000/150 = 300 DOWN");
        assertEq(vault.currentNavUsd(), 180_000e18, "NAV 135k + 45k = 180k");
        assertEq(adapter.shortNotionalUsd(), 360_000e18, "short reopened at 2x the NAV");
    }

    /// @notice `entryPrice()` and `unrealizedPnlUsd()` are the only
    ///         adapter views the vault never calls — the vault computes the
    ///         NAV from its own formula and settles via `settlePnl` — but
    ///         they are the reference model the real GMX/Hyperliquid
    ///         adapter must implement (`IPerpAdapter`): the entry must be
    ///         the last settled price and the unrealized PnL the linear
    ///         short PnL since entry. If the mock's entry tracking
    ///         drifted, `settlePnl` would diverge from the formula NAV.
    function testPrecoEntradaEPnlNaoRealizadoSemShort() public view {
        assertEq(adapter.entryPrice(), 0, "no short open: entry is zero");
        assertEq(adapter.unrealizedPnlUsd(PRICE_45K), 0, "no short open: PnL is zero");
        assertEq(adapter.unrealizedPnlUsd(PRICE_90K), 0, "no short open: PnL is zero at any price");
    }

    function testPrecoEntradaEPnlNaoRealizadoAposDeposito() public {
        _depositOneBtc(); // short 180k at entry US$ 90k
        assertEq(adapter.entryPrice(), PRICE_90K, "entry is the deposit price");
        assertEq(adapter.unrealizedPnlUsd(PRICE_90K), 0, "PnL is zero at the entry price");
        // Short profit at US$ 45k: 180,000 * (90,000 - 45,000) / 90,000 = 90,000.
        assertEq(adapter.unrealizedPnlUsd(PRICE_45K), 90_000e18, "short profit at US$ 45k must be US$ 90,000");
        // Short loss at US$ 135k: 180,000 * (90,000 - 135,000) / 90,000 = -90,000.
        assertEq(adapter.unrealizedPnlUsd(PRICE_135K), -90_000e18, "short loss at US$ 135k must be -US$ 90,000");
    }

    function testLiquidacaoReancoraEntradaEZeraPnlNaoRealizado() public {
        _depositOneBtc(); // short 180k at entry US$ 90k
        _setPrice(PRICE_45K);
        vault.rebalance(); // settles the PnL: entry becomes US$ 45k, short resized to 270k
        assertEq(adapter.entryPrice(), PRICE_45K, "settlement re-anchors the entry at the current price");
        assertEq(adapter.unrealizedPnlUsd(PRICE_45K), 0, "PnL is zero right after settlement");
        assertEq(adapter.shortNotionalUsd(), 270_000e18, "short resized to 2x the NAV of US$ 135k");
        // At US$ 90k the reopened short loses its full notional:
        // 270,000 * (45,000 - 90,000) / 45,000 = -270,000.
        assertEq(
            adapter.unrealizedPnlUsd(PRICE_90K),
            -270_000e18,
            "short loss at US$ 90k after re-anchoring must be -US$ 270,000"
        );
    }

    /// @notice Guards do mock: o construtor reverte `ZeroAddress` com
    ///         endereço zero (vault ou wBTC) e as escritas do adapter
    ///         revertem `OnlyVault` quando chamadas por qualquer um que
    ///         não seja o vault — `setPendingFunding` é a exceção
    ///         deliberada: é setup de teste e qualquer um pode chamá-la.
    function testAdapterConstrutorComEnderecoZeroReverte() public {
        vm.expectRevert(MockPerpAdapter.ZeroAddress.selector);
        new MockPerpAdapter(address(0), address(wbtc));
        vm.expectRevert(MockPerpAdapter.ZeroAddress.selector);
        new MockPerpAdapter(address(vault), address(0));
    }

    function testAdapterEscritasSoVaultRevertemParaNaoVault() public {
        vm.expectRevert(MockPerpAdapter.OnlyVault.selector);
        adapter.adjustShort(180_000e18, PRICE_90K);
        vm.expectRevert(MockPerpAdapter.OnlyVault.selector);
        adapter.settlePnl(PRICE_90K);
        vm.expectRevert(MockPerpAdapter.OnlyVault.selector);
        adapter.settleFunding(PRICE_90K);
        vm.expectRevert(MockPerpAdapter.OnlyVault.selector);
        adapter.closeAll(PRICE_90K);
    }

    /// @notice Perda do short acima de 2x o preço de referência: a perda
    ///         (US$ 360.000) vale 1,333... BTC ao preço corrente, mais que
    ///         o saldo inteiro do vault (1 BTC) — sem o teto, a liquidação
    ///         reverteria por saldo insuficiente e o rebalance travaria.
    ///         Com o teto, o mock saca só o saldo (1 BTC), o NAV vai a
    ///         zero e o vault fica terminal.
    function testPerdaDoShortAcimaDe2xELimitadaAoSaldoDoVault() public {
        _depositOneBtc(); // short 180k at entry US$ 90k
        _setPrice(270_000 * 1e8); // BTC a US$ 270k (+200%, 3x P0)
        vault.rebalance(); // must not revert: the cap absorbs the excess loss
        assertEq(vault.storedNavUsd(), 0, "NAV is zero after the loss exceeds the collateral");
        assertEq(vault.currentNavUsd(), 0, "live NAV is zero");
        assertEq(vault.downPriceUsd(), 0, "DOWN is worthless with a zero NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "the short is closed: 2x a zero NAV");
        assertEq(adapter.entryPrice(), 270_000 * 1e8, "settlement re-anchors the entry at US$ 270k");
        assertEq(wbtc.balanceOf(address(vault)), 0, "the capped loss drained the vault balance");
        assertEq(wbtc.balanceOf(address(adapter)), 11 * ONE_BTC, "the mock received only the capped 1 BTC");
        assertEq(vault.insuranceFundWBTC(), 0, "with zero NAV the insurance fund reconciles to the balance");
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
        assertEq(
            wbtc.balanceOf(address(vault)),
            11 * ONE_BTC / 10,
            "vault balance must be 1.1 BTC (1 deposited + 0.1 of funding)"
        );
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
        assertEq(vault.currentNavUsd(), 99_000e18, "the same funding must not be added to the NAV twice");
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero after settlement");
    }

    function testRebalanceLiquidaFundingPagoEmWbtc() public {
        _depositOneBtc();
        // US$ 9,000 funding to pay: rebalancing must take it out in wBTC
        // (0.1 BTC) from the vault and deduct it from the NAV.
        adapter.setPendingFunding(-9_000e18);
        vault.rebalance();
        assertEq(vault.currentNavUsd(), 81_000e18, "NAV 90k - funding 9k = 81k");
        assertEq(
            wbtc.balanceOf(address(vault)), 9 * ONE_BTC / 10, "vault balance must be 0.9 BTC (1 - 0.1 of funding paid)"
        );
    }

    /// @notice Funding owed larger than the whole NAV: the NAV cannot go
    ///         negative, so `_settleFunding` floors it at zero — the holders
    ///         lose everything to funding even with BTC flat. The mock caps
    ///         the wBTC withdrawal at the vault balance (1 BTC), so the
    ///         settlement itself does not revert; the short is resized to 2x
    ///         a zero NAV, i.e. closed. The holders keep their DOWN, now
    ///         worthless, and the vault is terminal.
    function testFundingPagoMaiorQueNavZeraNav() public {
        _depositOneBtc();
        adapter.setPendingFunding(-100_000e18); // US$ 100,000 owed, NAV 90,000
        vault.rebalance();
        assertEq(vault.storedNavUsd(), 0, "funding owed above the NAV zeroes it");
        assertEq(vault.currentNavUsd(), 0, "live NAV is zero after the funding wipes it out");
        assertEq(vault.downPriceUsd(), 0, "DOWN is worthless with a zero NAV");
        assertEq(down.totalSupply(), 900e18, "holders keep their DOWN, now worthless");
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on settlement");
        assertEq(adapter.shortNotionalUsd(), 0, "the short is closed: 2x a zero NAV");
        assertEq(wbtc.balanceOf(address(vault)), 0, "the funding payment drained the vault balance");
        assertEq(vault.insuranceFundWBTC(), 0, "with zero NAV the insurance fund reconciles to the balance");
    }

    /// @notice Same wipe as `testFundingPagoMaiorQueNavZeraNav`, but triggered
    ///         by a deposit instead of a rebalance: the pre-check passes
    ///         (the live NAV is still 90k before settlement), `_settle`
    ///         zeroes the NAV, and the deposit reverts `NavZero` on the
    ///         zero DOWN price — not on the pre-check — instead of falling
    ///         into a division-by-zero panic when minting.
    function testDepositoAposNavZeradoPorFundingReverteNavZero() public {
        _depositOneBtc();
        adapter.setPendingFunding(-100_000e18); // US$ 100,000 owed, NAV 90,000
        vm.prank(user);
        vm.expectRevert(BTCDownVault.NavZero.selector);
        vault.deposit(ONE_BTC);
    }

    function testDepositoLiquidaFundingRecebidoAntesDeCunhar() public {
        _depositOneBtc();
        // -10% (US$ 81k) stays inside the 15% circuit breaker, so the deposit
        // goes through; the old -50% version of this test now trips the
        // breaker instead — see the circuit-breaker tests.
        _setPrice(81_000 * 1e8); // NAV 99k; short profit = 0.22222222 BTC
        adapter.setPendingFunding(9_000e18); // US$ 9,000 funding to receive
        // Without the fix, the deposit would mint at US$ 110/DOWN (NAV without the funding):
        // 1 BTC = US$ 81k => 736.36 DOWN, and the depositor would capture part
        // of the funding when it was settled in the following rebalancing.
        // With the fix, the funding enters the NAV before minting: DOWN at US$ 120.
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 675e18, "81,000/120 = 675 DOWN");
        assertEq(vault.currentNavUsd(), 189_000e18, "NAV 108k + 81k = 189k");
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on deposit");
        assertEq(
            wbtc.balanceOf(address(vault)),
            233_333_333,
            "balance 2.33333333 BTC (1 + 0.22222222 of profit + 0.11111111 of funding + 1 deposited)"
        );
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
        assertEq(
            vault.insuranceFundWBTC(),
            2 * ONE_BTC / 10,
            "orphaned funding (9,000/45,000 = 0.2 BTC) goes to the insurance fund"
        );
        assertEq(wbtc.balanceOf(address(vault)), 2 * ONE_BTC / 10, "vault balance = only the insurance fund");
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

    function testRebalanceComSupplyZeroFundingPagoMaiorQueSeguroZeraSeguro() public {
        // Insurance fund seeded first: 0.1 BTC.
        vm.prank(user);
        vault.depositInsurance(ONE_BTC / 10);
        assertEq(vault.insuranceFundWBTC(), ONE_BTC / 10);
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        vm.prank(user);
        uint256 out = vault.redeem(900e18); // full redemption (fees zeroed)
        assertEq(out, 3 * ONE_BTC, "full redemption after a drop = 3 BTC");
        assertEq(down.totalSupply(), 0);
        assertEq(vault.storedNavUsd(), 0, "full redemption zeroes the NAV");
        assertEq(wbtc.balanceOf(address(vault)), ONE_BTC / 10, "vault balance = only the insurance fund");
        // Funding to pay arising AFTER the full redemption, larger than the
        // insurance fund: US$ 9,000 at US$ 45k = 0.2 BTC > 0.1 BTC of
        // insurance. The sibling test covers funding paid with a zeroed
        // fund; this one covers the floor that zeroes a positive fund:
        // without it, `insuranceFundWBTC - wbtcAmount` would underflow and
        // panic instead of zeroing the fund.
        adapter.setPendingFunding(-9_000e18); // funding to pay, after redemption
        vault.rebalance();
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on rebalance");
        assertEq(vault.storedNavUsd(), 0, "with no holders, there is no NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "with no holders, there is no short");
        assertEq(
            vault.insuranceFundWBTC(), 0, "funding paid above the insurance fund zeroes it, without going negative"
        );
        assertEq(wbtc.balanceOf(address(vault)), 0, "the adapter withdrew at most the vault balance");
        // A new cycle starts clean: 1 BTC at US$ 45k mints 450 DOWN at US$ 100.
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 450e18, "45,000/100 = 450 DOWN, without capturing orphaned funding");
        assertEq(vault.storedNavUsd(), 45_000e18, "NAV of the new cycle = only the deposit");
    }

    function testRebalanceComSupplyZeroFundingPagoMenorQueSeguroDrenaParcial() public {
        // Insurance fund seeded first: 0.5 BTC — larger than the funding to pay.
        vm.prank(user);
        vault.depositInsurance(ONE_BTC / 2);
        assertEq(vault.insuranceFundWBTC(), ONE_BTC / 2);
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; short profit = 2 BTC
        vm.prank(user);
        uint256 out = vault.redeem(900e18); // full redemption (fees zeroed)
        assertEq(out, 3 * ONE_BTC, "full redemption after a drop = 3 BTC");
        assertEq(down.totalSupply(), 0);
        assertEq(vault.storedNavUsd(), 0, "full redemption zeroes the NAV");
        assertEq(wbtc.balanceOf(address(vault)), ONE_BTC / 2, "vault balance = only the insurance fund");
        // Funding to pay arising AFTER the full redemption, smaller than the
        // insurance fund: US$ 9,000 at US$ 45k = 0.2 BTC < 0.5 BTC of
        // insurance. This is the other side of the floor in `_settleFunding`:
        // the fund is drained by exactly the funding, not zeroed — the
        // sibling test covers the zeroing side (funding >= fund).
        adapter.setPendingFunding(-9_000e18); // funding to pay, after redemption
        vault.rebalance();
        assertEq(adapter.pendingFundingUsd(), 0, "pending goes to zero on rebalance");
        assertEq(vault.storedNavUsd(), 0, "with no holders, there is no NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "with no holders, there is no short");
        assertEq(
            vault.insuranceFundWBTC(),
            3 * ONE_BTC / 10,
            "funding paid below the insurance fund drains it partially (0.5 - 0.2 = 0.3 BTC)"
        );
        assertEq(wbtc.balanceOf(address(vault)), 3 * ONE_BTC / 10, "vault balance tracks the drained insurance fund");
        // The remaining fund is actually withdrawable, and a new cycle starts clean.
        vault.withdrawInsurance(address(this), 3 * ONE_BTC / 10);
        assertEq(vault.insuranceFundWBTC(), 0);
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 450e18, "45,000/100 = 450 DOWN, without capturing orphaned funding");
        assertEq(vault.storedNavUsd(), 45_000e18, "NAV of the new cycle = only the deposit");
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
        assertEq(vault.insuranceFundWBTC(), 2 * ONE_BTC / 10, "orphaned funding (0.2 BTC) goes to the insurance fund");
        vault.unpause();
        // The new cycle starts at US$ 45k, -50% from the US$ 90k breaker
        // anchor: only a rebalance re-anchors it (the close and the
        // redemption do not), so the deposit needs one first.
        vault.rebalance();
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

    function testRebalanceComVaultPausadoReverte() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV would go to 135k; short profit = 2 BTC
        vault.pause();
        vm.expectRevert();
        vault.rebalance();
        // Still paused: the reference and the NAV did not move.
        assertEq(vault.referencePrice(), PRICE_90K, "rebalance must not run while paused");
        assertEq(vault.currentNavUsd(), 135_000e18, "NAV still follows the open-short formula");
        vault.unpause();
        vault.rebalance(); // works again after unpause
        assertEq(vault.referencePrice(), PRICE_45K, "rebalance resets the reference to 45k");
        assertEq(vault.currentNavUsd(), 135_000e18, "NAV 90k -> 135k settled on rebalance");
        assertEq(adapter.shortNotionalUsd(), 270_000e18, "short resized to 2x the NAV");
    }

    // ------------------------------------------------------------- insurance
    function testFundoDeSeguroNaoCunhaDown() public {
        uint256 supplyAntes = down.totalSupply();
        vm.prank(user);
        vault.depositInsurance(ONE_BTC / 10);
        assertEq(vault.insuranceFundWBTC(), ONE_BTC / 10);
        assertEq(down.totalSupply(), supplyAntes, "insurance fund does not mint DOWN");
    }

    function testSaqueDoFundoDeSeguroAcimaDoSaldoReverte() public {
        vm.prank(user);
        vault.depositInsurance(ONE_BTC / 10);
        vm.expectRevert(BTCDownVault.InsufficientInsuranceBalance.selector);
        vault.withdrawInsurance(address(this), ONE_BTC / 5);
        // The exact balance is withdrawable.
        vault.withdrawInsurance(address(this), ONE_BTC / 10);
        assertEq(vault.insuranceFundWBTC(), 0);
    }

    function testSaqueDoFundoDeSeguroParaEnderecoZeroReverte() public {
        vm.prank(user);
        vault.depositInsurance(ONE_BTC / 10);
        vm.expectRevert(BTCDownVault.ZeroAddress.selector);
        vault.withdrawInsurance(address(0), ONE_BTC / 10);
        // Nothing moved: the fund and the vault balance are unchanged.
        assertEq(vault.insuranceFundWBTC(), ONE_BTC / 10);
        assertEq(wbtc.balanceOf(address(vault)), ONE_BTC / 10);
    }

    function testFundoDeSeguroReconciliadoAposNavZero() public {
        // Insurance 0.5 BTC first, then the 1 BTC deposit (NAV 90k, short 180k).
        vm.prank(user);
        vault.depositInsurance(ONE_BTC / 2);
        assertEq(vault.insuranceFundWBTC(), ONE_BTC / 2);
        _depositOneBtc();
        assertEq(wbtc.balanceOf(address(vault)), 15 * ONE_BTC / 10, "1.5 BTC: 1 of collateral + 0.5 of insurance");
        // BTC triples in one period: the NAV zeroes (terminal) and the short loss
        // (US$ 360k = 1.333... BTC) exceeds the 1 BTC of collateral, so the
        // adapter's capped withdrawal eats 0.333... BTC of the insurance fund.
        _setPrice(270_000 * 1e8);
        assertEq(vault.currentNavUsd(), 0, "NAV zeroes at 3x P0");
        vault.rebalance(); // settles the PnL; the loss leaves the vault in wBTC
        assertEq(wbtc.balanceOf(address(vault)), 16_666_667, "balance 1.5 - 1.333... = 0.1666... BTC");
        // Without the fix, the bookkeeping still said 0.5 BTC of insurance while
        // the vault only holds 0.1666... BTC — the owner could not withdraw the
        // fund (the full amount would revert for insufficient balance).
        assertEq(
            vault.insuranceFundWBTC(), 16_666_667, "with NAV zero, every wBTC left in the vault is insurance remainder"
        );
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
        // Gross is 299,999,999 sats (1 sat of price-per-DOWN rounding
        // dust); the fee rounds UP to 300,000 sats (Tese 63), so the
        // payout is 299,699,999, one sat below the old floor result.
        assertEq(out, 299_699_999, "full redemption = 2.997 BTC minus 1 sat (ceil fee)");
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
        assertEq(vault.insuranceFundWBTC(), 300_001, "orphaned fee + 1 sat dust goes to the insurance fund");
        assertEq(wbtc.balanceOf(address(vault)), 300_001, "vault balance = only the insurance fund");

        // A new cycle starts clean: 1 BTC at US$ 45k mints 449.55 DOWN at
        // US$ 100, NAV US$ 45,000 and price/DOWN US$ 100.10 (only the mint fee).
        // The deposit needs a rebalance first: US$ 45k is -50% from the
        // US$ 90k breaker anchor, and the full redemption did not re-anchor
        // it (only a rebalance does).
        vault.rebalance();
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

    function testDivergenciaAcimaDe1PorCentoComSecundariaAbaixoReverte() public {
        _depositOneBtc();
        // Mirror image of testDivergenciaAcimaDe1PorCentoReverte, with the
        // secondary BELOW the primary: (90,000-89,000)/89,000 = 1.12% > 1%.
        // This is the direction that exercises `price > price2` in
        // `_currentPrice` — every other test has the primary at or below
        // the secondary — so without it the hi/lo ternary's true branch
        // has no coverage and a future edit there would fail silently.
        oracle2.setPrice(89_000 * 1e8);
        vm.expectRevert(BTCDownVault.PriceDivergence.selector);
        vault.currentPrice();
        vm.prank(user);
        vm.expectRevert(BTCDownVault.PriceDivergence.selector);
        vault.deposit(ONE_BTC);
    }

    function testDivergenciaAbaixoDe1PorCentoComSecundariaAbaixoAceita() public {
        _depositOneBtc();
        // Secondary source at US$ 89,500: divergence (90,000-89,500)/89,500
        // = 0.56% < 1% — accepted, and the price used is the primary's.
        oracle2.setPrice(89_500 * 1e8);
        assertEq(vault.currentPrice(), PRICE_90K, "price used is the primary source's");
        assertEq(vault.currentNavUsd(), 90_000e18);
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

    function testOraculoMockIsFresh() public {
        // The mock's `isFresh` is the only IOracle function the vault never
        // calls — the vault does its own freshness check from `getPrice()`'s
        // `updatedAt` — but it is part of the interface and mirrors the
        // vault's rule, so its behaviour is pinned here: fresh within the
        // max age, exactly at the boundary, and stale past it. The
        // future-timestamp case cannot be built with this mock (`setPrice`
        // always stamps `block.timestamp`); it is covered on the real
        // adapter in `ChainlinkOracle.t.sol`.
        assertTrue(oracle.isFresh(3600));
        vm.warp(vm.getBlockTimestamp() + 3600); // exactly 1h: still fresh
        assertTrue(oracle.isFresh(3600));
        vm.warp(vm.getBlockTimestamp() + 1); // 1h + 1s: stale
        assertFalse(oracle.isFresh(3600));
        // A fresh price after `setPrice` re-stamps the timestamp.
        oracle.setPrice(PRICE_90K);
        assertTrue(oracle.isFresh(3600));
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

    // ------------------------------------------------------------- exposure limits
    function testLimiteDepositoUnicoAcimaDoMaximoReverte() public {
        vault.setLimits(50_000e18, 0); // max US$ 50k per deposit, no NAV cap
        vm.prank(user);
        vm.expectRevert(BTCDownVault.DepositTooLarge.selector);
        vault.deposit(ONE_BTC); // 1 BTC = US$ 90k > US$ 50k
    }

    function testLimiteDepositoUnicoNoLimiteExatoAceita() public {
        vault.setLimits(90_000e18, 0); // exactly 1 BTC at US$ 90k
        uint256 minted = _depositOneBtc();
        assertEq(minted, 900e18);
    }

    function testLimiteDepositoUnicoAbaixoDoMaximoAceita() public {
        vault.setLimits(50_000e18, 0);
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC / 2); // US$ 45k < US$ 50k
        assertEq(minted, 450e18);
    }

    function testTetoDeNavAcimaDoTetoReverte() public {
        vault.setLimits(0, 100_000e18); // no per-deposit limit, NAV cap US$ 100k
        _depositOneBtc(); // NAV US$ 90k
        vm.prank(user);
        vm.expectRevert(BTCDownVault.NavCapExceeded.selector);
        vault.deposit(ONE_BTC / 2); // +US$ 45k would take the NAV to US$ 135k
    }

    function testTetoDeNavNoLimiteExatoAceita() public {
        vault.setLimits(0, 135_000e18); // exactly the NAV after the 2nd deposit
        _depositOneBtc();
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC / 2);
        assertEq(minted, 450e18);
        assertEq(vault.currentNavUsd(), 135_000e18);
    }

    function testLimitesNaoBloqueiamResgate() public {
        // Limits bind deposits only: even with the NAV at the cap, a holder
        // can always exit. Lowering the cap below the current NAV must not
        // trap funds.
        vault.setLimits(0, 90_000e18);
        _depositOneBtc(); // NAV US$ 90k, at the cap
        vault.setLimits(0, 10_000e18); // cap now below the NAV
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, ONE_BTC);
    }

    function testSetLimitsSoOwner() public {
        vm.prank(user);
        vm.expectRevert();
        vault.setLimits(50_000e18, 100_000e18);
    }

    function testSetLimitsEmiteEvento() public {
        vm.expectEmit(true, true, false, true, address(vault));
        emit LimitsSet(50_000e18, 100_000e18);
        vault.setLimits(50_000e18, 100_000e18);
        assertEq(vault.maxDepositUsd(), 50_000e18);
        assertEq(vault.navCapUsd(), 100_000e18);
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

    // ------------------------------------------------------------- keeper
    function testRebalanceSemKeeperReverteParaTerceiro() public {
        _depositOneBtc();
        vm.prank(user);
        vm.expectRevert(BTCDownVault.NotKeeperOrOwner.selector);
        vault.rebalance();
    }

    function testKeeperPodeRebalancear() public {
        vault.setKeeper(keeperAddr);
        _depositOneBtc();
        _setPrice(PRICE_45K);
        vm.prank(keeperAddr);
        vault.rebalance();
        assertEq(vault.referencePrice(), PRICE_45K, "keeper rebalance resets the reference");
        assertEq(vault.currentNavUsd(), 135_000e18, "NAV 90k -> 135k settled on keeper rebalance");
    }

    function testOwnerAindaPodeRebalancearComKeeperDefinido() public {
        vault.setKeeper(keeperAddr);
        _depositOneBtc();
        _setPrice(PRICE_45K);
        vault.rebalance(); // the test contract is the owner
        assertEq(vault.referencePrice(), PRICE_45K);
    }

    function testSetKeeperSoOwner() public {
        vm.prank(user);
        vm.expectRevert();
        vault.setKeeper(keeperAddr);
    }

    function testSetKeeperEmiteEvento() public {
        vm.expectEmit(true, true, false, true, address(vault));
        emit KeeperSet(keeperAddr);
        vault.setKeeper(keeperAddr);
        assertEq(vault.keeper(), keeperAddr);
    }

    function testSetKeeperZeroRevogaOKeeper() public {
        vault.setKeeper(keeperAddr);
        vault.setKeeper(address(0)); // address(0) is the documented revoke
        assertEq(vault.keeper(), address(0));
        _depositOneBtc();
        vm.prank(keeperAddr);
        vm.expectRevert(BTCDownVault.NotKeeperOrOwner.selector);
        vault.rebalance();
    }

    function testRebalanceNeededFalsoAposDeposito() public {
        _depositOneBtc();
        assertFalse(vault.rebalanceNeeded(), "fresh reference, no deviation: no rebalance due");
    }

    function testRebalanceNeededFalsoAntesDe1Dia() public {
        _depositOneBtc();
        vm.warp(block.timestamp + 23 hours);
        _setPrice(PRICE_90K); // refresh the oracle timestamps at the warped time
        assertFalse(vault.rebalanceNeeded(), "23h < 1 day and no deviation: no rebalance due");
    }

    function testRebalanceNeededVerdadeiroApos1Dia() public {
        _depositOneBtc();
        vm.warp(block.timestamp + 1 days);
        _setPrice(PRICE_90K); // refresh: a stale price reverts (see below)
        assertTrue(vault.rebalanceNeeded(), "1 day since the reference reset: rebalance due");
    }

    function testRebalanceNeededVerdadeiroComDesvioAcimaDe5PorCento() public {
        _depositOneBtc();
        _setPrice(95_400 * 1e8); // +6% from US$ 90k, inside the same day
        assertTrue(vault.rebalanceNeeded(), "+6% deviation: rebalance due outside the schedule");
    }

    function testRebalanceNeededFalsoComDesvioDeExatamente5PorCento() public {
        _depositOneBtc();
        _setPrice(94_500 * 1e8); // exactly +5%: the limit is strict, like the 1% divergence
        assertFalse(vault.rebalanceNeeded(), "exactly 5% is not enough");
    }

    function testRebalanceNeededFalsoSemHolders() public {
        vm.warp(block.timestamp + 2 days);
        assertFalse(vault.rebalanceNeeded(), "no holders: nothing to rebalance");
    }

    function testRebalanceNeededFalsoComVaultPausado() public {
        _depositOneBtc();
        vm.warp(block.timestamp + 1 days);
        // Both "due" conditions hold at once (1 day passed AND +6%
        // deviation), so only the pause can answer "not needed".
        _setPrice(95_400 * 1e8); // +6% from US$ 90k
        vault.pause();
        assertFalse(vault.rebalanceNeeded(), "paused: no rebalance due, even after 1 day and +6%");
        (bool needed,) = vault.checkUpkeep("");
        assertFalse(needed, "paused: Automation must not call performUpkeep");
        vault.unpause();
        assertTrue(vault.rebalanceNeeded(), "unpaused: the 1-day trigger is due again");
    }

    function testCheckUpkeepVerdadeiroQuandoPrecisa() public {
        _depositOneBtc();
        vm.warp(block.timestamp + 1 days);
        _setPrice(PRICE_90K); // refresh the oracle timestamps at the warped time
        (bool needed,) = vault.checkUpkeep("");
        assertTrue(needed, "checkUpkeep must report the 1-day trigger");
    }

    /// @notice Regression: the 1-day shortcut used to return true before
    ///         reading the price, so once a day had passed `checkUpkeep`
    ///         reported "needed" on a stale price and Automation would
    ///         call a `performUpkeep` that reverts `StalePrice`. The
    ///         price is now validated first, at any age of the reference.
    function testCheckUpkeepFalsoComPrecoObsoletoApos1Dia() public {
        _depositOneBtc();
        vm.warp(block.timestamp + 1 days); // due by schedule, price stale
        (bool needed,) = vault.checkUpkeep("");
        assertFalse(needed, "stale price reads as not needed, even after 1 day");
        vm.expectRevert(BTCDownVault.StalePrice.selector);
        vault.rebalanceNeeded();
        _setPrice(PRICE_90K); // price fresh again: the trigger reports
        (needed,) = vault.checkUpkeep("");
        assertTrue(needed, "fresh price after 1 day: rebalance due again");
    }

    function testCheckUpkeepFalsoComPrecoObsoleto() public {
        _depositOneBtc();
        vm.warp(block.timestamp + 2 hours); // price now stale (> 1 hour)
        // Must return false, not revert: a rebalance would revert on the
        // stale price anyway, so Automation just retries later.
        (bool needed,) = vault.checkUpkeep("");
        assertFalse(needed, "stale price reads as not needed, without reverting");
    }

    function testPerformUpkeepRebalanceia() public {
        vault.setKeeper(address(this)); // the test contract plays the registry
        _depositOneBtc();
        _setPrice(PRICE_45K);
        vm.warp(block.timestamp + 1 days);
        _setPrice(PRICE_45K); // refresh the oracle timestamps at the warped time
        vault.performUpkeep("");
        assertEq(vault.referencePrice(), PRICE_45K, "performUpkeep resets the reference");
        assertEq(vault.currentNavUsd(), 135_000e18);
    }

    function testPerformUpkeepReverteQuandoNaoPrecisa() public {
        vault.setKeeper(address(this));
        _depositOneBtc();
        vm.expectRevert(BTCDownVault.UpkeepNotNeeded.selector);
        vault.performUpkeep("");
    }

    function testPerformUpkeepReverteParaTerceiro() public {
        vault.setKeeper(keeperAddr);
        _depositOneBtc();
        vm.warp(block.timestamp + 1 days);
        _setPrice(PRICE_90K);
        vm.prank(user);
        vm.expectRevert(BTCDownVault.NotKeeperOrOwner.selector);
        vault.performUpkeep("");
    }

    function testDepositoResetaOTimerDeRebalanceamento() public {
        _depositOneBtc();
        // `vm.getBlockTimestamp()` instead of `block.timestamp` after the warp,
        // to avoid triggering the `environment-read-across-mutation` lint.
        uint256 t0 = vm.getBlockTimestamp();
        vm.warp(t0 + 23 hours);
        _setPrice(PRICE_90K);
        assertFalse(vault.rebalanceNeeded(), "23h after the 1st deposit: not due");
        _depositOneBtc(); // a deposit settles and resets the reference timer
        vm.warp(vm.getBlockTimestamp() + 23 hours);
        _setPrice(PRICE_90K);
        assertFalse(vault.rebalanceNeeded(), "23h after the 2nd deposit: still not due");
        vm.warp(vm.getBlockTimestamp() + 2 hours); // 25h after the 2nd deposit
        _setPrice(PRICE_90K); // refresh: the price went stale in those 2h
        assertTrue(vault.rebalanceNeeded(), "25h after the 2nd deposit: due");
    }

    // ------------------------------------------- keeper guard (2026-12-12)
    /// @notice Regression tests for the documented keeper gap: `rebalance()`
    ///         used to accept the keeper at any time (each extra call
    ///         settles PnL — up to ~0.20-0.28% of NAV per full settlement
    ///         on a real adapter, zero on the mock — so 10 forced calls
    ///         could cost ~2.0-2.8% of NAV) and a keeper rebalance
    ///         re-anchored a tripped circuit breaker without owner action.
    ///         Now the keeper may rebalance only while `rebalanceNeeded()`
    ///         is true, and only an owner rebalance clears a tripped
    ///         breaker. The owner stays unrestricted.
    function testKeeperNaoRebalanceiaSemNecessidade() public {
        vault.setKeeper(keeperAddr);
        _depositOneBtc(); // fresh reference, no deviation: not due
        assertFalse(vault.rebalanceNeeded());
        // A compromised keeper spamming rebalance() settles nothing:
        // every call reverts, so the forced-settlement cost is zero.
        for (uint256 i = 0; i < 10; i++) {
            vm.prank(keeperAddr);
            vm.expectRevert(BTCDownVault.UpkeepNotNeeded.selector);
            vault.rebalance();
        }
        assertEq(vault.referencePrice(), PRICE_90K, "no forced settlement moved the reference");
        assertEq(vault.currentNavUsd(), 90_000e18, "NAV untouched by the spam");
    }

    function testKeeperNaoRebalanceiaDuasVezesSeguidas() public {
        vault.setKeeper(keeperAddr);
        _depositOneBtc();
        _setPrice(95_400 * 1e8); // +6%: deviation trigger, due
        vm.prank(keeperAddr);
        vault.rebalance();
        assertEq(vault.referencePrice(), 95_400 * 1e8);
        assertEq(vault.currentNavUsd(), 84_600e18, "NAV 90k * (2 - 1.06) = 84,600");
        // The trigger is consumed: an immediate second call is not due.
        vm.prank(keeperAddr);
        vm.expectRevert(BTCDownVault.UpkeepNotNeeded.selector);
        vault.rebalance();
    }

    function testOwnerRebalanceiaSemNecessidade() public {
        vault.setKeeper(keeperAddr);
        _depositOneBtc();
        assertFalse(vault.rebalanceNeeded());
        vault.rebalance(); // owner: always allowed, even twice
        vault.rebalance();
        assertEq(vault.currentNavUsd(), 90_000e18);
    }

    function testKeeperNaoRebalanceiaVaultVazio() public {
        vault.setKeeper(keeperAddr);
        vm.warp(block.timestamp + 2 days);
        _setPrice(PRICE_90K);
        vm.prank(keeperAddr);
        vm.expectRevert(BTCDownVault.UpkeepNotNeeded.selector);
        vault.rebalance(); // no holders: nothing due for the keeper
        vault.rebalance(); // the owner can still reset the deploy reference
    }

    function testKeeperRebalanceiaMasNaoLimpaBreakerDisparado() public {
        vault.setKeeper(keeperAddr);
        _depositOneBtc();
        _setPrice((PRICE_90K * 116) / 100); // +16%: breaker trips, deviation due
        assertTrue(vault.circuitBreakerActive());
        vm.prank(keeperAddr);
        vault.rebalance(); // hedge protection is NOT blocked by the guard
        assertEq(vault.referencePrice(), 104_400 * 1e8, "keeper settled at US$ 104,400");
        assertEq(vault.currentNavUsd(), 75_600e18, "NAV 90k * (2 - 1.16) = 75,600");
        assertEq(adapter.shortNotionalUsd(), 151_200e18, "short resized to 2x the NAV");
        // But the breaker anchor did not move: deposits stay blocked
        // until the owner re-anchors.
        assertEq(vault.circuitBreakerReferencePrice(), PRICE_90K, "keeper must not clear the breaker");
        assertTrue(vault.circuitBreakerActive(), "breaker still active after keeper rebalance");
        vm.prank(user);
        vm.expectRevert(BTCDownVault.CircuitBreakerTripped.selector);
        vault.deposit(ONE_BTC);
        vault.rebalance(); // owner re-anchors
        assertEq(vault.circuitBreakerReferencePrice(), 104_400 * 1e8, "owner clears the breaker");
        assertFalse(vault.circuitBreakerActive());
        assertGt(_depositOneBtc(), 0, "deposit works after the owner re-anchor");
    }

    function testPerformUpkeepDoKeeperNaoLimpaBreakerDisparado() public {
        vault.setKeeper(keeperAddr);
        _depositOneBtc();
        _setPrice((PRICE_90K * 116) / 100); // +16%
        vm.prank(keeperAddr);
        vault.performUpkeep("");
        assertEq(vault.referencePrice(), 104_400 * 1e8, "upkeep settled the hedge");
        assertEq(vault.circuitBreakerReferencePrice(), PRICE_90K, "upkeep must not clear the breaker");
        assertTrue(vault.circuitBreakerActive());
    }

    function testKeeperReancoraBreakerNaoDisparadoNaCadencia() public {
        vault.setKeeper(keeperAddr);
        _depositOneBtc();
        _setPrice(95_400 * 1e8); // +6%: due, breaker not tripped
        vm.prank(keeperAddr);
        vault.rebalance();
        // Normal cadence re-anchors, so slow drift never trips the
        // breaker spuriously against a stale deploy anchor.
        assertEq(vault.circuitBreakerReferencePrice(), 95_400 * 1e8, "keeper re-anchors when not tripped");
        assertFalse(vault.circuitBreakerActive());
    }

    // ------------------------------------------------------------- circuit breaker
    function testDepositoBloqueadoComAltaDe16PorCento() public {
        _depositOneBtc();
        _setPrice((PRICE_90K * 116) / 100); // +16% from the reference
        assertTrue(vault.circuitBreakerActive(), "breaker active at +16%");
        vm.prank(user);
        vm.expectRevert(BTCDownVault.CircuitBreakerTripped.selector);
        vault.deposit(ONE_BTC);
    }

    function testDepositoBloqueadoComQuedaDe16PorCento() public {
        _depositOneBtc();
        _setPrice((PRICE_90K * 84) / 100); // -16% from the reference
        assertTrue(vault.circuitBreakerActive(), "breaker active at -16%");
        vm.prank(user);
        vm.expectRevert(BTCDownVault.CircuitBreakerTripped.selector);
        vault.deposit(ONE_BTC);
    }

    function testDepositoPermitidoComExatos15PorCento() public {
        _depositOneBtc();
        _setPrice((PRICE_90K * 115) / 100); // exactly +15%: strict limit
        assertFalse(vault.circuitBreakerActive(), "exactly 15% does not trip");
        assertGt(_depositOneBtc(), 0, "deposit at exactly 15% must work");
    }

    function testResgateFuncionaComBreakerAtivo() public {
        _depositOneBtc();
        _setPrice((PRICE_90K * 116) / 100); // +16%: breaker trips
        assertTrue(vault.circuitBreakerActive());
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertGt(out, 0, "redemption is never blocked by the breaker");
    }

    function testRebalanceLiberaDepositoComBreakerAtivo() public {
        _depositOneBtc();
        _setPrice((PRICE_90K * 116) / 100); // +16%
        assertTrue(vault.circuitBreakerActive());
        vault.rebalance(); // owner re-anchors the reference to the new price
        assertFalse(vault.circuitBreakerActive(), "rebalance clears the breaker");
        assertGt(_depositOneBtc(), 0, "deposit works again after the rebalance");
    }

    /// @notice Regression test for adversarial finding M1 (2026-12-09): the
    ///         breaker used to be anchored on the NAV reference, which
    ///         `_settle` resets on EVERY operation — so any redemption,
    ///         however small, cleared the breaker and a dust redemption
    ///         unblocked deposits at the "blocked" price. The breaker is
    ///         now anchored on the price at the last rebalance
    ///         (`circuitBreakerReferencePrice`), which only `rebalance()`
    ///         moves: the dust redemption below settles the NAV reference
    ///         to US$ 45k but leaves the breaker tripped, and only the
    ///         rebalance clears it.
    function testResgateDePoeiraNaoLimpaCircuitBreaker() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // -50% from the US$ 90k anchor: breaker trips
        assertTrue(vault.circuitBreakerActive(), "breaker active at -50%");
        vm.prank(user);
        uint256 out = vault.redeem(1e18); // dust: 1 DOWN = US$ 150
        assertEq(out, 333333, "1 DOWN at US$ 150 redeems 0.00333333 BTC");
        assertEq(vault.referencePrice(), PRICE_45K, "redeem settles the NAV reference");
        assertEq(vault.currentNavUsd(), 134_850e18, "NAV 135k - 150 = 134,850");
        assertTrue(vault.circuitBreakerActive(), "dust redemption must NOT clear the breaker");
        vm.prank(user);
        vm.expectRevert(BTCDownVault.CircuitBreakerTripped.selector);
        vault.deposit(ONE_BTC);
        vault.rebalance(); // only a rebalance re-anchors the breaker
        assertEq(vault.circuitBreakerReferencePrice(), PRICE_45K, "rebalance re-anchors the breaker");
        assertFalse(vault.circuitBreakerActive(), "rebalance clears the breaker");
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC); // 1 BTC = US$ 45k at US$ 150/DOWN
        assertEq(minted, 300e18, "deposit after the rebalance: 45,000/150 = 300 DOWN");
        assertEq(vault.currentNavUsd(), 179_850e18, "NAV 134,850 + 45,000 = 179,850");
        assertEq(adapter.shortNotionalUsd(), 359_700e18, "short resized to 2x the NAV");
    }

    // ------------------------------------- notional reconciliation (2026-12-15)
    function testReconciliacaoDeNotional() public {
        // No holders, no short: nothing to reconcile.
        assertEq(vault.targetShortNotionalUsd(), 0, "target is zero with no NAV");
        assertEq(vault.notionalDriftBps(), 0, "no drift with no short and no NAV");

        _depositOneBtc(); // NAV US$ 90,000, short 2x = US$ 180,000
        assertEq(vault.targetShortNotionalUsd(), 180_000e18, "target is 2x the NAV in the legacy MVP");
        assertEq(vault.notionalDriftBps(), 0, "synchronous adapter: actual equals target after deposit");

        // BTC halves: NAV US$ 135,000, target US$ 270,000, actual still
        // US$ 180,000 -- drift is 90,000/270,000 = 3,333 bps (floor).
        _setPrice(PRICE_45K);
        assertEq(vault.targetShortNotionalUsd(), 270_000e18, "target follows the moved NAV");
        assertEq(vault.notionalDriftBps(), 3333, "drift flags the stale notional before any rebalance");

        vault.rebalance();
        assertEq(adapter.shortNotionalUsd(), 270_000e18, "rebalance resizes to the target");
        assertEq(vault.notionalDriftBps(), 0, "drift back to zero after rebalancing");
    }
}

/// @notice 18-decimal mintable token: stands in for tBTC (18 decimals),
///         the design's named alternative collateral, which the vault
///         must reject — its math hardcodes 8 decimals.
contract Token18Decimais is ERC20 {
    constructor() ERC20("Token 18 decimais", "T18") {}

    function decimals() public pure override returns (uint8) {
        return 18;
    }

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }
}

/// @notice Oracle that answers the right price with the wrong decimals
///         (6): the vault must reject it, not silently divide by 1e8 a
///         price that was never in 8 decimals.
contract OraculoDecimaisErrados is IOracle {
    function getPrice() external view returns (uint256 price, uint256 updatedAt) {
        return (90_000 * 1e8, block.timestamp);
    }

    function decimals() external pure returns (uint8) {
        return 6;
    }

    function isFresh(uint256) external view returns (bool) {
        return true;
    }
}
