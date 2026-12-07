# Economia — BTCDOWN Inverse

## Alvo

-1x o retorno diário do BTC. O DOWN sobe quando o BTC cai e cai quando o BTC
sobe, na mesma proporção, por dia.

## Fórmula

Entre rebalanceamentos, com P0 igual ao preço de referência do período e
NAV0 igual ao NAV no início do período:

```
NAV(P) = NAV0 * (2 - P / P0)
preço_DOWN = NAV / supply
resgate_em_BTC = NAV / P
```

Generalização para outro alvo: para um alvo inverso de -Lx, o short
necessário é (1 + L) vezes o NAV. Para -1x, short de 2x o NAV. Para -2x,
short de 3x o NAV. Este projeto implementa só -1x.

## Por que o short é 2x e não 1x

O colateral em BTC já é uma posição long de 1x. Um short de 1x apenas
anularia o long e deixaria o vault estável em dólar (uma stablecoin
sintética). Para o neto ser -1x, é preciso short de 2x: +1 - 2 = -1.

## Exemplo de referência (1 BTC depositado a US$ 90.000)

| BTC | NAV | DOWN | Resgate |
|---|---|---|---|
| US$ 90.000 (início) | US$ 90.000 | US$ 100 | 1 BTC |
| US$ 45.000 (-50%) | US$ 135.000 | US$ 150 | 3 BTC |
| US$ 135.000 (+50%) | US$ 45.000 | US$ 50 | 0,33 BTC |
| US$ 180.000 (+100% num só período) | US$ 0 | US$ 0 | 0 BTC |

## Rebalanceamento e decay

O rebalanceamento é diário (ou horário em alta volatilidade). Ele redefine
P0 para o preço atual, então uma alta acumulada do BTC não zera o vault de
uma vez. O preço disso é o decay de volatilidade: o retorno do DOWN é -1x
por dia, não -1x no período total.

Simulação (`python3 simulation/simulate.py`, cenário 3): BTC oscilando
+10% e -9,09% e terminando em US$ 90.000 após 10 dias — variação do BTC de
0% — e mesmo assim o NAV cai 8,77% (DOWN de US$ 100 para US$ 91,23, resgate
de 0,9123 BTC). Cada ciclo de 2 dias multiplica o NAV por 0,9818.

Queda prolongada (cenário 4): BTC caindo 10% ao dia por 10 dias, de
US$ 90.000 para US$ 31.381,06 (-65,13%), NAV sobe 159,37% para
US$ 233.436,82, DOWN vai a US$ 259,37 e o resgate a 7,4388 BTC.

Alta prolongada (cenário 5): BTC subindo 60% ao dia por 2 dias, de
US$ 90.000 para US$ 230.400 (+156%), NAV cai 84%, para US$ 14.400, DOWN a
US$ 16 e resgate de 0,0625 BTC. Sem rebalanceamento o NAV teria zerado;
com ele, não zera, mas a perda é grande.

## Taxas e funding

Taxa de mint: 0,10% (10 bps), cobrada em DOWN. Taxa de resgate: 0,10%
(10 bps), cobrada em wBTC. Faixa do projeto: 0,05% a 0,10%; o máximo
permitido pelo contrato é 10 bps. Não há taxa de performance no MVP.

A taxa de resgate fica no vault em wBTC e pertence aos holders restantes.
Se o resgate zerar o supply, não há holders restantes: a taxa acumulada
(por exemplo, 0,003 BTC após um resgate total com taxa de 0,10%) é varrida
para o fundo de seguro e o short é fechado, para que o próximo depositante
não capture esse valor de graça ao cunhar a US$ 100 fixos — o novo ciclo
começa limpo, com NAV igual ao depósito.

Funding do perp: o funding pago ou recebido pelo short é liquidado em wBTC
em toda operação do vault — deposit, redeem, rebalanceamento e fechamento
de emergência (`settleFunding`, dentro de `_settle`) — e o valor realizado
é somado ao NAV. Sem isso, o preço de mint e de resgate excluiria o
funding acumulado e quem entrasse ou saísse transferiria valor com os
holders antigos (ex.: com funding de US$ 9.000 a receber e NAV de
US$ 135.000, um depósito de 1 BTC cunharia 300 DOWN a US$ 150 em vez de
281,25 DOWN a US$ 160). Funding positivo (short recebe) ajuda o DOWN;
funding negativo prolongado corrói o NAV. Sem holders (supply zero), o
funding realizado vai para o fundo de seguro em vez do NAV — o resgate
liquida o funding antes de pagar, então o funding órfão só surge se ele
acumular depois do resgate total, e o próximo rebalanceamento ou
fechamento o manda para o seguro.

## Limite honesto

Um inverso puro do tipo preço igual a 1 dividido pelo preço do BTC é
impossível de lastrear com BTC finito: se o BTC fosse a zero, o token teria
que valer infinito. O modelo linear com rebalanceamento diário é o máximo
honesto: -1x por dia, com upside limitado e decay em mercado lateral.

## O que o token não é

Não é stablecoin, não é investimento com retorno prometido, não tem lastro
em dólar e não protege contra alta do BTC — ele perde com a alta do BTC,
por desenho. Quem compra DOWN está apostando na queda do bitcoin.
