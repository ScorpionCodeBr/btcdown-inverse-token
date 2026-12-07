# Roadmap — BTCDOWN Inverse

## Fase 0 — Esqueleto (esta entrega, concluída)

- Whitepaper, README e docs de arquitetura, economia, riscos e roadmap.
- Contratos: DOWN, vault, interfaces, MockPerpAdapter funcional,
  GMXAdapter como stub, mocks de oráculo e wBTC.
- Testes Foundry cobrindo mint, resgate, NAV após -50% e +50%,
  rebalanceamento, pausa e taxa.
- Simulação em Python com os 5 cenários, números verificados.
- Script de deploy Foundry (testnet/local, sem mainnet).

## Fase 1 — Endurecer o MVP (antes de qualquer testnet pública)

- [x] Instalar OpenZeppelin e rodar `forge build` e `forge test` —
  feito em 2026-12-07: Foundry 1.10.1 instalado, `forge build` OK,
  `forge test` com 28 testes e 0 falhas.
- [ ] Testes em fork da Arbitrum com wBTC e oráculo Chainlink reais.
- [x] Segunda fonte de preço (Pyth) e pausa automática se a divergência
  entre fontes passar de 1% — feito em 2026-12-07: o vault lê duas fontes
  (`oracle` + `secondaryOracle`), reverte `PriceDivergence` acima de 1%
  (limite estrito, 1% exato é aceito) e `StalePrice` se qualquer fonte
  ficar obsoleta; 4 testes novos, `forge test` com 35 testes e 0 falhas.
- [ ] Keeper descentralizado (Chainlink Automation ou Gelato) para o
  rebalanceamento diário, com limite de desvio de preço para rebalancear
  também fora do horário.
- [ ] Limites: depósito máximo por endereço no início, teto de NAV total,
  circuito de pausa por variação diária do BTC acima de um limiar.

## Fase 2 — Adapter real

- [ ] Implementar o GMXAdapter (TODOs listados em
  `contracts/adapters/GMXAdapter.sol`): ordens, leitura de posição,
  PnL com preço de marcação, funding, execução assíncrona.
- [ ] Alternativa Hyperliquid via adapter próprio, comparando taxas,
  liquidez e latência com o GMX.
- [ ] Testes de integração do adapter em fork, incluindo falha de execução
  de ordem e gap de preço.
- [ ] Decidir colateral: wBTC ou tBTC (ou os dois, com limite por tipo).

## Fase 3 — Segurança e governança

- [ ] Auditoria externa completa (vault, token, adapters) e correção dos
  achados; segunda auditoria após mudanças relevantes.
- [ ] Bug bounty.
- [ ] Governança com timelock: trocar owner por multisig, depois por DAO;
  taxas e parâmetros com atraso de execução.
- [ ] Prova de reservas on-chain pública e painel de NAV, short e funding.

## Fase 4 — Testnet pública e, só depois, mainnet

- [ ] Deploy em testnet da Arbitrum, com valores pequenos e monitoramento.
- [ ] Período de observação com rebalanceamentos reais e relatório público.
- [ ] Só avançar para mainnet se: adapter real testado em fork, auditoria
  concluída, governança com timelock ativa e limites de exposição definidos.
- [ ] Lançamento com teto de NAV baixo, aumentando gradualmente.

## O que este roadmap não promete

Não há data, retorno esperado, listagem em corretora, parceria ou auditoria
contratada. Cada fase só começa quando a anterior estiver verificada.
