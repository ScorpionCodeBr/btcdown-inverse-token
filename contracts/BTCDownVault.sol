// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "./BTCDown.sol";
import "./interfaces/IOracle.sol";
import "./interfaces/IPerpAdapter.sol";

/// @title BTCDownVault — vault do token inverso ao bitcoin (-1x diário)
/// @notice COMO FUNCIONA (resumo; o detalhe está em WHITEPAPER.md):
///         O usuário deposita wBTC/tBTC e recebe DOWN. O vault usa o BTC
///         como margem para manter um short perpétuo de 2x o NAV. Como o
///         colateral já é long 1x, o neto é -1x: o DOWN sobe quando o BTC cai
///         e cai quando o BTC sobe. O resgate é sempre em BTC:
///         queima DOWN e recebe NAV / preço do BTC.
/// @notice FÓRMULA ENTRE REBALANCEAMENTOS (P0 = preço de referência):
///         NAV(P) = NAV0 * (2 - P / P0). Implementada em `currentNavUsd()`
///         como storedNavUsd * (2*referencePrice - price) / referencePrice.
///         Se P >= 2*P0 num só período, o NAV vai a zero (floor em 0).
/// @notice REBALANCEAMENTO: `rebalance()` realiza o PnL, grava o NAV atual
///         como novo `storedNavUsd`, redefine `referencePrice` para o preço
///         atual e reajusta o short para 2x o NAV. Chamado 1x ao dia (ou de
///         hora em hora em alta volatilidade). Sem ele, uma alta acumulada
///         do BTC zeraria o vault; com ele, o token tem decay de volatilidade
///         (ver simulação: BTC lateral por 10 dias => NAV -8,77%).
/// @notice LIQUIDAÇÃO DO PNL: o NAV da fórmula já inclui o lucro/prejuízo do
///         short, mas o saldo em wBTC do vault só acompanha o NAV se o PnL
///         for liquidado de fato. Por isso `_settle()` chama
///         `perpAdapter.settlePnl(price)` em todo deposit/redeem/rebalance:
///         lucro do short entra em wBTC no vault, prejuízo sai. Sem isso, um
///         resgate após queda do BTC pediria mais wBTC do que o vault tem
///         (ex.: 3 BTC de resgate com só 1 BTC depositado) e reverteria.
///         O vault aprova o adapter no construtor (só para retirar o
///         prejuízo liquidado); o adapter é imutável e escolhido no deploy.
/// @notice ORÁCULO: duas fontes (primária Chainlink, secundária Pyth em
///         produção). `_currentPrice()` rejeita preço obsoleto (> 1 hora)
///         em qualquer uma das fontes e reverte `PriceDivergence` se as
///         fontes divergirem mais de 1% (100 bps). A rejeição é fail-closed:
///         enquanto divergirem, toda operação e toda leitura de preço
///         reverte — o equivalente a uma pausa — e se recupera sozinha
///         quando as fontes voltam a concordar, sem ação do owner.
///         O preço usado é sempre o da fonte primária.
/// @notice ESCALA: preço do oráculo com 8 decimais; USD interno e preço do
///         DOWN com 18 decimais; wBTC com 8 decimais. Preço inicial de
///         referência: 1 DOWN = US$ 100 quando BTC = US$ 90.000.
/// @notice Taxas padrão: 10 bps (0,10%) no mint e no resgate; máximo 10 bps.
///         O fundo de seguro é wBTC separado, sem cunhagem de DOWN.
/// @notice MVP educacional, NÃO AUDITADO. Não usar com dinheiro real.
///         O adapter real (GMX/Hyperliquid) é um stub; no MVP o vault roda
///         com o MockPerpAdapter em testes.
contract BTCDownVault is Pausable, ReentrancyGuard, Ownable {
    using SafeERC20 for IERC20;

    // ------------------------------------------------------------------ imutáveis
    IERC20 public immutable wbtc; // 8 decimais
    BTCDown public immutable down;
    IOracle public immutable oracle;
    /// @notice Segunda fonte de preço (Pyth em produção). Ver `_currentPrice`.
    IOracle public immutable secondaryOracle;
    IPerpAdapter public immutable perpAdapter;

    // ------------------------------------------------------------------ constantes
    /// @notice Alvo inverso: 1 = -1x. Short necessário = (1 + alvo) * NAV.
    uint256 public constant TARGET_LEVERAGE = 1;
    /// @notice Short / NAV: 2 para o alvo -1x (generalização: 1 + alvo).
    uint256 public constant SHORT_MULTIPLIER = 1 + TARGET_LEVERAGE; // 2
    /// @notice Preço inicial do DOWN: US$ 100 (18 decimais).
    uint256 public constant INITIAL_DOWN_PRICE_USD = 100e18;
    /// @notice Idade máxima do preço do oráculo: 1 hora.
    uint256 public constant MAX_PRICE_AGE = 1 hours;
    /// @notice Divergência máxima entre as duas fontes de preço: 1% (100 bps).
    uint256 public constant MAX_DIVERGENCE_BPS = 100;
    /// @notice Taxa máxima: 10 bps (0,10%). A faixa do projeto é 0,05%-0,10%.
    uint256 public constant MAX_FEE_BPS = 10;
    uint256 public constant BPS_DENOMINATOR = 10_000;

    // ------------------------------------------------------------------ estado
    /// @notice Preço de referência do período atual, 8 decimais.
    uint256 public referencePrice;
    /// @notice NAV no momento do último rebalanceamento (ou do deploy), USD 18 decimais.
    uint256 public storedNavUsd;
    /// @notice Taxa de mint em bps (padrão 10 = 0,10%).
    uint256 public mintFeeBps = 10;
    /// @notice Taxa de resgate em bps (padrão 10 = 0,10%).
    uint256 public redeemFeeBps = 10;
    /// @notice wBTC no fundo de seguro (não cunha DOWN, não entra no NAV).
    uint256 public insuranceFundWBTC;

    // ------------------------------------------------------------------ eventos
    event Deposited(address indexed user, uint256 wbtcIn, uint256 downMinted, uint256 feeDown);
    event Redeemed(address indexed user, uint256 downBurned, uint256 wbtcOut, uint256 feeWbtc);
    event Rebalanced(uint256 indexed oldReferencePrice, uint256 indexed newReferencePrice, uint256 newNavUsd, uint256 newShortNotionalUsd);
    event FeesSet(uint256 mintFeeBps, uint256 redeemFeeBps);
    event InsuranceDeposited(address indexed from, uint256 amount);
    event InsuranceWithdrawn(address indexed to, uint256 amount);
    /// @notice Emitido quando um resgate total varre o NAV órfão (taxas
    ///         acumuladas) para o fundo de seguro (ver `redeem`).
    event OrphanedFeesSweptToInsurance(uint256 amount);
    /// @notice Emitido quando um funding realizado sem nenhum holder (supply
    ///         zero) vai para o fundo de seguro em vez do NAV (ver
    ///         `_settleFunding`). `wbtcAmount` é o wBTC que entrou (funding
    ///         positivo) ou saiu (funding negativo) do seguro.
    event OrphanedFundingSweptToInsurance(int256 fundingUsd, uint256 wbtcAmount);

    // ------------------------------------------------------------------ erros
    error ZeroAmount();
    error StalePrice();
    /// @notice As duas fontes de preço divergiram mais de 1% (100 bps).
    ///         Fail-closed: a operação reverte até as fontes voltarem a
    ///         concordar (ver o aviso de oráculo no cabeçalho do contrato).
    error PriceDivergence();
    error ZeroPrice();
    error InsufficientOutput();
    error FeeTooHigh();
    /// @notice NAV zerado (BTC >= 2x o preço de referência num só período).
    ///         O vault é terminal: novos depósitos revertem com este erro
    ///         (antes, o depósito caía num pânico de divisão por zero em
    ///         `grossDown / pricePerDown`). Não há "revival" com dinheiro
    ///         novo — ressuscitar o vault faria os DOWN antigos, que valem
    ///         zero, voltarem a valer algo às custas do novo depositante.
    ///         Só um vault novo reinicia o token (ver WHITEPAPER.md §4).
    error NavZero();

    constructor(
        address wbtc_,
        address down_,
        address oracle_,
        address secondaryOracle_,
        address perpAdapter_,
        uint256 initialReferencePrice
    ) Ownable(msg.sender) {
        require(wbtc_ != address(0) && down_ != address(0) && oracle_ != address(0) && secondaryOracle_ != address(0) && perpAdapter_ != address(0), "zero address");
        if (initialReferencePrice == 0) revert ZeroPrice();
        wbtc = IERC20(wbtc_);
        down = BTCDown(down_);
        oracle = IOracle(oracle_);
        secondaryOracle = IOracle(secondaryOracle_);
        perpAdapter = IPerpAdapter(perpAdapter_);
        referencePrice = initialReferencePrice;
        storedNavUsd = 0;
        // O adapter é imutável e escolhido no deploy: o vault o autoriza a
        // retirar wBTC só para liquidar o prejuízo do short em `settlePnl`
        // (o lucro vem no sentido contrário, do adapter para o vault).
        wbtc.forceApprove(address(perpAdapter_), type(uint256).max);
    }

    // ------------------------------------------------------------------ preço / NAV
    /// @notice Preço atual do oráculo (fonte primária), rejeitando preço
    ///         obsoleto em qualquer fonte e divergência entre as fontes.
    /// @dev A divergência é medida sobre o menor preço:
    ///      |p1 - p2| * 10.000 / min(p1, p2) > 100 bps reverte
    ///      `PriceDivergence`. O limite é estrito: divergência de
    ///      exatamente 1% (100 bps) é aceita. As duas fontes precisam estar
    ///      frescas — uma fonte secundária obsoleta trava o vault do mesmo
    ///      jeito que a primária, porque sem ela não há como checar a
    ///      divergência. O preço devolvido é sempre o da fonte primária.
    function _currentPrice() internal view returns (uint256 price) {
        uint256 updatedAt;
        (price, updatedAt) = oracle.getPrice();
        if (price == 0) revert ZeroPrice();
        if (block.timestamp - updatedAt > MAX_PRICE_AGE) revert StalePrice();
        (uint256 price2, uint256 updatedAt2) = secondaryOracle.getPrice();
        if (price2 == 0) revert ZeroPrice();
        if (block.timestamp - updatedAt2 > MAX_PRICE_AGE) revert StalePrice();
        uint256 hi = price > price2 ? price : price2;
        uint256 lo = price > price2 ? price2 : price;
        if (((hi - lo) * BPS_DENOMINATOR) / lo > MAX_DIVERGENCE_BPS) revert PriceDivergence();
        return price;
    }

    /// @notice Preço atual do BTC (8 decimais), com checagem de frescor.
    function currentPrice() external view returns (uint256) {
        return _currentPrice();
    }

    /// @notice NAV atual em USD (18 decimais), pela fórmula NAV0 * (2 - P/P0).
    /// @dev Se P >= 2*P0 no período, retorna 0. Funding do perp e PnL não
    ///      realizado entram no NAV via `storedNavUsd` em toda operação
    ///      (`_settle`, chamado no início de deposit/redeem/rebalance e no
    ///      fechamento de emergência); entre operações o NAV segue a fórmula
    ///      linear e o funding acumulado desde a última operação ainda não
    ///      está nele — ele só entra quando a próxima operação o liquida.
    ///      EXCEÇÃO — SHORT FECHADO: se o short estiver fechado (nocional 0,
    ///      ex.: após `emergencyCloseAndPause`), a fórmula não vale mais,
    ///      porque ela supõe o short aberto a 2x o NAV. Nesse caso o vault
    ///      só detém BTC e o NAV é o saldo em wBTC (menos o fundo de seguro,
    ///      que não entra no NAV) vezes o preço atual. Sem isso, depois de
    ///      fechar o short o NAV continuaria seguindo a fórmula do short
    ///      aberto: se o preço voltasse a subir, o NAV iria a zero (ou o
    ///      depósito reverteria `NavZero`) com o vault cheio de BTC, e os
    ///      BTC ficariam presos sem função que os retirasse; se o preço
    ///      caísse, o NAV seria superestimado e o depósito entraria com
    ///      preço errado. ATENÇÃO — a reabertura NÃO é imediata:
    ///      `emergencyCloseAndPause` também pausa o vault, e deposit,
    ///      redeem e rebalance revertem enquanto pausado. Só depois de o
    ///      owner chamar `unpause()` é que o primeiro deposit/redeem/
    ///      rebalance grava esse NAV via `_settle` e reabre o short a 2x,
    ///      e a fórmula volta a valer. Enquanto pausado, nem o resgate
    ///      funciona — os holders dependem do owner para retomar o vault.
    function currentNavUsd() public view returns (uint256) {
        if (down.totalSupply() == 0) return storedNavUsd;
        uint256 price = _currentPrice();
        if (perpAdapter.shortNotionalUsd() == 0) {
            uint256 balance = wbtc.balanceOf(address(this));
            uint256 navBalance = balance > insuranceFundWBTC ? balance - insuranceFundWBTC : 0;
            // USD 18 dec = saldo (8 dec) * preço (8 dec) * 1e10 / 1e8
            return (navBalance * price * 1e10) / 1e8;
        }
        if (price >= 2 * referencePrice) return 0;
        return (storedNavUsd * (2 * referencePrice - price)) / referencePrice;
    }

    /// @notice Preço de 1 DOWN em USD (18 decimais). US$ 100 antes do 1º depósito.
    function downPriceUsd() public view returns (uint256) {
        uint256 supply = down.totalSupply();
        if (supply == 0) return INITIAL_DOWN_PRICE_USD;
        return (currentNavUsd() * 1e18) / supply;
    }

    // ------------------------------------------------------------------ liquidação interna
    /// @notice Realiza o PnL e o funding até o preço atual: grava o NAV vivo
    ///         como novo `storedNavUsd` e redefine `referencePrice` para o
    ///         preço atual.
    /// @dev Chamado no início de deposit/redeem e pelo `rebalance()`. Sem
    ///      isso, um depósito feito depois de o preço se mover seria somado
    ///      ao NAV antigo na base errada e o NAV ficaria distorcido
    ///      (o novo dinheiro entraria valendo 2 - P/P0 vezes o seu valor).
    ///      Depois da liquidação, o fator (2 - P/P0) é 1, então somar ou
    ///      subtrair o valor em USD é exato.
    ///      A liquidação do PnL em wBTC (`settlePnl`) é parte da liquidação:
    ///      ela move o lucro/prejuízo do short para dentro/fora do vault, de
    ///      modo que o saldo em wBTC do vault acompanhe o NAV e o resgate
    ///      possa ser pago (ver o aviso no cabeçalho do contrato).
    ///      O funding pendente (`settleFunding`) também é liquidado aqui, em
    ///      TODA operação — não só no rebalanceamento: o preço de mint e de
    ///      resgate precisa incluir o funding acumulado, senão quem entra ou
    ///      sai transfere valor com os holders antigos. Com funding de
    ///      US$ 9.000 a receber e NAV de US$ 135.000 (BTC a US$ 45k), um
    ///      depósito de 1 BTC cunharia 300 DOWN a US$ 150 em vez de 281,25
    ///      DOWN a US$ 160 — o depositante capturaria US$ 2.250 do funding
    ///      (25% dele, a sua parte pró-rata) ao liquidá-lo no rebalanceamento
    ///      seguinte; e com funding de US$ 9.000 a pagar, um resgate total
    ///      sairia com 3 BTC em vez de 2,8 BTC, deixando a dívida para os
    ///      holders restantes (ou para ninguém, com supply zero). Sem holders
    ///      o funding vai para o seguro (ver `_settleFunding`).
    function _settle(uint256 price) internal {
        storedNavUsd = currentNavUsd();
        referencePrice = price;
        perpAdapter.settlePnl(price);
        storedNavUsd = _settleFunding(storedNavUsd, price);
    }

    /// @notice Liquida o funding pendente do perp em wBTC e soma o valor
    ///         realizado ao NAV (chamado por `_settle`, em toda operação).
    /// @dev O funding só entra no NAV depois de liquidado (`settleFunding`),
    ///      que também zera o pendente no adapter. Somar o funding lido
    ///      (`pendingFundingUsd`) sem liquidar teria dois problemas: o NAV
    ///      contaria dinheiro que o vault não tem em wBTC (o resgate
    ///      pediria mais BTC do que o saldo) e o mesmo funding seria somado
    ///      de novo a cada rebalanceamento, porque nada o marcaria como
    ///      consumido. Funding pago que supera o NAV zera o NAV (floor em 0).
    ///      SEM HOLDERS (supply zero), o funding realizado NÃO vai para o NAV:
    ///      o resgate liquida o funding antes de pagar, então o funding
    ///      órfão só surge se ele acumular depois de um resgate total (com
    ///      o short fechado e sem novos holders); somá-lo a `storedNavUsd`
    ///      sem holders criaria NAV órfão e reabriria um short sem lastro —
    ///      e o próximo depositante capturaria esse valor de graça ao cunhar
    ///      a US$ 100 fixos (ex.: funding de US$ 9.000 após resgate total,
    ///      com BTC a US$ 45k, deixaria o NAV em US$ 9.000 e o próximo
    ///      depósito de 1 BTC cunharia 450 DOWN a US$ 120 efetivos, não
    ///      US$ 100).
    ///      Sem holders o funding pertence ao fundo de seguro, como as
    ///      taxas órfãs do resgate total: funding recebido entra em wBTC
    ///      no seguro; funding pago sai do seguro (o saldo do vault sem
    ///      holders é só o seguro, então é de lá que o adapter retira),
    ///      limitado ao saldo do seguro.
    function _settleFunding(uint256 nav, uint256 price) internal returns (uint256) {
        int256 funding = perpAdapter.settleFunding(price);
        if (funding == 0) return nav;
        if (down.totalSupply() == 0) {
            uint256 wbtcAmount = (uint256(funding > 0 ? funding : -funding) * 1e8) / (price * 1e10);
            if (funding > 0) {
                insuranceFundWBTC += wbtcAmount;
            } else if (wbtcAmount > 0) {
                insuranceFundWBTC = wbtcAmount >= insuranceFundWBTC ? 0 : insuranceFundWBTC - wbtcAmount;
            }
            emit OrphanedFundingSweptToInsurance(funding, wbtcAmount);
            return nav;
        }
        if (funding > 0) return nav + uint256(funding);
        uint256 owed = uint256(-funding);
        return owed >= nav ? 0 : nav - owed;
    }

    // ------------------------------------------------------------------ mint / burn
    /// @notice Deposita `wbtcAmount` (8 decimais) e cunha DOWN ao preço atual.
    /// @dev A taxa de mint é cobrada em DOWN (o usuário recebe menos DOWN).
    ///      No 1º depósito o preço é US$ 100: 1 BTC a US$ 90.000 cunha 900 DOWN.
    ///      Se o NAV zerou (BTC >= 2x P0 num só período), reverte `NavZero`:
    ///      o vault é terminal e não aceita novos depósitos.
    function deposit(uint256 wbtcAmount) external nonReentrant whenNotPaused returns (uint256 downMinted) {
        if (wbtcAmount == 0) revert ZeroAmount();
        uint256 price = _currentPrice(); // 8 decimais
        _settle(price);
        uint256 price18 = price * 1e10; // USD 18 decimais por BTC
        // usdValue (18 dec) = wbtcAmount (8 dec) * price18 / 1e8
        uint256 usdValue = (wbtcAmount * price18) / 1e8;
        uint256 pricePerDown = downPriceUsd();
        // NAV zerado (BTC >= 2x P0 no período): o vault é terminal.
        // Sem esta checagem, a divisão abaixo caía em pânico (divisão por
        // zero) em vez de reverter com erro claro.
        if (pricePerDown == 0) revert NavZero();
        uint256 grossDown = (usdValue * 1e18) / pricePerDown;
        uint256 fee = (grossDown * mintFeeBps) / BPS_DENOMINATOR;
        downMinted = grossDown - fee;
        if (downMinted == 0) revert InsufficientOutput();

        wbtc.safeTransferFrom(msg.sender, address(this), wbtcAmount);
        storedNavUsd += usdValue;
        down.mint(msg.sender, downMinted);
        // Mantém o short em 2x o NAV após o depósito.
        perpAdapter.adjustShort(SHORT_MULTIPLIER * storedNavUsd, price);
        emit Deposited(msg.sender, wbtcAmount, downMinted, fee);
    }

    /// @notice Queima `downAmount` e resgata em wBTC: NAV / preço do BTC.
    /// @dev A taxa de resgate é cobrada em wBTC (o usuário recebe menos BTC).
    ///      Exemplo (taxa zero): 900 DOWN após queda de 50% valem US$ 135.000
    ///      e resgatam 135.000 / 45.000 = 3 BTC; após alta de 50% valem
    ///      US$ 45.000 e resgatam 45.000 / 135.000 = 0,33 BTC.
    function redeem(uint256 downAmount) external nonReentrant whenNotPaused returns (uint256 wbtcOut) {
        if (downAmount == 0) revert ZeroAmount();
        uint256 price = _currentPrice(); // 8 decimais
        _settle(price);
        uint256 price18 = price * 1e10;
        uint256 pricePerDown = downPriceUsd();
        // usdValue (18 dec) = downAmount * pricePerDown / 1e18
        uint256 usdValue = (downAmount * pricePerDown) / 1e18;
        // wbtcOut (8 dec) = usdValue * 1e8 / price18
        uint256 grossWbtc = (usdValue * 1e8) / price18;
        uint256 fee = (grossWbtc * redeemFeeBps) / BPS_DENOMINATOR;
        wbtcOut = grossWbtc - fee;
        if (wbtcOut == 0) revert InsufficientOutput();

        // Queima antes de transferir (checks-effects-interactions).
        // A taxa fica no vault em wBTC e continua pertencendo aos demais
        // holders, então o NAV cai só pelo valor líquido resgatado.
        uint256 feeUsd = (fee * price18) / 1e8;
        down.burn(msg.sender, downAmount);
        storedNavUsd -= (usdValue - feeUsd);
        wbtc.safeTransfer(msg.sender, wbtcOut);
        // RESGATE TOTAL: se o supply zerou, o NAV restante é só taxa de
        // resgate acumulada (e poeira de arredondamento) sem nenhum holder.
        // Sem esta varredura, esse valor ficaria órfão em `storedNavUsd` e
        // o próximo depositante o capturaria de graça ao cunhar a US$ 100
        // fixos — ex.: resgate total com taxa de 0,10% deixa US$ 135 órfãos
        // e o preço/DOWN do novo ciclo iria a US$ 100,40 sem nenhum
        // movimento de mercado — e o short ficaria aberto a 2x desse NAV
        // sem nenhum holder. O valor vai para o fundo de seguro (para isso
        // servem as taxas) e o short fecha no `adjustShort(0)` abaixo.
        if (down.totalSupply() == 0) {
            uint256 balance = wbtc.balanceOf(address(this));
            uint256 leftover = balance > insuranceFundWBTC ? balance - insuranceFundWBTC : 0;
            if (leftover > 0) {
                insuranceFundWBTC += leftover;
                emit OrphanedFeesSweptToInsurance(leftover);
            }
            storedNavUsd = 0;
        }
        perpAdapter.adjustShort(SHORT_MULTIPLIER * storedNavUsd, price);
        emit Redeemed(msg.sender, downAmount, wbtcOut, fee);
    }

    // ------------------------------------------------------------------ rebalanceamento
    /// @notice Realiza o PnL do período, redefine a referência e reajusta o short.
    /// @dev Só o owner (no MVP; em produção, um keeper com permissão + timelock).
    ///      1x ao dia, ou de hora em hora em alta volatilidade. O PnL e o
    ///      funding pendente são liquidados em wBTC dentro de `_settle`
    ///      (o funding entra no NAV já realizado — ver `_settle`).
    ///      `nonReentrant` porque `_settle` move wBTC.
    function rebalance() external nonReentrant onlyOwner whenNotPaused {
        uint256 price = _currentPrice();
        uint256 oldReferencePrice = referencePrice;
        _settle(price);
        uint256 targetShort = SHORT_MULTIPLIER * storedNavUsd;
        perpAdapter.adjustShort(targetShort, price);
        emit Rebalanced(oldReferencePrice, price, storedNavUsd, targetShort);
    }

    // ------------------------------------------------------------------ admin / segurança
    function setFees(uint256 newMintFeeBps, uint256 newRedeemFeeBps) external onlyOwner {
        if (newMintFeeBps > MAX_FEE_BPS || newRedeemFeeBps > MAX_FEE_BPS) revert FeeTooHigh();
        mintFeeBps = newMintFeeBps;
        redeemFeeBps = newRedeemFeeBps;
        emit FeesSet(newMintFeeBps, newRedeemFeeBps);
    }

    /// @notice Deposita wBTC no fundo de seguro (sem cunhar DOWN).
    function depositInsurance(uint256 amount) external nonReentrant {
        if (amount == 0) revert ZeroAmount();
        wbtc.safeTransferFrom(msg.sender, address(this), amount);
        insuranceFundWBTC += amount;
        emit InsuranceDeposited(msg.sender, amount);
    }

    /// @notice Retira do fundo de seguro (só owner, só em emergência).
    function withdrawInsurance(address to, uint256 amount) external onlyOwner {
        require(amount <= insuranceFundWBTC, "saldo do seguro insuficiente");
        insuranceFundWBTC -= amount;
        wbtc.safeTransfer(to, amount);
        emit InsuranceWithdrawn(to, amount);
    }

    /// @notice Pausa depósitos, resgates e rebalanceamento (emergência).
    function pause() external onlyOwner {
        _pause();
    }

    function unpause() external onlyOwner {
        _unpause();
    }

    /// @notice Fecha o short e pausa (emergência extrema). Não resgata por si só.
    /// @dev `nonReentrant` porque `closeAll` agora liquida o PnL em wBTC.
    ///      Liquida primeiro (`_settle`): grava o NAV vivo e redefine a
    ///      referência para o preço atual antes de fechar o short, para
    ///      `storedNavUsd` não ficar defasado. Depois do fechamento o NAV
    ///      passa a ser o saldo em wBTC vezes o preço (ver `currentNavUsd`),
    ///      porque sem short aberto a fórmula linear não vale mais.
    ///      `_settle` liquida também o
    ///      funding pendente: sem isso, o funding acumulado ficaria preso
    ///      no adapter — com funding a receber, quem resgatasse antes do
    ///      próximo rebalanceamento perderia a sua parte (o NAV em modo
    ///      saldo não incluiria o funding); com funding a pagar, o resgate
    ///      pagaria a mais às custas da perp.
    ///      O funding só é zerado por `settleFunding`, então nenhum outro
    ///      caminho o realizaria depois do fechamento.
    ///      A pausa trava TUDO até o owner chamar `unpause()` — deposit,
    ///      redeem e rebalance revertem enquanto pausado, inclusive o resgate
    ///      (o short já está fechado, sem risco de mercado, mas o resgate
    ///      continua bloqueado). Só após o `unpause()` o primeiro deposit/
    ///      redeem/rebalance reabre o short a 2x o NAV (ver `currentNavUsd`).
    function emergencyCloseAndPause() external nonReentrant onlyOwner {
        uint256 price = _currentPrice();
        _settle(price);
        perpAdapter.closeAll(price);
        _pause();
    }
}
