// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title IPerpAdapter — interface plugável para a posição short perpétua
/// @notice O vault NÃO depende de uma perp específica. Qualquer adapter que
///         implemente esta interface pode ser plugado (GMX v2, Hyperliquid,
///         ou outro). No MVP só o MockPerpAdapter é funcional; o GMXAdapter
///         é um stub com TODOs explícitos (ver contracts/adapters/GMXAdapter.sol).
/// @dev Valores em USD com 18 decimais; preços com 8 decimais (padrão Chainlink).
interface IPerpAdapter {
    /// @notice Ajusta o short para `targetNotionalUsd` ao preço `currentPrice`.
    ///         Ao reajustar, o PnL acumulado é realizado (a entrada passa a ser
    ///         o preço atual), espelhando o rebalanceamento do vault.
    function adjustShort(uint256 targetNotionalUsd, uint256 currentPrice) external;

    /// @notice Fecha toda a posição short (usado em pausa de emergência).
    ///         Realiza o PnL pendente em wBTC com o vault antes de zerar,
    ///         como `settlePnl` (fechar sem liquidar descartaria o PnL e o
    ///         saldo do vault deixaria de acompanhar o NAV). Recebe o preço
    ///         atual para liquidar o PnL ao preço de mercado.
    /// @dev O funding pendente NÃO é liquidado aqui: o vault o liquida via
    ///      `settleFunding` dentro de `_settle`, antes de `closeAll` (ver
    ///      `emergencyCloseAndPause`), então um adapter real não deve
    ///      liquidar o funding de novo no fechamento — na perp real o
    ///      funding é acertado no fechamento da posição, e liquidá-lo duas
    ///      vezes pagaria/receberia em duplicidade.
    function closeAll(uint256 currentPrice) external;

    /// @return Nocional atual do short, em USD (18 decimais).
    function shortNotionalUsd() external view returns (uint256);

    /// @return Preço de entrada do short, com 8 decimais.
    function entryPrice() external view returns (uint256);

    /// @notice PnL não realizado do short ao preço `currentPrice`, em USD
    ///         (18 decimais, com sinal: positivo = lucro do short).
    function unrealizedPnlUsd(uint256 currentPrice) external view returns (int256);

    /// @notice Funding acumulado a receber (positivo) ou a pagar (negativo)
    ///         desde a última liquidação via `settleFunding`, em USD
    ///         (18 decimais, com sinal).
    /// @dev No MVP o mock devolve o valor configurado em testes (0 por
    ///      padrão); o adapter real deve ler o funding da perp. Só
    ///      `settleFunding` zera este acumulado — ler o valor sem liquidar
    ///      e somá-lo ao NAV contaria o mesmo funding a cada rebalanceamento.
    function pendingFundingUsd() external view returns (int256);

    /// @notice Realiza o funding acumulado do short e o liquida em wBTC com
    ///         o vault: funding recebido -> o adapter transfere wBTC ao
    ///         vault; funding pago -> o adapter retira wBTC do vault (o
    ///         vault aprova o adapter no construtor). Depois da liquidação
    ///         o funding pendente zera, para não ser somado ao NAV duas
    ///         vezes. O vault chama esta função em toda operação, via
    ///         `_settle()` (deposit, redeem, `rebalance()` e fechamento de
    ///         emergência), e soma o valor realizado ao NAV — o preço de
    ///         mint e de resgate precisa incluir o funding acumulado, senão
    ///         quem entra ou sai transfere valor com os holders antigos.
    /// @dev Sem esta liquidação, o funding lido no rebalanceamento seria
    ///      somado ao NAV sem lastro em wBTC — e somado de novo a cada
    ///      rebalanceamento, porque nada marcaria o funding como consumido.
    ///      É o mesmo problema que `settlePnl` resolve para o PnL: o saldo
    ///      em wBTC do vault precisa acompanhar o NAV, senão o resgate
    ///      pede mais wBTC do que o vault tem (ex.: funding de US$ 9.000
    ///      somado ao NAV de US$ 90.000 faz o resgate de 900 DOWN pedir
    ///      1,1 BTC com só 1 BTC no vault).
    /// @return fundingUsd Funding realizado, em USD 18 decimais (positivo = recebido).
    function settleFunding(uint256 currentPrice) external returns (int256 fundingUsd);

    /// @notice Realiza o PnL não realizado do short e o liquida em wBTC com
    ///         o vault: lucro -> o adapter transfere wBTC ao vault; prejuízo
    ///         -> o adapter retira wBTC do vault (o vault aprova o adapter
    ///         no construtor). Depois da liquidação a entrada passa a ser o
    ///         preço atual (PnL realizado = 0), como no rebalanceamento.
    /// @dev Sem esta liquidação o NAV da fórmula contaria o lucro do short,
    ///      mas o saldo em wBTC do vault não — e um resgate após queda do BTC
    ///      pediria mais wBTC do que o vault tem (ex.: 3 BTC de resgate com
    ///      só 1 BTC depositado). A liquidação faz o saldo do vault acompanhar
    ///      o NAV: saldo_em_BTC * P = NAV (a menos de taxas e arredondamento).
    /// @return pnlUsd PnL realizado, em USD 18 decimais (positivo = lucro).
    function settlePnl(uint256 currentPrice) external returns (int256 pnlUsd);
}
