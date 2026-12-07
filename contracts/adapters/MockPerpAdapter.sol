// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "../interfaces/IPerpAdapter.sol";

/// @title MockPerpAdapter — perp simulada para testes do vault
/// @notice Mantém um short virtual: `adjustShort` define o nocional e zera
///         o PnL (a entrada passa a ser o preço atual), como acontece quando
///         o vault realiza o PnL no rebalanceamento. `unrealizedPnlUsd`
///         calcula o PnL linear do short desde a entrada:
///         pnl = nocional * (entrada - atual) / entrada.
///         Funding: `setPendingFunding` configura o funding acumulado (só
///         para testes; 0 por padrão) e `settleFunding` o liquida em wBTC
///         e zera o pendente — o adapter real deve ler o funding da perp
///         e sacá-lo/pagá-lo de verdade. Apenas o vault pode chamar as
///         funções de escrita, exceto `setPendingFunding` (configuração
///         de teste); qualquer um pode ler.
/// @notice LIQUIDAÇÃO DO PNL (`settlePnl`): o mock é a contraparte do short e
///         precisa ter wBTC para pagar o lucro — os testes o financiam com
///         wBTC (ver `test/BTCDownVault.t.sol`). Lucro do short: o mock
///         transfere wBTC ao vault; prejuízo: o mock retira wBTC do vault
///         (o vault aprova o adapter no construtor). O prejuízo retirado é
///         limitado ao saldo do vault: além de 2x o preço de referência o
///         prejuízo do short superaria o colateral inteiro — na perp real a
///         posição teria sido liquidada antes — então o mock nunca deixa o
///         saldo do vault negativo. Sem esta liquidação o resgate após queda
///         do BTC pediria mais wBTC do que o vault tem (ver IPerpAdapter).
contract MockPerpAdapter is IPerpAdapter {
    using SafeERC20 for IERC20;

    address public immutable vault;
    IERC20 public immutable wbtc; // 8 decimais
    uint256 private _shortNotionalUsd; // 18 decimais
    uint256 private _entryPrice; // 8 decimais
    /// @notice Funding acumulado desde a última liquidação via
    ///         `settleFunding`, em USD 18 decimais (positivo = a receber).
    ///         Só para testes: `setPendingFunding` o configura.
    int256 private _pendingFundingUsd;

    error OnlyVault();
    error ZeroAddress();

    constructor(address vault_, address wbtc_) {
        if (vault_ == address(0) || wbtc_ == address(0)) revert ZeroAddress();
        vault = vault_;
        wbtc = IERC20(wbtc_);
    }

    modifier onlyVault() {
        if (msg.sender != vault) revert OnlyVault();
        _;
    }

    function adjustShort(uint256 targetNotionalUsd, uint256 currentPrice) external override onlyVault {
        _shortNotionalUsd = targetNotionalUsd;
        _entryPrice = currentPrice;
    }

    function closeAll(uint256 currentPrice) external override onlyVault {
        // Fecha a posição realizando o PnL pendente ao preço atual (senão o
        // lucro/prejuízo seria descartado e o saldo do vault deixaria de
        // acompanhar o NAV).
        _settlePnl(currentPrice);
        _shortNotionalUsd = 0;
        _entryPrice = 0;
    }

    function shortNotionalUsd() external view override returns (uint256) {
        return _shortNotionalUsd;
    }

    function entryPrice() external view override returns (uint256) {
        return _entryPrice;
    }

    function unrealizedPnlUsd(uint256 currentPrice) external view override returns (int256) {
        return _pnlUsd(currentPrice);
    }

    function _pnlUsd(uint256 currentPrice) internal view returns (int256) {
        if (_shortNotionalUsd == 0 || _entryPrice == 0) return 0;
        int256 diff = int256(_entryPrice) - int256(currentPrice);
        return (int256(_shortNotionalUsd) * diff) / int256(_entryPrice);
    }

    function pendingFundingUsd() external view override returns (int256) {
        return _pendingFundingUsd;
    }

    /// @notice Configura o funding acumulado (só para testes).
    function setPendingFunding(int256 fundingUsd) external {
        _pendingFundingUsd = fundingUsd;
    }

    /// @notice Realiza o funding acumulado e o liquida em wBTC com o vault,
    ///         zerando o pendente (para não ser somado ao NAV duas vezes).
    /// @dev Funding recebido: o mock transfere wBTC ao vault. Funding pago:
    ///      o mock retira wBTC do vault (via allowance dada pelo vault no
    ///      construtor), limitado ao saldo do vault — mesmo limite usado em
    ///      `settlePnl`, para não travar o rebalanceamento. O mock precisa
    ///      ter wBTC para pagar o funding recebido; os testes o financiam
    ///      com 10 BTC (ver `test/BTCDownVault.t.sol`).
    function settleFunding(uint256 currentPrice) external override onlyVault returns (int256 fundingUsd) {
        fundingUsd = _pendingFundingUsd;
        if (fundingUsd > 0) {
            uint256 wbtcAmount = (uint256(fundingUsd) * 1e8) / (currentPrice * 1e10);
            if (wbtcAmount > 0) wbtc.safeTransfer(vault, wbtcAmount);
        } else if (fundingUsd < 0) {
            uint256 wbtcAmount = (uint256(-fundingUsd) * 1e8) / (currentPrice * 1e10);
            uint256 vaultBalance = wbtc.balanceOf(vault);
            if (wbtcAmount > vaultBalance) wbtcAmount = vaultBalance;
            if (wbtcAmount > 0) wbtc.safeTransferFrom(vault, address(this), wbtcAmount);
        }
        _pendingFundingUsd = 0;
        return fundingUsd;
    }

    /// @notice Realiza o PnL do short e o liquida em wBTC com o vault.
    /// @dev Lucro: transfere wBTC do mock para o vault. Prejuízo: retira
    ///      wBTC do vault (via allowance dada pelo vault no construtor),
    ///      limitado ao saldo do vault (ver o aviso no cabeçalho).
    ///      Depois da liquidação a entrada passa a ser o preço atual.
    function settlePnl(uint256 currentPrice) external override onlyVault returns (int256 pnlUsd) {
        return _settlePnl(currentPrice);
    }

    function _settlePnl(uint256 currentPrice) internal returns (int256 pnlUsd) {
        pnlUsd = _pnlUsd(currentPrice);
        if (pnlUsd > 0) {
            // lucro em USD (18 dec) -> wBTC (8 dec): pnlUsd * 1e8 / preço18
            uint256 wbtcAmount = (uint256(pnlUsd) * 1e8) / (currentPrice * 1e10);
            if (wbtcAmount > 0) wbtc.safeTransfer(vault, wbtcAmount);
        } else if (pnlUsd < 0) {
            uint256 wbtcAmount = (uint256(-pnlUsd) * 1e8) / (currentPrice * 1e10);
            // O prejuízo nunca supera o saldo do vault (a posição teria sido
            // liquidada pela perp antes); limita para não reverter a
            // liquidação nem travar o fechamento de emergência.
            uint256 vaultBalance = wbtc.balanceOf(vault);
            if (wbtcAmount > vaultBalance) wbtcAmount = vaultBalance;
            if (wbtcAmount > 0) wbtc.safeTransferFrom(vault, address(this), wbtcAmount);
        }
        if (_shortNotionalUsd > 0) _entryPrice = currentPrice;
        return pnlUsd;
    }
}
