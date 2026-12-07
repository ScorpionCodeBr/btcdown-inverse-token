# Arquitetura — BTCDOWN Inverse

## Visão geral

O sistema tem 4 peças: o token DOWN, o vault, o oráculo e o adapter da perp.
O vault é o único que pode cunhar e queimar DOWN. O adapter é plugável: o
vault não sabe se o short está no GMX, na Hyperliquid ou num mock — ele só
chama `adjustShort`, `closeAll`, `settlePnl` e `settleFunding`, e lê
nocional, entrada e funding pendente.

```
Usuário --deposita wBTC--> Vault --cunhagem--> DOWN (ERC-20)
   ^                          |  (short 2x o NAV via adapter)
   |                          v
   +--resgata wBTC <--- Perp descentralizada (GMX v2 / Hyperliquid)
   Oráculo Chainlink/Pyth BTC/USD --> Vault (preço, rebalanceamento)
```

## Contratos

| Contrato | Papel |
|---|---|
| `contracts/BTCDown.sol` | ERC-20 DOWN, mint/burn só pelo vault. |
| `contracts/BTCDownVault.sol` | Núcleo: deposit/mint, burn/redeem, NAV, rebalance, pausa, taxas, seguro. |
| `contracts/interfaces/IOracle.sol` | Preço BTC/USD, 8 decimais, com frescor. O vault lê duas fontes (primária e secundária) e rejeita divergência maior que 1%. |
| `contracts/interfaces/IPerpAdapter.sol` | Interface plugável do short perpétuo. |
| `contracts/adapters/MockPerpAdapter.sol` | Perp simulada, funcional, para testes. |
| `contracts/adapters/GMXAdapter.sol` | Stub: todas as funções revertem, com TODOs. |
| `contracts/mocks/MockOracle.sol` | Oráculo controlável para testes. |
| `contracts/mocks/MockWBTC.sol` | wBTC falso, 8 decimais, para testes. |

## Fluxos

**Mint (deposit).** O usuário aprova wBTC e chama `deposit(amount)`. O vault
(1) liquida o PnL e o funding até o preço atual (`_settle`: grava o NAV
vivo e redefine a referência para o preço atual), (2) calcula o valor em USD
do depósito, (3) cunha DOWN ao preço atual menos a taxa de mint de 0,10%,
(4) soma o valor ao NAV armazenado e (5) ajusta o short para 2x o NAV.

**Resgate (redeem).** O usuário chama `redeem(downAmount)`. O vault liquida,
calcula o valor em USD, converte para wBTC ao preço atual menos a taxa de
resgate de 0,10%, queima o DOWN, transfere o wBTC e reajusta o short para 2x
o NAV restante. O resgate é sempre em BTC, nunca em dólar. A liquidação
inclui `settlePnl` e `settleFunding`: o lucro do short entra em wBTC no
vault antes do pagamento, para que o resgate possa ser pago (ver "Por que
liquidar o PnL em wBTC" abaixo), e o funding acumulado entra no NAV antes
de calcular o preço — sem isso, quem resgata escapa da sua parte do funding
a pagar, ou perde a sua parte do funding a receber (ver "Por que liquidar
o funding em todo deposit/redeem" abaixo). Se o resgate zerar o supply, o
NAV restante (taxa de resgate acumulada, sem nenhum holder) é varrido para
o fundo de seguro e o short é fechado — sem isso, o próximo depositante
capturaria as taxas dos antigos holders de graça ao cunhar a US$ 100 fixos.

**Rebalanceamento.** `rebalance()` (só owner no MVP) liquida o PnL e o
funding pendente do perp em wBTC (ambos dentro de `_settle`) e soma o valor
realizado ao NAV, redefine a referência para o preço atual e reajusta o
short para 2x o NAV. Cadência: 1x ao dia, ou de hora em hora em alta
volatilidade. O funding pendente zera na liquidação (`settleFunding`), para
o mesmo funding não ser somado ao NAV duas vezes — somá-lo sem liquidar
deixaria o NAV sem lastro em wBTC e contaria o mesmo valor a cada
rebalanceamento. Sem holders (supply zero), o funding realizado vai para o
fundo de seguro em vez do NAV: o funding órfão só surge se ele acumular
depois de um resgate total (o resgate liquida o funding antes de pagar),
e o próximo rebalanceamento ou fechamento o manda para o seguro — sem
isso, o próximo depositante capturaria esse valor de graça ao cunhar a
US$ 100 fixos.

## Por que liquidar em todo deposit/redeem

Sem a liquidação, um depósito feito depois de o preço se mover seria somado
ao NAV antigo na base errada e o NAV ficaria distorcido. Depois da liquidação
o fator (2 - P/P0) é 1, então somar ou subtrair o valor em USD é exato.
O mesmo vale para o resgate total: o NAV vivo é capturado antes da queima,
porque depois de queimar tudo o supply é zero.

## Por que liquidar o PnL em wBTC (`settlePnl`)

O NAV da fórmula já inclui o lucro ou prejuízo do short, mas o saldo em
wBTC do vault só acompanha o NAV se o PnL for liquidado de fato em wBTC.
Sem isso, um resgate após queda do BTC pediria mais wBTC do que o vault
tem: com 1 BTC depositado a US$ 90.000 e o BTC a US$ 45.000, o resgate de
900 DOWN vale US$ 135.000 = 3 BTC, mas o vault só teria 1 BTC — o resgate
reverteria por saldo insuficiente. Por isso `_settle()` chama
`perpAdapter.settlePnl(price)` em todo deposit, redeem e rebalanceamento:
o lucro do short entra em wBTC no vault e o prejuízo sai, e o saldo do
vault passa a acompanhar o NAV (saldo_em_BTC × P = NAV, a menos de taxas
e arredondamento). O prejuízo retirado é limitado ao saldo do vault —
além de 2x o preço de referência a posição teria sido liquidada pela perp
antes de o prejuízo superar o colateral. O `closeAll` (fechamento de
emergência) também liquida o PnL antes de zerar a posição, ao preço atual.
O vault aprova o adapter no construtor para a retirada do prejuízo; o
adapter é imutável e escolhido no deploy.

## Por que liquidar o funding em todo deposit/redeem

O funding do perp acumula continuamente entre operações, mas só entra no
NAV quando é liquidado em wBTC (`settleFunding`). Se deposit e redeem
liquidassem só o PnL, o preço de mint e de resgate excluiria o funding
acumulado — e quem entrasse ou saísse transferiria valor com os holders
antigos. Exemplo (1 BTC depositado a US$ 90.000, BTC a US$ 45k, funding de
US$ 9.000 a receber): sem liquidar o funding no depósito, 1 BTC cunharia
300 DOWN a US$ 150 (NAV de US$ 135.000) em vez de 281,25 DOWN a US$ 160
(NAV de US$ 144.000) — o depositante capturaria US$ 2.250 do funding (25%
dele, a sua parte pró-rata) quando ele fosse liquidado no rebalanceamento
seguinte. No sentido inverso, com funding de US$ 9.000 a pagar, um resgate
total sairia com 3 BTC em vez de 2,8 BTC, deixando a dívida para os
holders restantes (ou para ninguém, com supply zero). Por isso `_settle()`
liquida PnL e funding em toda operação — deposit, redeem, rebalanceamento
e fechamento de emergência — e o preço de mint/resgate sempre inclui o
funding acumulado. Custo do desenho: o adapter real precisa suportar
liquidações frequentes de funding (ver TODO 10 do GMXAdapter); no GMX v2
o funding é acertado ao reduzir a posição, então isso exige desenho próprio.
Entre operações, o NAV lido (`currentNavUsd`) ainda não inclui o funding
acumulado desde a última operação — ele só entra quando a próxima operação
o liquida.

## Escala e precisão

Preço do oráculo: 8 decimais. USD interno e preço do DOWN: 18 decimais.
wBTC: 8 decimais. Preço inicial de referência do DOWN: US$ 100.

## Segurança (MVP)

Pausable (depósitos, resgates e rebalanceamento travam na pausa),
ReentrancyGuard, Ownable, SafeERC20, checks-effects-interactions no resgate
(queima antes de transferir). Preço obsoleto (mais de 1 hora) reverte.
Emergência extrema: `emergencyCloseAndPause()` fecha o short e pausa.
O fechamento liquida antes (`_settle`, que liquida PnL e funding).
Depois do fechamento o NAV passa a ser o saldo em wBTC vezes o preço
(ver `currentNavUsd`), porque sem short aberto a fórmula linear não vale
mais — sem isso, o NAV seguiria a fórmula do short aberto e, se o preço
voltasse a subir, iria a zero com o vault cheio de BTC, travando os fundos.
O vault fica pausado até o owner chamar `unpause()` — enquanto pausado,
deposit, redeem e rebalance revertem, inclusive o resgate. Só após o
`unpause()` o primeiro deposit, redeem ou rebalance após o fechamento
grava esse NAV e reabre o short a 2x.

### Triagem dos warnings do `forge lint` (2026-12-07)

`forge build` emite warnings do linter (43 antes desta triagem). Os
corrigíveis foram corrigidos: `nonReentrant` passou a ser o primeiro
modifier em deposit, redeem, rebalance e `emergencyCloseAndPause`
(recomendação do OpenZeppelin e do linter — a trava de reentrância deve
engatar antes de qualquer outra checagem), e os construtores do
GMXAdapter e do MockPerpAdapter passaram a reverter `ZeroAddress` com
endereço zero (o construtor do vault já checava). Os restantes são
falsos positivos, triados um a um:

- `reentrancy-no-eth` / `reentrancy-events` (13): todas as funções que
  chamam o adapter têm `nonReentrant`, e o adapter é imutável e escolhido
  no deploy; a única chamada externa que move valor é para o adapter, o
  wBTC e o DOWN — nenhum deles é controlado pelo usuário. O linter não
  credita a trava; o risco real está coberto.
- `unsafe-typecast` (11): todos os casts são guardados por checagem de
  sinal (`funding > 0` / `< 0` antes de `uint256(funding)`) ou por
  domínio (preços com 8 decimais e nocionais em USD 18 decimais, muito
  abaixo de 2^255 antes de `int256`).
- `divide-before-multiply` (5): todas as expressões multiplicam antes
  de dividir (`(usdValue * 1e18) / pricePerDown`, taxas, conversões
  USD/wBTC); o único arredondamento é o floor final, em poeira de 1 wei,
  já tratado pela varredura de resgate total.
- `block-timestamp` (3): as comparações são a checagem de frescor do preço
  (`MAX_PRICE_AGE` = 1 hora) nas duas fontes — a terceira é a do oráculo
  secundário, implementado em 2026-12-07; manipulação de timestamp por
  validador é da ordem de segundos, não de horas.
- `arbitrary-send-erc20` (2, mock): o `transferFrom` usa `from = vault`
  (imutável, fixo), não um endereço arbitrário — é o desenho da
  liquidação de prejuízo, com allowance dada pelo vault no construtor.
- `missing-events-arithmetic` (3, mock): `_shortNotionalUsd` /
  `_entryPrice` são estado interno de um mock de teste; o adapter real
  emite os eventos da própria perp.
- `unused-return` (1): o retorno de `settlePnl` em `_settle` não é usado
  de propósito — o PnL já está refletido na fórmula do NAV
  (`storedNavUsd = currentNavUsd()`); o que importa na chamada é a
  movimentação de wBTC, não o valor devolvido.

## Decisões adiadas (não inventadas aqui)

Adapter real GMX/Hyperliquid, keeper descentralizado para o rebalanceamento,
governança com timelock e auditoria. TWAP ou média de preço no oráculo
também está adiado: hoje o vault usa o preço spot da fonte primária, com
frescor de 1 hora e divergência máxima de 1% entre as duas fontes (ver
`docs/RISKS.md` §4). Ver `docs/ROADMAP.md`.
