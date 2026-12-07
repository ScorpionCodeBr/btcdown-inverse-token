// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../interfaces/IPerpAdapter.sol";

/// @title GMXAdapter — STUB (não implementado)
/// @notice TODO: implementar a integração real com GMX v2 antes de qualquer
///         uso fora de testes. Este contrato existe apenas para fixar a
///         interface e listar o trabalho que falta. TODAS as funções revertem.
///         Não usar com dinheiro real. Ver docs/ROADMAP.md (Fase 2).
/// @dev Itens a implementar:
///      TODO 1: guardar endereços do GMX v2 (Router, DataStore, ExchangeRouter,
///              mercado BTC/USD, token de colateral) no construtor.
///      TODO 2: `adjustShort` — abrir/aumentar/reduzir a posição short via
///              `ExchangeRouter.createOrder` (OrderType.MarketDecrease/Increase,
///              isLong = false), com slippage máximo e callback de execução.
///      TODO 3: `closeAll` — fechar a posição inteira via ordem de decrease.
///              Não liquidar o funding de novo no fechamento: o vault chama
///              `settleFunding` antes de `closeAll`, e na perp real o funding
///              já é acertado ao fechar a posição — liquidar duas vezes
///              pagaria/receberia em duplicidade (ver IPerpAdapter).
///      TODO 4: `shortNotionalUsd` / `entryPrice` — ler a posição no DataStore
///              (chaves de posição do GMX) e converter para USD 18 decimais.
///      TODO 5: `unrealizedPnlUsd` — calcular PnL com o preço de marcação do
///              GMX (não o preço do nosso oráculo, para não divergir).
///      TODO 6: `pendingFundingUsd` — ler o funding acumulado da posição.
///      TODO 7: tratar execução assíncrona do GMX (ordem criada != executada),
///              reentrância, e falha de execução (posição fica desbalanceada).
///      TODO 8: testes em fork da Arbitrum antes de qualquer deploy.
///      TODO 9: `settlePnl` — ao realizar o PnL, sacar o lucro da posição no
///              GMX para o vault (ou cobrir o prejuízo com o colateral), para
///              que o saldo em wBTC do vault acompanhe o NAV; sem isso o
///              resgate após queda do BTC não pode ser pago (ver IPerpAdapter).
///              `closeAll` recebe o preço atual e liquida antes de fechar.
///      TODO 10: `settleFunding` — liquidar o funding acumulado em wBTC com
///              o vault e zerar o pendente; somar o funding ao NAV sem
///              liquidá-lo contaria dinheiro sem lastro e o mesmo funding
///              seria somado de novo a cada rebalanceamento (ver IPerpAdapter).
///              O vault chama `settleFunding` em TODA operação (via `_settle`,
///              não só no rebalanceamento), então o adapter real precisa
///              suportar liquidações frequentes — no GMX v2 o funding é
///              acertado ao reduzir/fechar a posição, então realizar o
///              funding sem mexer no nocional do short exige desenho
///              próprio (ex.: diminuição mínima com reabertura imediata,
///              se a perp não oferecer acerto avulso).
contract GMXAdapter is IPerpAdapter {
    error NotImplemented();
    error ZeroAddress();

    // TODO 1: endereços do GMX v2 (preencher no construtor quando implementar).
    address public immutable vault;

    constructor(address vault_) {
        if (vault_ == address(0)) revert ZeroAddress();
        vault = vault_;
    }

    function adjustShort(uint256 /* targetNotionalUsd */, uint256 /* currentPrice */)
        external
        override
    {
        revert NotImplemented(); // TODO 2
    }

    function closeAll(uint256 /* currentPrice */) external override {
        revert NotImplemented(); // TODO 3
    }

    function shortNotionalUsd() external view override returns (uint256) {
        revert NotImplemented(); // TODO 4
    }

    function entryPrice() external view override returns (uint256) {
        revert NotImplemented(); // TODO 4
    }

    function unrealizedPnlUsd(uint256 /* currentPrice */)
        external
        view
        override
        returns (int256)
    {
        revert NotImplemented(); // TODO 5
    }

    function pendingFundingUsd() external view override returns (int256) {
        revert NotImplemented(); // TODO 6
    }

    function settlePnl(uint256 /* currentPrice */)
        external
        override
        returns (int256)
    {
        revert NotImplemented(); // TODO 9
    }

    function settleFunding(uint256 /* currentPrice */)
        external
        override
        returns (int256)
    {
        revert NotImplemented(); // TODO 10
    }
}
