# BTCDOWN Inverse (DOWN) — Whitepaper

**Versão:** 0.1 (esqueleto / MVP educacional)
**Data:** 7 de dezembro de 2026
**Rede sugerida:** Arbitrum
**Status:** não auditado, sem deploy em mainnet, sem auditoria e sem
parceria. Não é recomendação de investimento e não promete retorno.

## 1. Resumo

O BTCDOWN Inverse é um token ERC-20 chamado DOWN que aposta na queda do
bitcoin: ele sobe quando o BTC cai e cai quando o BTC sobe, com alvo de -1x
o retorno diário do BTC. O DOWN é lastreado em bitcoin — o usuário deposita
wBTC ou tBTC num vault e recebe DOWN, e o resgate é sempre em BTC: queima
DOWN e recebe NAV dividido pelo preço do BTC.

O preço inicial de referência é US$ 100 por DOWN quando o BTC está a
US$ 90.000. O supply é elástico: DOWN só é cunhado no depósito e só é
queimado no resgate.

**Disclaimer: acreditamos no poder do bitcoin. A ideia do BTCDOWN não é
torcer pela queda do bitcoin — é aproveitar a janela de queda para formar
caixa e comprar bitcoin na baixa, assim que a ascensão for percebida. Ou
seja: usamos as quedas para aumentar o estoque de bitcoin. O resgate do
DOWN é sempre em BTC, então o ganho da queda volta em bitcoin.**

## 2. Problema

Quem acredita que o bitcoin vai cair tem poucas formas simples de apostar
nisso dentro do mundo cripto. Abrir short numa perp exige conta, margem,
gestão de liquidação e pagamento de funding. Tokens inversos alavancados
existiram em corretoras centralizadas — o BTCDOWN da Binance, por exemplo,
foi deslistado em 28 de fevereiro de 2024 — e não existe uma criptomoeda
nativa inversamente proporcional ao bitcoin: nenhuma altcoin tem correlação
-1 confiável com o BTC, e stablecoins não ganham com a queda, só ficam
paradas. O DOWN tenta ser essa aposta, de forma transparente e on-chain:
um token que qualquer carteira pode deter, com lastro e preço verificáveis.

## 3. O paradoxo do lastro

Guardar BTC parado num cofre não gera ganho em dólar quando o BTC cai,
porque o lastro também caiu. Um token 100% lastreado em BTC parado só pode
replicar o BTC, nunca invertê-lo. Para o token ganhar em dólar com a queda,
o lastro precisa ser usado como margem para abrir um short.

É por isso que o vault do DOWN não guarda o BTC parado: ele usa o BTC como
garantia para manter uma posição short perpétua. O lastro continua sendo
BTC — o resgate é em BTC e as reservas são auditáveis on-chain — mas o
valor do token vem da combinação entre o colateral e o short.

## 4. Modelo matemático

O colateral em BTC já é uma posição long de 1x. Para o neto ser -1x, o
vault mantém um short de 2x o NAV:

```
net = +1 (long do colateral) - 2 (short) = -1
```

Generalização: para um alvo inverso de -Lx, o short necessário é
(1 + L) vezes o NAV. Para -1x, 2x o NAV. Para -2x, 3x o NAV. Este projeto
implementa só -1x.

Entre rebalanceamentos, com P0 igual ao preço de referência do período,
NAV0 igual ao NAV no início do período e P igual ao preço atual:

```
NAV(P) = NAV0 * (2 - P / P0)
preço_DOWN = NAV / supply
resgate_em_BTC = NAV / P
```

A fórmula vem da conta do vault em dólares: NAV é o valor do BTC em cofre
mais o lucro do short. Com 1 BTC de colateral e short de 2 BTC,
NAV = P + 2*(P0 - P) = 2*P0 - P. Na escala do exemplo, NAV0 = P0, então
NAV(P) = NAV0 * (2 - P/P0).

Se P chegar a 2*P0 num só período, o NAV vai a zero. É o limite do modelo
linear — ver seção 9. Depois que o NAV zera, o vault é terminal: novos
depósitos revertem com erro explícito (`NavZero`) e o DOWN não volta a
valer nada. Não há "revival" com dinheiro novo — aceitar um depósito
depois do zero faria os DOWN antigos, que valem zero, voltarem a valer
algo às custas do novo depositante. Só um vault novo reinicia o token.

## 5. Exemplo numérico

Depósito inicial: 1 BTC a US$ 90.000, cunhando 900 DOWN a US$ 100 cada.
NAV inicial: US$ 90.000. Taxas zeradas neste exemplo; com a taxa padrão de
0,10% os valores seriam ligeiramente menores.

| BTC | NAV | DOWN | Resgate de 900 DOWN |
|---|---|---|---|
| US$ 90.000 (início) | US$ 90.000 | US$ 100 | 1 BTC |
| US$ 45.000 (-50%) | US$ 135.000 | US$ 150 | 3 BTC |
| US$ 135.000 (+50%) | US$ 45.000 | US$ 50 | 0,33 BTC |
| US$ 180.000 (+100% num só período) | US$ 0 | US$ 0 | 0 BTC |

Na queda de 50%, o DOWN ganha 50% em dólar e o resgate triplica em BTC,
porque o token vale mais em dólar e o BTC vale menos. Na alta de 50%, o
processo é simétrico ao contrário.

## 6. Mint e resgate

**Mint (deposit).** O usuário aprova wBTC e chama `deposit(amount)`. O vault
liquida o PnL até o preço atual, calcula o valor em USD do depósito, cunha
DOWN ao preço atual menos a taxa de mint e soma o valor ao NAV. Depois,
reajusta o short para 2x o NAV.

**Resgate (redeem).** O usuário chama `redeem(downAmount)`. O vault liquida
o PnL, calcula o valor em USD, converte para wBTC ao preço atual menos a
taxa de resgate, queima o DOWN, transfere o wBTC e reajusta o short para 2x
o NAV restante.

**Resgate total.** Se o resgate zerar o supply, o NAV restante é só taxa de
resgate acumulada (e poeira de arredondamento) sem nenhum holder — por
exemplo, US$ 135 após resgatar tudo com taxa de 0,10%. Esse valor é varrido
para o fundo de seguro e o short é fechado, para que o próximo depositante
não capture as taxas dos antigos holders de graça ao cunhar a US$ 100 fixos
(sem a varredura, o preço/DOWN do novo ciclo iria a US$ 100,40 sem nenhum
movimento de mercado) e para que não fique um short aberto sem holders.
O novo ciclo começa limpo, a US$ 100 por DOWN.

A liquidação antes de cada mint e resgate é essencial: sem ela, um depósito
feito depois de o preço se mover seria somado ao NAV antigo na base errada
e o NAV ficaria distorcido. Depois da liquidação, o fator (2 - P/P0) é 1,
então somar ou subtrair o valor em USD é exato. O NAV vivo também é
capturado antes da queima no resgate total, porque depois de queimar tudo
o supply é zero. A liquidação inclui `settlePnl`: o lucro ou prejuízo do
short é liquidado em wBTC com o vault, para que o saldo em wBTC do vault
acompanhe o NAV e o resgate possa ser pago — sem isso, o resgate de 900
DOWN após queda de 50% pediria 3 BTC com só 1 BTC depositado no vault
(ver `docs/ARCHITECTURE.md`). A liquidação inclui também `settleFunding`:
o funding acumulado entra no NAV antes de calcular o preço de mint ou de
resgate — sem isso, quem entra ou sai transfere valor com os holders
antigos (ex.: com funding de US$ 9.000 a receber e NAV de US$ 135.000,
um depósito de 1 BTC cunharia 300 DOWN a US$ 150 em vez de 281,25 DOWN
a US$ 160, capturando US$ 2.250 do funding alheio).

## 7. Rebalanceamento

O rebalanceamento realiza o PnL do período, redefine P0 para o preço atual
e reajusta o short para 2x o NAV. Cadência: 1x ao dia, ou de hora em hora em
alta volatilidade. Ele também liquida o funding pendente do perp em wBTC
(`settleFunding`) e soma o valor realizado ao NAV; o pendente zera na
liquidação, para o mesmo funding não ser contado duas vezes. Somar o
funding ao NAV sem liquidá-lo em wBTC deixaria o NAV sem lastro — o
resgate pediria mais BTC do que o vault tem — e o funding seria somado de
novo a cada rebalanceamento, porque nada o marcaria como consumido. O
funding é liquidado em toda operação do vault (deposit, redeem,
rebalanceamento e fechamento de emergência), não só no rebalanceamento —
o preço de mint e de resgate precisa incluir o funding acumulado (ver §6).

Sem holders (supply zero), o funding realizado não vai para o NAV: o
resgate liquida o funding antes de pagar, então o funding órfão só surge
se ele acumular depois do resgate total (short fechado, sem novos holders)
— nesse caso o próximo rebalanceamento ou fechamento de emergência o manda
para o fundo de seguro (recebido entra em wBTC; pago sai do seguro,
limitado ao saldo dele), como as taxas órfãs do resgate total. Sem essa
regra, somar o funding a `storedNavUsd` sem holders criaria NAV órfão e
o próximo depositante capturaria esse valor de graça ao cunhar a US$ 100
fixos (ex.: funding de US$ 9.000 com BTC a US$ 45k deixaria o preço/DOWN
do novo ciclo em US$ 120, não US$ 100).

O rebalanceamento evita que uma alta acumulada do BTC zere o vault de uma
vez, mas cobra o decay de volatilidade: o retorno do DOWN é -1x por dia,
não -1x no período total. Simulação (`python3 simulation/simulate.py`):

- **BTC lateral volátil por 10 dias** (oscilando +10% e -9,09%, terminando
  em US$ 90.000, variação de 0%): o NAV cai 8,77%, o DOWN vai de US$ 100
  para US$ 91,23 e o resgate para 0,9123 BTC. Cada ciclo de 2 dias
  multiplica o NAV por 0,9818.
- **Queda prolongada** (BTC -10% ao dia por 10 dias, para US$ 31.381,06,
  -65,13%): o NAV sobe 159,37% para US$ 233.436,82, o DOWN vai a US$ 259,37
  e o resgate a 7,4388 BTC.
- **Alta prolongada** (BTC +60% ao dia por 2 dias, para US$ 230.400,
  +156%): o NAV cai 84% para US$ 14.400, o DOWN vai a US$ 16 e o resgate
  a 0,0625 BTC. Sem rebalanceamento o NAV teria zerado; com ele, não zera,
  mas a perda é grande.

## 8. Oráculo, taxas e funding

**Oráculo.** Duas fontes de preço BTC/USD: primária Chainlink e secundária
Pyth em produção. O vault rejeita preço com mais de 1 hora em qualquer uma
das fontes e reverte (`PriceDivergence`) se as fontes divergirem mais de
1% — o limite é estrito, divergência de exatamente 1% é aceita. A rejeição
é fail-closed: enquanto divergirem, toda operação e toda leitura de preço
reverte, o equivalente a uma pausa, e se recupera sozinha quando as fontes
voltam a concordar, sem ação do owner. O preço usado é sempre o da fonte
primária. Em produção o oráculo nunca é um preço definido manualmente; o
`MockOracle` existe só para testes (nos testes, duas instâncias do mock
fazem o papel das duas fontes).

**Taxas.** Mint: 0,10% (10 bps), cobrada em DOWN. Resgate: 0,10% (10 bps),
cobrada em wBTC. Faixa do projeto: 0,05% a 0,10%; o máximo permitido pelo
contrato é 10 bps. Não há taxa de performance no MVP. As taxas existem
para pagar o rebalanceamento e dificultar arbitragem contra o oráculo.

**Funding.** O funding pago ou recebido pelo short é liquidado em wBTC em
toda operação do vault — deposit, redeem, rebalanceamento e fechamento de
emergência (`settleFunding`, dentro de `_settle`) — e o valor realizado é
somado ao NAV, exceto sem holders (supply zero), quando o funding vai para
o fundo de seguro em vez do NAV, para não criar NAV órfão que o próximo
depositante capturaria de graça. Funding positivo (short recebe) ajuda o
DOWN; funding negativo prolongado corrói o NAV mesmo com o BTC parado.

## 9. Limites honestos

Um inverso puro do tipo preço igual a 1 dividido pelo preço do BTC é
impossível de lastrear com BTC finito: se o BTC fosse a zero, o token teria
que valer infinito. O modelo linear com rebalanceamento diário é o máximo
honesto: -1x por dia, com upside limitado e decay em mercado lateral.

O DOWN não é stablecoin, não é investimento com retorno prometido, não tem
lastro em dólar e não protege contra alta do BTC — ele perde com a alta do
BTC, por desenho. Quem compra DOWN está apostando na queda do bitcoin, e
pode perder tudo se o BTC subir muito.

## 10. Riscos

Resumo dos riscos; o detalhamento está em `docs/RISKS.md`.

1. **Liquidação por alta do BTC:** alta de 100% num período zera o NAV.
2. **Decay de volatilidade:** -8,77% em 10 dias laterais no cenário simulado.
3. **Funding negativo:** corrói o NAV mesmo com o BTC parado.
4. **Oráculo:** preço errado ou obsoleto gera mint e resgate com preço errado.
5. **Contraparte da perp:** falha de execução, liquidação do short, pausa
   da plataforma. O adapter real ainda é um stub — o maior TODO do projeto.
   Fechar o short em emergência muda o regime do NAV: sem short aberto o
   vault só detém BTC e o NAV passa a ser o saldo em wBTC vezes o preço
   (ver `docs/ARCHITECTURE.md`); o fechamento liquida o PnL e o funding
   pendente antes de pausar. O vault fica pausado até o owner chamar
   `unpause()` — enquanto pausado, deposit, redeem e rebalance revertem,
   inclusive o resgate, mesmo com o short já fechado e sem risco de
   mercado. Só após o `unpause()` o primeiro deposit, redeem ou rebalance
   grava esse NAV e reabre o short a 2x.
6. **Custódia do wBTC:** dependência de custodiante; tBTC é a alternativa
   em avaliação.
7. **Smart contract:** código não auditado, owner centralizado no MVP.
8. **Liquidez e resgate:** resgate grande pode falhar se o vault não tiver
   wBTC suficiente; o fundo de seguro é limitado.
9. **Regulatório:** token inverso pode ser tratado como derivativo em
   várias jurisdições.

## 11. Governança

No MVP, o owner (uma chave) pode pausar, definir taxas, rebalancear e
gerir o fundo de seguro. Isso é centralizado e é reconhecido como risco.
O caminho previsto é: multisig, depois governança com timelock, com
parâmetros (taxas, cadência de rebalanceamento, limites) alteráveis só com
atraso de execução. Nenhuma mudança de parâmetro é feita sem anúncio.
O fundo de seguro é wBTC separado, sem cunhagem de DOWN, e só pode ser
retirado pelo owner em emergência.

## 12. Roadmap

- **Fase 0 (esta entrega):** whitepaper, contratos com mock funcional,
  testes, simulação e script de deploy.
- **Fase 1:** compilar e testar com Foundry, testes em fork da Arbitrum,
  segunda fonte de preço, keeper de rebalanceamento, limites de exposição.
- **Fase 2:** implementar o adapter real (GMX v2 e/ou Hyperliquid) e
  testá-lo em fork.
- **Fase 3:** auditoria externa, bug bounty, governança com timelock,
  prova de reservas pública.
- **Fase 4:** testnet pública com valores pequenos, observação, e só então
  avaliar mainnet com teto de NAV baixo. Ver `docs/ROADMAP.md`.

Não há data, retorno esperado, listagem em corretora, parceria ou auditoria
contratada. Cada fase só começa quando a anterior estiver verificada.

## 13. Conclusão

O DOWN é uma aposta simples e transparente na queda do bitcoin, lastreada
em BTC e executada com um short perpétuo de 2x o NAV para obter -1x diário.
O desenho assume seus limites abertamente: upside limitado, decay em
mercado lateral e risco de zerar numa alta forte. É um esqueleto educacional
para ser testado, auditado e só então — se passar em tudo — levado a uma
testnet pública. Até lá, não deve receber dinheiro real.
