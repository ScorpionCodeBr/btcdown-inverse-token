# BTCDOWN Inverse (DOWN)

Token inverso ao bitcoin: sobe quando o BTC cai e cai quando o BTC sobe,
com alvo de -1x o retorno diário do BTC. Lastreado em BTC (wBTC/tBTC) num
vault, com resgate sempre em BTC.

**Status: MVP educacional, não auditado. Não faça deploy em mainnet e não
use dinheiro real.**

## Como funciona em 1 parágrafo

Você deposita BTC no vault e recebe DOWN. O vault usa esse BTC como margem
para manter um short perpétuo de 2x o NAV — precisa ser 2x, e não 1x,
porque o colateral em BTC já é long 1x, então o neto é +1 - 2 = -1. O preço
do DOWN é o NAV do vault dividido pelo supply, e o resgate é sempre em BTC:
queima DOWN e recebe NAV dividido pelo preço do BTC. Todo dia o vault
rebalanceia: realiza o PnL, redefine o preço de referência e reajusta o
short para 2x o NAV. Guardar BTC parado não geraria ganho com a queda —
por isso o lastro trabalha como margem de short.

## Exemplo numérico

Depósito de 1 BTC a US$ 90.000 cunha 900 DOWN a US$ 100 (NAV de US$ 90.000).

| BTC | NAV | DOWN | Resgate |
|---|---|---|---|
| US$ 90.000 | US$ 90.000 | US$ 100 | 1 BTC |
| US$ 45.000 (-50%) | US$ 135.000 | US$ 150 | 3 BTC |
| US$ 135.000 (+50%) | US$ 45.000 | US$ 50 | 0,33 BTC |

Se o BTC dobrasse num só período sem rebalanceamento, o NAV zeraria. Com
rebalanceamento diário isso não acontece de uma vez, mas o token tem decay
de volatilidade: com o BTC lateral e oscilando 10% por 10 dias, o NAV cai
8,77% mesmo com o BTC terminando no mesmo preço. Detalhes e fórmulas em
`WHITEPAPER.md` e `docs/ECONOMICS.md`.

## Estrutura do repo

```
README.md                  este arquivo
WHITEPAPER.md              whitepaper completo
docs/
  ARCHITECTURE.md          arquitetura e fluxos
  ECONOMICS.md             fórmulas, taxas, funding, decay
  RISKS.md                 riscos, sem atalho
  ROADMAP.md               fases 0 a 4
contracts/
  BTCDown.sol              ERC-20 DOWN (mint/burn só pelo vault)
  BTCDownVault.sol         núcleo: deposit, redeem, NAV, rebalance, pausa
  interfaces/              IOracle, IPerpAdapter
  adapters/
    MockPerpAdapter.sol    perp simulada, funcional, para testes
    GMXAdapter.sol         STUB — todas as funções revertem (TODO)
  mocks/                   MockOracle, MockWBTC (só para testes)
test/
  BTCDownVault.t.sol       testes Foundry
script/
  Deploy.s.sol             deploy Foundry (testnet/local)
simulation/
  simulate.py              simulação do NAV -1x (só stdlib)
  README.md                como rodar
  results.csv              saída da simulação (gerado)
foundry.toml  .gitignore  LICENSE (MIT)
```

## Como rodar a simulação

```bash
python3 simulation/simulate.py
```

Imprime os 5 cenários (queda de 50%, alta de 50%, lateral volátil, queda
prolongada, alta prolongada) e salva `simulation/results.csv`. O script
verifica no fim se os cenários 1 e 2 batem com o exemplo de referência.

Resultado verificado: queda de 50% => NAV US$ 135.000, DOWN US$ 150,
resgate 3 BTC; alta de 50% => NAV US$ 45.000, DOWN US$ 50, resgate
0,33 BTC; lateral volátil por 10 dias => NAV -8,77%.

## Como rodar os testes (Foundry)

```bash
forge install OpenZeppelin/openzeppelin-contracts@v5.0.2
forge test
```

Os testes cobrem mint (1 BTC => 900 DOWN), resgate após queda de 50%
(3 BTC) e após alta de 50% (0,33 BTC), NAV após -50% e +50%,
rebalanceamento, pausa e taxa de 0,10%. Atenção: o `forge` não estava
instalado nesta máquina, então os testes foram escritos e revisados, mas
não executados aqui — rode `forge test` antes de confiar neles.

## Deploy (testnet/local, nunca mainnet)

```bash
export WBTC=<endereco> ORACLE=<endereco>
forge script script/Deploy.s.sol --rpc-url <url> --broadcast
```

Sem `PERP_ADAPTER`, o deploy usa o MockPerpAdapter.

## Avisos de risco

- O DOWN pode ir a zero se o BTC subir muito.
- Decay de volatilidade em mercado lateral: -8,77% em 10 dias no cenário
  simulado.
- Funding negativo do perp corrói o NAV.
- Contratos não auditados, owner centralizado no MVP, adapter real (GMX /
  Hyperliquid) ainda é stub.
- Leia `docs/RISKS.md` antes de qualquer uso.
