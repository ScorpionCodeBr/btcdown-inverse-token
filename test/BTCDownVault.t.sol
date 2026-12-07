// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../contracts/BTCDown.sol";
import "../contracts/BTCDownVault.sol";
import "../contracts/adapters/MockPerpAdapter.sol";
import "../contracts/mocks/MockOracle.sol";
import "../contracts/mocks/MockWBTC.sol";

/// @title Testes do BTCDownVault (Foundry)
/// @notice Preço inicial: BTC a US$ 90.000 (90_000 * 1e8). wBTC com 8 decimais:
///         1 BTC = 1e8. DOWN com 18 decimais. Taxas zeradas no setup padrão
///         para que os valores do exemplo de referência batam exatamente;
///         um teste separado cobre a taxa de 10 bps (0,10%).
///         Rodar com: forge test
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
        // O adapter precisa do endereço do vault, que ainda não existe.
        // Neste ponto já foram deployados wBTC, oráculo primário, oráculo
        // secundário e DOWN (4 deploys), então o próximo nonce é o do
        // adapter e o seguinte é o do vault: endereço previsto do vault =
        // nonce atual + 1.
        address predictedVault = vm.computeCreateAddress(address(this), vm.getNonce(address(this)) + 1);
        adapter = new MockPerpAdapter(predictedVault, address(wbtc));
        vault = new BTCDownVault(address(wbtc), address(down), address(oracle), address(oracle2), address(adapter), PRICE_90K);
        assertEq(address(vault), predictedVault, "endereco previsto do vault divergiu");
        down.setVault(address(vault));
        vault.setFees(0, 0); // taxas zeradas no setup padrao

        // O mock é a contraparte do short: precisa ter wBTC para pagar o lucro
        // do short ao vault na liquidação (`settlePnl`). Sem este fundo, o
        // resgate após queda do BTC reverteria (o vault teria só 1 BTC para
        // pagar 3 BTC). Na perp real esse papel é da liquidez da plataforma.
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

    /// @notice Move as duas fontes de preço juntas. O vault exige
    ///         divergência <= 1% entre elas, então um teste que muda só
    ///         uma fonte travaria o vault com `PriceDivergence`.
    ///         (Chama `setPrice` direto nos mocks — não `_setPrice`,
    ///         para não recursar.)
    function _setPrice(uint256 newPrice) internal {
        oracle.setPrice(newPrice);
        oracle2.setPrice(newPrice);
    }

    // ------------------------------------------------------------- mint
    function testMintDeposita1BtcCunha900Down() public {
        uint256 minted = _depositOneBtc();
        assertEq(minted, 900e18, "1 BTC a US$ 90.000 deve cunhar 900 DOWN a US$ 100");
        assertEq(down.balanceOf(user), 900e18);
        assertEq(vault.currentNavUsd(), 90_000e18);
        assertEq(vault.downPriceUsd(), 100e18);
        assertEq(adapter.shortNotionalUsd(), 180_000e18, "short deve ser 2x o NAV");
    }

    function testMintComTaxa10BpsRecebeMenosDown() public {
        vault.setFees(10, 10); // 0,10%
        uint256 minted = _depositOneBtc();
        // Bruto 900 DOWN, taxa 0,10% = 0,9 DOWN => 899,1 DOWN.
        assertEq(minted, 899.1e18);
    }

    function testMintZeroReverte() public {
        vm.prank(user);
        vm.expectRevert(BTCDownVault.ZeroAmount.selector);
        vault.deposit(0);
    }

    // ------------------------------------------------------------- NAV / resgate
    function testNavAposQueda50PorCento() public {
        _depositOneBtc();
        _setPrice(PRICE_45K);
        assertEq(vault.currentNavUsd(), 135_000e18, "NAV 90k -> 135k na queda de 50%");
        assertEq(vault.downPriceUsd(), 150e18, "DOWN 100 -> 150 na queda de 50%");
    }

    function testResgateAposQueda50PorCentoDevolve3Btc() public {
        _depositOneBtc();
        _setPrice(PRICE_45K);
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 3 * ONE_BTC, "resgate apos queda de 50% = 135.000/45.000 = 3 BTC");
        assertEq(down.balanceOf(user), 0);
    }

    function testNavAposAlta50PorCento() public {
        _depositOneBtc();
        _setPrice(PRICE_135K);
        assertEq(vault.currentNavUsd(), 45_000e18, "NAV 90k -> 45k na alta de 50%");
        assertEq(vault.downPriceUsd(), 50e18, "DOWN 100 -> 50 na alta de 50%");
    }

    function testResgateAposAlta50PorCentoDevolve033Btc() public {
        _depositOneBtc();
        _setPrice(PRICE_135K);
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        // 45.000 / 135.000 = 1/3 BTC = 33.333.333 unidades (8 decimais, arredonda p/ baixo).
        assertApproxEqAbs(out, ONE_BTC / 3, 1, "resgate apos alta de 50% = 0,33 BTC");
    }

    function testNavZeraSeBtcDobrarNumSoPeriodo() public {
        _depositOneBtc();
        _setPrice(180_000 * 1e8);
        assertEq(vault.currentNavUsd(), 0, "BTC a 180k (2x P0) zera o NAV sem rebalanceamento");
    }

    function testDepositoAposNavZeroReverteComErroClaro() public {
        _depositOneBtc();
        _setPrice(180_000 * 1e8); // NAV zera (BTC = 2x P0)
        assertEq(vault.currentNavUsd(), 0);
        // O vault é terminal: o depósito reverte com NavZero, e não com
        // pânico de divisão por zero (pricePerDown = 0) nem aceita o
        // dinheiro e "ressuscita" o DOWN antigo às custas do depositante.
        vm.prank(user);
        vm.expectRevert(BTCDownVault.NavZero.selector);
        vault.deposit(ONE_BTC);
    }

    // ------------------------------------------------------------- rebalanceamento
    function testRebalanceRedefineReferenciaENaoZeraAposAltaAcumulada() public {
        _depositOneBtc();
        _setPrice(144_000 * 1e8); // +60%
        vault.rebalance(); // NAV 90k * 0,40 = 36k; referencia passa a 144k
        assertEq(vault.currentNavUsd(), 36_000e18);
        assertEq(vault.referencePrice(), 144_000 * 1e8);
        _setPrice(230_400 * 1e8); // +60% de novo (+156% acumulado)
        // Com rebalanceamento: 36k * 0,40 = 14,4k (nao zera). Sem ele, zeraria.
        assertEq(vault.currentNavUsd(), 14_400e18);
    }

    function testRebalanceSoOwner() public {
        _depositOneBtc();
        vm.prank(user);
        vm.expectRevert();
        vault.rebalance();
    }

    // ------------------------------------------------------------- liquidação do PnL
    function testSaldoVaultAcompanhaNavAposQueda() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV vai a 135k; lucro do short = 2 BTC
        vault.rebalance(); // liquida o PnL: o mock transfere 2 BTC ao vault
        assertEq(vault.currentNavUsd(), 135_000e18);
        assertEq(wbtc.balanceOf(address(vault)), 3 * ONE_BTC,
            "saldo do vault deve ser 3 BTC (1 depositado + 2 de lucro do short)");
    }

    function testSaldoVaultAcompanhaNavAposAlta() public {
        _depositOneBtc();
        _setPrice(PRICE_135K); // NAV vai a 45k; prejuizo do short = 0,666... BTC
        vault.rebalance(); // liquida o PnL: o vault transfere o prejuizo ao mock
        assertEq(vault.currentNavUsd(), 45_000e18);
        assertApproxEqAbs(wbtc.balanceOf(address(vault)), ONE_BTC / 3, 2,
            "saldo do vault deve ser ~0,33 BTC (1 - 0,666... de prejuizo do short)");
    }

    function testFechamentoEmergenciaLiquidaPnl() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // lucro do short = 2 BTC, ainda nao liquidado
        vault.emergencyCloseAndPause(); // closeAll liquida o PnL ao preco atual
        assertEq(wbtc.balanceOf(address(vault)), 3 * ONE_BTC,
            "fechar o short deve trazer o lucro para o vault antes de pausar");
        assertTrue(vault.paused());
    }

    function testFechamentoEmergenciaLiquidaFundingRecebido() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; lucro do short = 2 BTC
        adapter.setPendingFunding(9_000e18); // funding de US$ 9.000 a receber
        vault.emergencyCloseAndPause();
        // Funding liquidado a US$ 45k: 9.000/45.000 = 0,2 BTC. Sem o fix,
        // o funding ficava preso no adapter e o NAV apos o fechamento seria
        // 135k (3 BTC x 45k) em vez de 144k — quem resgatasse antes do
        // proximo rebalanceamento perderia a sua parte do funding.
        assertEq(wbtc.balanceOf(address(vault)), 32 * ONE_BTC / 10,
            "saldo deve ser 3,2 BTC (1 + 2 de lucro do short + 0,2 de funding)");
        assertEq(adapter.pendingFundingUsd(), 0, "pendente zera no fechamento");
        vault.unpause();
        assertEq(vault.currentNavUsd(), 144_000e18, "NAV = 3,2 BTC x US$ 45k");
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 32 * ONE_BTC / 10, "resgate inclui o funding liquidado");
    }

    function testFechamentoEmergenciaLiquidaFundingPago() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; lucro do short = 2 BTC
        adapter.setPendingFunding(-9_000e18); // funding de US$ 9.000 a pagar
        vault.emergencyCloseAndPause();
        // Funding pago a US$ 45k: 0,2 BTC saem do vault. Sem o fix, o NAV
        // apos o fechamento seria 135k (3 BTC x 45k) e o resgate pagaria
        // 0,2 BTC a mais, as custas da perp, ate o proximo rebalanceamento.
        assertEq(wbtc.balanceOf(address(vault)), 28 * ONE_BTC / 10,
            "saldo deve ser 2,8 BTC (1 + 2 de lucro - 0,2 de funding pago)");
        assertEq(adapter.pendingFundingUsd(), 0, "pendente zera no fechamento");
        vault.unpause();
        assertEq(vault.currentNavUsd(), 126_000e18, "NAV = 2,8 BTC x US$ 45k");
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 28 * ONE_BTC / 10, "resgate desconta o funding pago");
    }

    function testAposFechamentoEmergenciaNavAcompanhaSaldoEmBtc() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; lucro do short = 2 BTC
        vault.emergencyCloseAndPause(); // fecha o short (saldo 3 BTC) e pausa
        assertEq(wbtc.balanceOf(address(vault)), 3 * ONE_BTC);
        vault.unpause();
        _setPrice(PRICE_90K); // BTC volta a 90k: o vault so detem BTC
        // Sem o fix, a formula do short aberto diria NAV = 135k * (2*45k-90k)/45k = 0,
        // o resgate reverteria e os 3 BTC ficariam presos no vault (sem funcao
        // que retire wBTC fora do seguro). Com o fix, NAV = saldo x preco.
        assertEq(vault.currentNavUsd(), 270_000e18, "NAV = 3 BTC x US$ 90k, sem short aberto");
        assertEq(vault.downPriceUsd(), 300e18, "DOWN = 270k / 900");
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 3 * ONE_BTC, "resgate apos fechar o short = saldo em BTC");
    }

    function testAposFechamentoEmergenciaDepositoReabreShortComNavCerto() public {
        _depositOneBtc();
        _setPrice(PRICE_45K);
        vault.emergencyCloseAndPause();
        vault.unpause();
        _setPrice(22_500 * 1e8); // BTC cai mais: NAV = 3 BTC x 22,5k = 67,5k
        assertEq(vault.currentNavUsd(), 67_500e18, "NAV = 3 BTC x US$ 22,5k");
        // Sem o fix, a formula diria NAV = 157,5k e o deposito entraria a US$ 175/DOWN
        // (valor real US$ 75), transferindo valor dos novos para os antigos holders.
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC); // 1 BTC = US$ 22,5k a US$ 75/DOWN
        assertEq(minted, 300e18, "deposito apos fechar o short: 22.500/75 = 300 DOWN");
        assertEq(vault.currentNavUsd(), 90_000e18, "NAV 67,5k + 22,5k = 90k");
        assertEq(adapter.shortNotionalUsd(), 180_000e18, "short reaberto a 2x o NAV");
    }

    function testAposFechamentoEmergenciaReaberturaExigeUnpause() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; lucro do short = 2 BTC
        vault.emergencyCloseAndPause(); // fecha o short (saldo 3 BTC) e pausa
        assertEq(wbtc.balanceOf(address(vault)), 3 * ONE_BTC);
        assertTrue(vault.paused());
        // O fechamento pausa o vault: deposit, redeem e rebalance revertem
        // enquanto pausado — a reabertura do short NÃO acontece no "primeiro
        // deposit/redeem/rebalance após o fechamento" sem o `unpause()` do
        // owner antes (a narrativa antiga dos docs dizia isso, sem o passo
        // do unpause). Inclusive o resgate fica bloqueado, mesmo com o short
        // já fechado e sem risco de mercado.
        vm.prank(user);
        vm.expectRevert();
        vault.deposit(ONE_BTC);
        vm.prank(user);
        vm.expectRevert();
        vault.redeem(1e18);
        vm.expectRevert();
        vault.rebalance();
        // Só após o unpause o primeiro depósito grava o NAV em modo saldo
        // (3 BTC x US$ 45k = US$ 135k, DOWN a US$ 150) e reabre o short a 2x.
        vault.unpause();
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC); // 1 BTC = US$ 45k a US$ 150/DOWN
        assertEq(minted, 300e18, "deposito apos unpause: 45.000/150 = 300 DOWN");
        assertEq(vault.currentNavUsd(), 180_000e18, "NAV 135k + 45k = 180k");
        assertEq(adapter.shortNotionalUsd(), 360_000e18, "short reaberto a 2x o NAV");
    }

    // ------------------------------------------------------------- liquidação do funding
    function testRebalanceLiquidaFundingRecebidoEmWbtc() public {
        _depositOneBtc();
        // Funding de US$ 9.000 a receber: o rebalance deve liquidá-lo em
        // wBTC (0,1 BTC a US$ 90.000) e somá-lo ao NAV — não só somar o
        // número ao NAV sem lastro (antes do fix, o resgate pediria 1,1 BTC
        // com só 1 BTC no vault e reverteria).
        adapter.setPendingFunding(9_000e18);
        vault.rebalance();
        assertEq(vault.currentNavUsd(), 99_000e18, "NAV 90k + funding 9k = 99k");
        assertEq(wbtc.balanceOf(address(vault)), 11 * ONE_BTC / 10,
            "saldo do vault deve ser 1,1 BTC (1 depositado + 0,1 de funding)");
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 11 * ONE_BTC / 10, "resgate apos funding = 99.000/90.000 = 1,1 BTC");
    }

    function testFundingNaoESomadoDuasVezes() public {
        _depositOneBtc();
        adapter.setPendingFunding(9_000e18);
        vault.rebalance();
        assertEq(vault.currentNavUsd(), 99_000e18);
        vault.rebalance(); // 2o rebalance: funding ja liquidado, pendente = 0
        assertEq(vault.currentNavUsd(), 99_000e18,
            "o mesmo funding nao pode ser somado ao NAV duas vezes");
        assertEq(adapter.pendingFundingUsd(), 0, "pendente zera apos a liquidacao");
    }

    function testRebalanceLiquidaFundingPagoEmWbtc() public {
        _depositOneBtc();
        // Funding de US$ 9.000 a pagar: o rebalance deve retirá-lo em wBTC
        // (0,1 BTC) do vault e descontá-lo do NAV.
        adapter.setPendingFunding(-9_000e18);
        vault.rebalance();
        assertEq(vault.currentNavUsd(), 81_000e18, "NAV 90k - funding 9k = 81k");
        assertEq(wbtc.balanceOf(address(vault)), 9 * ONE_BTC / 10,
            "saldo do vault deve ser 0,9 BTC (1 - 0,1 de funding pago)");
    }

    function testDepositoLiquidaFundingRecebidoAntesDeCunhar() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; lucro do short = 2 BTC
        adapter.setPendingFunding(9_000e18); // funding de US$ 9.000 a receber
        // Sem o fix, o deposito cunharia a US$ 150/DOWN (NAV sem o funding):
        // 1 BTC = US$ 45k => 300 DOWN, e o depositante capturaria US$ 2.250
        // do funding (25% dele, a sua parte pro-rata) quando ele fosse
        // liquidado no rebalanceamento seguinte. Com o fix, o funding entra
        // no NAV antes de cunhar: DOWN a US$ 160.
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 281.25e18, "45.000/160 = 281,25 DOWN");
        assertEq(vault.currentNavUsd(), 189_000e18, "NAV 144k + 45k = 189k");
        assertEq(adapter.pendingFundingUsd(), 0, "pendente zera no deposito");
        assertEq(wbtc.balanceOf(address(vault)), 42 * ONE_BTC / 10,
            "saldo 4,2 BTC (1 + 2 de lucro + 0,2 de funding + 1 depositado)");
        assertEq(adapter.shortNotionalUsd(), 378_000e18, "short 2x o NAV");
    }

    function testResgateLiquidaFundingRecebidoAntesDePagar() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; lucro do short = 2 BTC
        adapter.setPendingFunding(9_000e18); // funding de US$ 9.000 a receber
        // Sem o fix, o resgate pagaria 3 BTC (NAV sem o funding) e o
        // resgatante perderia a sua parte do funding, que so chegaria aos
        // holders restantes no rebalanceamento seguinte. Com o fix, o
        // funding entra no NAV antes de pagar: 144k/45k = 3,2 BTC.
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 32 * ONE_BTC / 10, "resgate = 144.000/45.000 = 3,2 BTC");
        assertEq(adapter.pendingFundingUsd(), 0, "pendente zera no resgate");
    }

    function testResgateLiquidaFundingPagoAntesDePagar() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; lucro do short = 2 BTC
        adapter.setPendingFunding(-9_000e18); // funding de US$ 9.000 a pagar
        // Sem o fix, o resgate total pagaria 3 BTC e deixaria a divida de
        // funding para os holders restantes (ou para ninguem, com supply
        // zero). Com o fix, o resgatante arca com a sua parte: 2,8 BTC.
        vm.prank(user);
        uint256 out = vault.redeem(900e18);
        assertEq(out, 28 * ONE_BTC / 10, "resgate = 126.000/45.000 = 2,8 BTC");
        assertEq(adapter.pendingFundingUsd(), 0, "pendente zera no resgate");
        assertEq(wbtc.balanceOf(address(vault)), 0, "saldo zera no resgate total");
        assertEq(vault.storedNavUsd(), 0, "sem holders, nao ha NAV");
    }

    function testRebalanceComSupplyZeroMandaFundingParaSeguro() public {
        _depositOneBtc();
        _setPrice(PRICE_45K); // NAV 135k; lucro do short = 2 BTC
        vm.prank(user);
        uint256 out = vault.redeem(900e18); // resgate total (taxas zeradas)
        assertEq(out, 3 * ONE_BTC, "resgate total apos queda = 3 BTC");
        assertEq(down.totalSupply(), 0);
        assertEq(vault.storedNavUsd(), 0, "resgate total zera o NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "resgate total fecha o short");
        // O resgate liquida o funding pendente NA HORA (ver
        // `testResgateLiquidaFundingRecebidoAntesDePagar`); para o funding
        // ficar orfao ele precisa surgir DEPOIS do resgate total, com o
        // short ja fechado — no mock, configurando-o apos o resgate. Sem o
        // fix, o rebalance somaria o funding a `storedNavUsd` sem nenhum
        // holder (NAV orfao de US$ 9.000) e reabriria um short de US$ 18.000
        // sem lastro — e o proximo depositante capturaria esse valor de
        // graca ao cunhar a US$ 100 fixos (o preco/DOWN iria a US$ 120 sem
        // movimento de mercado).
        adapter.setPendingFunding(9_000e18); // funding a receber, apos o resgate
        vault.rebalance();
        assertEq(adapter.pendingFundingUsd(), 0, "pendente zera no rebalance");
        assertEq(vault.storedNavUsd(), 0, "sem holders, nao ha NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "sem holders, nao ha short");
        assertEq(vault.insuranceFundWBTC(), 2 * ONE_BTC / 10,
            "funding orfao (9.000/45.000 = 0,2 BTC) vai para o seguro");
        assertEq(wbtc.balanceOf(address(vault)), 2 * ONE_BTC / 10,
            "saldo do vault = so o seguro");
        // Novo ciclo comeca limpo: 1 BTC a US$ 45k cunha 450 DOWN a US$ 100.
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 450e18, "45.000/100 = 450 DOWN, sem capturar funding orfao");
        assertEq(vault.storedNavUsd(), 45_000e18, "NAV do novo ciclo = so o deposito");
        assertEq(vault.downPriceUsd(), 100e18, "preco/DOWN volta a US$ 100");
        assertEq(adapter.shortNotionalUsd(), 90_000e18, "short reaberto a 2x o NAV");
    }

    function testRebalanceComSupplyZeroFundingPagoNaoCriaNavOrfao() public {
        _depositOneBtc();
        _setPrice(PRICE_45K);
        vm.prank(user);
        vault.redeem(900e18); // resgate total = 3 BTC; saldo do vault zera
        assertEq(down.totalSupply(), 0);
        assertEq(wbtc.balanceOf(address(vault)), 0, "saldo zera no resgate total");
        // Funding a pagar que surge DEPOIS do resgate total (o resgate
        // liquida o funding pendente na hora; ver o teste irmao): sem o
        // fix, o rebalance somaria -US$ 9.000 ao NAV (floor em 0, sem dano
        // visivel aqui) mas deixaria o adapter devolver o funding sem
        // contrapartida contabil; com o fix, o funding pago sem holders sai
        // do seguro — que esta zerado, entao nada sai — e o NAV continua 0.
        adapter.setPendingFunding(-9_000e18); // funding a pagar, apos o resgate
        vault.rebalance();
        assertEq(adapter.pendingFundingUsd(), 0, "pendente zera no rebalance");
        assertEq(vault.storedNavUsd(), 0, "sem holders, nao ha NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "sem holders, nao ha short");
        assertEq(vault.insuranceFundWBTC(), 0, "seguro zerado nao vai a negativo");
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 450e18, "novo ciclo comeca limpo a US$ 100/DOWN");
        assertEq(vault.storedNavUsd(), 45_000e18);
    }

    function testFechamentoEmergenciaComSupplyZeroMandaFundingParaSeguro() public {
        _depositOneBtc();
        _setPrice(PRICE_45K);
        vm.prank(user);
        vault.redeem(900e18); // resgate total; funding ainda nao existe
        assertEq(down.totalSupply(), 0);
        // Funding que surge DEPOIS do resgate total (o resgate liquida o
        // funding pendente na hora; ver
        // `testResgateLiquidaFundingRecebidoAntesDePagar`): o fechamento de
        // emergencia tambem passa por `_settleFunding`, entao o mesmo
        // destino se aplica — funding orfao vai para o seguro, nao para um
        // NAV sem holders.
        adapter.setPendingFunding(9_000e18); // funding a receber, apos o resgate
        vault.emergencyCloseAndPause();
        assertTrue(vault.paused());
        assertEq(adapter.pendingFundingUsd(), 0, "pendente zera no fechamento");
        assertEq(vault.storedNavUsd(), 0, "sem holders, nao ha NAV");
        assertEq(adapter.shortNotionalUsd(), 0, "sem holders, nao ha short");
        assertEq(vault.insuranceFundWBTC(), 2 * ONE_BTC / 10,
            "funding orfao (0,2 BTC) vai para o seguro");
        vault.unpause();
        vm.prank(user);
        uint256 minted = vault.deposit(ONE_BTC);
        assertEq(minted, 450e18, "novo ciclo comeca limpo a US$ 100/DOWN");
        assertEq(vault.downPriceUsd(), 100e18);
    }

    // ------------------------------------------------------------- pausa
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
        vault.deposit(ONE_BTC); // volta a funcionar apos unpause
    }

    // ------------------------------------------------------------- seguro
    function testFundoDeSeguroNaoCunhaDown() public {
        uint256 supplyAntes = down.totalSupply();
        vm.prank(user);
        vault.depositInsurance(ONE_BTC / 10);
        assertEq(vault.insuranceFundWBTC(), ONE_BTC / 10);
        assertEq(down.totalSupply(), supplyAntes, "seguro nao cunha DOWN");
    }

    // ------------------------------------------------------------- resgate total
    function testResgateTotalComTaxaVarreSaldoOrfaoParaSeguro() public {
        vault.setFees(10, 10); // 0,10% no mint e no resgate
        uint256 minted = _depositOneBtc();
        assertEq(minted, 899.1e18, "1 BTC a 90k com taxa 0,10% cunha 899,1 DOWN");
        _setPrice(PRICE_45K); // NAV 135k; lucro do short = 2 BTC
        vm.prank(user);
        uint256 out = vault.redeem(899.1e18);
        assertEq(out, 299_700_000, "resgate total = 2,997 BTC (taxa 0,10% = 0,003 BTC)");
        // Sem o fix, storedNavUsd ficaria em ~US$ 135 (a taxa de resgate)
        // com supply 0, e o proximo depositante capturaria esse valor de
        // graca ao cunhar a US$ 100 fixos (preco/DOWN iria a US$ 100,40 sem
        // nenhum movimento de mercado) — e o short ficaria aberto a 2x
        // US$ 135 sem nenhum holder. Com o fix, a taxa orfa vai para o
        // fundo de seguro (para isso servem as taxas) e o short fecha.
        assertEq(down.totalSupply(), 0);
        assertEq(vault.storedNavUsd(), 0, "sem holders, nao ha NAV");
        assertEq(vault.currentNavUsd(), 0);
        assertEq(adapter.shortNotionalUsd(), 0, "sem holders, nao ha short");
        assertEq(vault.insuranceFundWBTC(), 300_000, "taxa orfa 0,003 BTC vai para o seguro");
        assertEq(wbtc.balanceOf(address(vault)), 300_000, "saldo do vault = so o seguro");

        // Novo ciclo comeca limpo: 1 BTC a US$ 45k cunha 449,55 DOWN a
        // US$ 100, NAV US$ 45.000 e preco/DOWN US$ 100,10 (so a taxa de mint).
        vm.prank(user);
        uint256 minted2 = vault.deposit(ONE_BTC);
        assertEq(minted2, 449.55e18);
        assertEq(vault.storedNavUsd(), 45_000e18, "NAV do novo ciclo = so o deposito");
        assertEq(vault.downPriceUsd(), 100100100100100100100, "preco/DOWN = 45.000/449,55");
        assertEq(adapter.shortNotionalUsd(), 90_000e18, "short reaberto a 2x o NAV");
    }

    // ------------------------------------------------------------- segunda fonte de preço
    function testDivergenciaAcimaDe1PorCentoReverte() public {
        _depositOneBtc();
        // Fonte secundária a US$ 91.000: divergência (91.000-90.000)/90.000
        // = 1,11% > 1% — leitura de preço e depósito revertem.
        oracle2.setPrice(91_000 * 1e8);
        vm.expectRevert(BTCDownVault.PriceDivergence.selector);
        vault.currentPrice();
        vm.prank(user);
        vm.expectRevert(BTCDownVault.PriceDivergence.selector);
        vault.deposit(ONE_BTC);
    }

    function testDivergenciaExatamente1PorCentoAceita() public {
        _depositOneBtc();
        // Limite estrito: divergência de exatamente 1% (100 bps) é aceita.
        // (90.900-90.000)/90.000 = 1,00%.
        oracle2.setPrice(90_900 * 1e8);
        assertEq(vault.currentPrice(), PRICE_90K, "preco usado e o da fonte primaria");
        assertEq(vault.currentNavUsd(), 90_000e18);
    }

    function testDivergenciaAbaixoDe1PorCentoAceita() public {
        _depositOneBtc();
        // Fonte secundária a US$ 90.500: divergência 0,55% < 1% — aceita.
        oracle2.setPrice(90_500 * 1e8);
        assertEq(vault.currentPrice(), PRICE_90K);
        _setPrice(PRICE_45K); // as duas fontes juntas: NAV 135k, sem divergencia
        assertEq(vault.currentNavUsd(), 135_000e18);
    }

    function testSegundaFonteObsoletaReverte() public {
        _depositOneBtc();
        // Avança 2 horas: as duas fontes ficam obsoletas; atualiza só a
        // primária — a secundária continua obsoleta e o vault reverte,
        // porque sem ela não há como checar a divergência.
        vm.warp(block.timestamp + 2 hours);
        oracle.setPrice(PRICE_90K);
        vm.expectRevert(BTCDownVault.StalePrice.selector);
        vault.currentPrice();
    }
}
