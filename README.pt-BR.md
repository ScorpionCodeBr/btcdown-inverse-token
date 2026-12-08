# BTCDOWN Inverse (DOWN)

**O short de bitcoin que cabe na sua carteira.**

Apostar na alta do bitcoin é fácil: você compra e guarda. Apostar na queda
não é: precisa de conta em corretora, margem, funding e medo de liquidação
no meio da noite. Quase ninguém sabe shortear bitcoin — e não deveria
precisar saber.

O DOWN resolve isso transformando o short num token. Você compra DOWN,
guarda na sua própria carteira como qualquer cripto, em autocustódia, e
o vault faz o short por você. Sobe quando o BTC cai, cai quando o BTC
sobe, com alvo de -1x o retorno diário do BTC. Lastreado em BTC
(wBTC/tBTC) num vault, com resgate sempre em BTC.

**Status: MVP educacional, não auditado. Não faça deploy em mainnet e não
use dinheiro real.**

**Disclaimer: acreditamos no poder do bitcoin. A ideia do BTCDOWN não é
torcer pela queda do bitcoin — é aproveitar a janela de queda para formar
caixa e comprar bitcoin na baixa, assim que a ascensão for percebida. Ou
seja: usamos as quedas para aumentar o estoque de bitcoin.**

## Por que isso importa

| | Short na corretora | DOWN |
|---|---|---|
| Onde fica a posição | Conta na corretora | Sua carteira |
| Quem pode congelar | A corretora | Ninguém, é um ERC-20 |
| Margem e liquidação | Você gerencia | O vault gerencia |
| Precisa de conta | Sim | Não, só uma carteira |
| Transferível | Não | Sim, como qualquer token |

Você não precisa saber operar perpétuo para carregar uma tese de queda.
E pode carregar essa tese por semanas ou meses sem operar todo dia:
numa queda constante o token compõe a favor — BTC -10% ao dia por 10 dias
leva o NAV a +159,37% na simulação. Mas seja honesto com você mesmo:
em mercado lateral e volátil ele tem decay (-8,77% em 10 dias no cenário
simulado, mesmo com o BTC terminando no mesmo preço), e se o BTC subir
muito o DOWN pode ir a zero. É aposta, não poupança — e os números ruins
estão neste repo junto com os bons.

## Quer ajudar a construir? Este projeto precisa de você

Este é um MVP aberto, no começo — e é justamente por isso que ajudar
agora faz diferença. Quem contribuir agora não está só corrigindo um
detalhe: está decidindo como o primeiro token inverso de bitcoin com
autocustódia vai funcionar.

O que mais falta, e onde sua ajuda muda o jogo:

- **O adapter real (o maior gap):** hoje a GMX é só um stub. Implementar
  o adapter GMX v2 ou Hyperliquid é o passo que tira o projeto do papel.
- **Rodar e endurecer os testes:** os testes Foundry foram executados
  pela primeira vez em 2026-12-07 (Foundry 1.10.1): 95 testes, 0 falhas,
  mais 2 testes de fork na Arbitrum (wBTC real + preço real do Chainlink;
  o segundo cobre o resgate após queda de 50% com wBTC real;
  pulados sem `ARBITRUM_RPC_URL`, passam com ele).
- **Keeper de rebalanceamento:** feito em 2026-12-08 — keeper descentralizado
  (Chainlink Automation ou Gelato) via `setKeeper`, com gatilho de 1 dia ou
  desvio de preço acima de 5%. A segunda fonte
  de preço (Pyth) já existe: o vault reverte se as fontes divergirem
  mais de 1%.
- **Revisão de segurança:** ler o vault com olhar crítico, achar falha,
  propor correção. Auditoria externa ainda não existe — sua revisão conta.

Você não precisa ser especialista em tudo. Sabe Solidity, DeFi, oráculos,
testes ou simulação? Tem uma tarefa para você. Comece por aqui: rode
`python3 simulation/simulate.py`, depois `forge test`, abra uma issue
com o que achou ou mande um PR. Discussão técnica é bem-vinda, e
crítica ao modelo também — se a matemática estiver errada, é melhor
descobrir agora, em público, do que depois.

O projeto é aberto, sem dono escondido e sem promessa de retorno.
Quem ajuda constrói reputação num problema real e difícil: como fazer
um inverso de bitcoin que qualquer pessoa consiga guardar na carteira.

## Como funciona em 1 parágrafo

Você deposita BTC no vault e recebe DOWN. O vault usa esse BTC como margem
para manter um short perpétuo de 2x o NAV — precisa ser 2x, e não 1x,
porque o colateral em BTC já é long 1x, então o neto é +1 - 2 = -1. O preço
do DOWN é o NAV do vault dividido pelo supply, e o resgate é sempre em BTC:
queima DOWN e recebe NAV dividido pelo preço do BTC. A cada liquidação o
PnL do short e o funding acumulado são liquidados em wBTC no vault
(`settlePnl` e `settleFunding`), para que o saldo do vault acompanhe o
NAV, o resgate possa ser pago e o preço de mint/resgate inclua o funding.
Todo dia o vault rebalanceia: realiza o PnL, redefine o preço de
referência e reajusta o short para 2x o NAV. Guardar BTC parado não
geraria ganho com a queda — por isso o lastro trabalha como margem
de short.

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

Imprime os 7 cenários (queda de 50%, alta de 50%, lateral volátil, queda
prolongada, alta prolongada, alta de 100% em um dia — NAV zero, lateral volátil com funding de −10 bps/dia) e salva `simulation/results.csv`. O script
verifica no fim se os cenários 1 e 2 batem com o exemplo de referência, se o cenário 6 zera o NAV, e se o cenário 7 termina abaixo do cenário 3 com os números esperados.

Resultado verificado: queda de 50% => NAV US$ 135.000, DOWN US$ 150,
resgate 3 BTC; alta de 50% => NAV US$ 45.000, DOWN US$ 50, resgate
0,33 BTC; lateral volátil por 10 dias => NAV -8,77%; alta de 100% em um dia
=> NAV US$ 0, DOWN US$ 0, resgate 0 BTC (vault terminal); lateral volátil com funding de -10 bps/dia
=> NAV -10,60%, DOWN US$ 89,40, resgate 0,8940 BTC.

## Como rodar os testes (Foundry)

```bash
forge install OpenZeppelin/openzeppelin-contracts@v5.0.2
forge test
```

Os testes cobrem mint (1 BTC => 900 DOWN), resgate após queda de 50%
(3 BTC) e após alta de 50% (0,33 BTC), NAV após -50% e +50%,
rebalanceamento, pausa e taxa de 0,10% (taxa acima de 10 bps reverte `FeeTooHigh`, 10 bps exatos são aceitos e 0 é permitido — o piso de 0,05% é política, não é imposto em código), além de liquidação de PnL e
funding em wBTC (inclusive funding liquidado em todo deposit e redeem),
NAV após fechamento de emergência, resgate total e funding órfão, e a
segunda fonte de preço (divergência acima de 1% reverte, 1% exato é
aceito, fonte secundária obsoleta reverte, timestamp no futuro é tratado
como obsoleto, preço zero de qualquer fonte reverte com `ZeroPrice`), as guardas do próprio oráculo (um feed com decimais diferentes de 8 reverte `WrongDecimals` no construtor, e uma resposta zero ou negativa reverte `InvalidAnswer` em vez de ser convertida para um uint256 enorme) e reconciliação do fundo de seguro quando o NAV zera, o resgate queimando DOWN direto do saldo de quem resgata (sem transferência nem allowance de DOWN para o vault), os limites de exposição (um depósito único acima de `maxDepositUsd` reverte `DepositTooLarge`, um depósito que levaria o NAV acima de `navCapUsd` reverte `NavCapExceeded`, os limites exatos são aceitos e baixar os tetos nunca bloqueia um resgate) e o keeper (só o owner ou o keeper definido com `setKeeper` pode rebalancear, `rebalanceNeeded()` é verdadeiro após 1 dia ou com desvio de preço acima de 5% — 5% exatos não bastam — `checkUpkeep` nunca reverte com preço obsoleto, e um depósito reseta o timer de 1 dia), o circuit-breaker (um depósito reverte `CircuitBreakerTripped` enquanto o preço se moveu mais de 15% da referência — 15% exatos não disparam — resgates nunca são bloqueados por ele, e um rebalanceamento limpa o gatilho), e um resgate que pagaria zero wBTC reverte `InsufficientOutput` em vez de queimar DOWN por nada, e as guardas de endereço zero (os construtores do vault e do oráculo revertem `ZeroAddress` com endereço zero, e sacar mais do que o fundo de seguro tem reverte `InsufficientInsuranceBalance`), e o controle de acesso do token (mint/burn só pelo vault revertem `OnlyVault`, `setVault` só pelo owner e revertendo `ZeroAddress` com endereço zero, e travado após o primeiro set — um segundo set reverte `VaultAlreadySet`).
Executados pela primeira vez em 2026-12-07 com Foundry 1.10.1,
OpenZeppelin 5.0.2 e forge-std 1.9.4: **95 testes, 0 falhas, mais 2 testes
de fork** (wBTC real + preço real do Chainlink na Arbitrum; o segundo cobre
o resgate após queda de 50% com wBTC real — deposita 1 wBTC, o preço cai
pela metade, resgata 3 BTC; pulados sem `ARBITRUM_RPC_URL`, passam com ele).
Dependências em `lib/` (via `forge install`, ignoradas pelo git).

## Deploy (testnet/local, nunca mainnet)

```bash
export WBTC=<endereco> ORACLE=<endereco> ORACLE_SECONDARY=<endereco>
# Opcional: KEEPER=<endereco> MAX_DEPOSIT_USD=<US$ inteiros> NAV_CAP_USD=<US$ inteiros>
forge script script/Deploy.s.sol --rpc-url <url> --broadcast
```

Sem `PERP_ADAPTER`, o deploy usa o MockPerpAdapter. Sem `KEEPER` / os limites, o deploy deixa o keeper sem definir (só o owner rebalanceia) e o vault sem teto — os valores de lançamento são decisão de governança, não default do script.

## Avisos de risco

- O DOWN pode ir a zero se o BTC subir muito.
- Decay de volatilidade em mercado lateral: -8,77% em 10 dias no cenário
  simulado.
- Funding negativo do perp corrói o NAV.
- Contratos não auditados, owner centralizado no MVP, adapter real (GMX /
  Hyperliquid) ainda é stub.
- Leia `docs/RISKS.md` antes de qualquer uso.
