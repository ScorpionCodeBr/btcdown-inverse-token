# Tese 79 — LP em AMM: fornecer liquidez ao DOWN é vender o hedge

Data: 2026-12-13. Números de
`simulation/sim_t79_lp_amm.py` (self-checks OK),
cenário 92 cruza os mesmos números. Nada aplicado ao contrato.
Sem deploy, sem dinheiro real.

## A pergunta

A T62 mediu quem paga a saída no AMM (o vendedor de DOWN).
Ninguém mediu o outro lado: quem fornece liquidez (LP) num pool
de produto constante DOWN/USDC ou DOWN/BTC, que é de onde a
liquidez secundária teria de vir. Pool inicial de US$ 90.000
(50/50), DOWN a US$ 100, BTC a US$ 90.000. Régua honesta:
segurar as duas pernas 50/50 sem pool (hold), não o caixa.

## Os números

- **LP DOWN/USDC é meio DOWN mais short de volatilidade.**
  Valor do LP = US$ 90.000·√k, k = preço final/inicial do DOWN.
  BTC −50% num dia (DOWN +50%): LP US$ 110.227,04 (+22,47%)
  contra US$ 112.500,00 do hold — IL de −2,02%. BTC +50%: LP
  US$ 63.639,61 (−29,29%) contra US$ 67.500,00 — IL de −5,72%.
  A assimetria é do √k: o LP ganha menos da metade da alta do
  DOWN e perde mais da metade da queda.
- **No dia que mata o vault, o LP perde tudo, não metade.**
  BTC +100% num dia (DOWN a zero): LP US$ 0, contra US$ 45.000,00
  do hold — a arbitragem drena o USDC do pool comprando DOWN
  que vale zero no resgate. A +90%: LP US$ 28.460,50 contra
  US$ 49.500,00 (IL de −42,50%). Quem fornece liquidez ao DOWN
  está short a cauda do vault com o capital inteiro, não só com
  a perna DOWN. Material de incentivo a LP que não mostre o
  zero estaria escondendo a cauda.
- **LP DOWN/BTC destrói o hedge da T70 nos dois sentidos.**
  As pernas se movem em sentidos opostos, a razão de preços se
  move o dobro, e o valor do LP escala √(1−r²): BTC −50% ou
  +50% num dia, LP US$ 77.942,29 contra US$ 90.000,00 do hold
  (que é o hedge exato de um dia) — perda de 13,40% qualquer
  que seja o sinal. Até um dia de ±10% custa: US$ 89.548,87
  contra US$ 90.000,00. A +90%: US$ 39.230,09. O par que parece
  "natural" para um token lastreado em BTC é o pior par para
  LP: ele vende exatamente a anticorrelação que o produto
  vende ao detentor.
- **No lateral, o LP paga o decay da metade — e o IL por cima.**
  30 dias de lateral com BTC parado no fim: a ±2%/dia, LP
  US$ 89.471,94 contra hold US$ 89.473,49; a ±5%, US$ 86.835,03
  contra US$ 86.890,68; a ±10%, US$ 78.428,79 contra
  US$ 79.172,64. O grosso da perda é o decay do DOWN (T72)
  sobre metade do capital; o IL do caminho é a diferença
  (US$ 743,85 a ±10%). LP não é "renda sobre caixa": é posição
  em DOWN com delta ~0,5 e arrasto de variância.
- **A taxa do pool precisa pagar a perda para arbitragem
  (LVR).** LVR ≈ σ²/8 ao dia sobre o pool (DOWN/USDC): a
  σ = 2%/dia, 1,83%/ano, exigindo turnover de 1,67% do pool
  por dia a taxa de 30 bps (grade) só para empatar; a
  σ = 5%/dia, 11,41%/ano e turnover de 10,42%/dia; a
  σ = 10%/dia, 45,63%/ano e 41,67%/dia. No par DOWN/BTC a
  volatilidade relativa dobra e o LVR quadruplica: a
  σ = 2%/dia já são 7,30%/ano (turnover de equilíbrio de
  6,67%/dia). Pagar o IL de um único dia de BTC +50% com
  taxas de 30 bps exige US$ 1.286.796,56 de volume (14,30x o
  pool); no par DOWN/BTC, US$ 4.019.237,89 (44,66x).

## Leitura

Liquidez secundária para o DOWN não é gratuita nem neutra:
quem a fornece está short volatilidade e short a cauda do
vault, e no par com BTC está short o próprio hedge. Para o
projeto: (1) se houver incentivo a LP, o par incentivado
deveria ser DOWN/USDC, nunca DOWN/BTC, e o material precisa
mostrar o zero no dia de +100% e o turnover de equilíbrio por
σ; (2) o custo real da liquidez da T62 é este LVR — ou o
volume paga, ou a emissão/incentivo paga, ou o pool seca
justo no estresse, quando a saída é mais procurada; (3) LP
concentrado (faixa estreita) amplifica tudo acima, não
resolve. Nada disto decide a Fase 2; prepara a decisão junto
da T40, T62, T70, T72 e do pacote §10.

## Ressalvas

Pool de produto constante sem faixa concentrada; caminhos à
mão sem série real (M9). LVR é aproximação de 2ª ordem
(σ constante, arbitragem contínua e sem custo de gás). Taxa
de 30 bps é grade ilustrativa sem fonte (M4); volume real,
incentivos/emissões e desconto T40 fora. DOWN bruto: custos
internos do vault, funding e impostos fora; payoff diário do
desenho base, sem a fronteira intradiária do short além do
dia de +100% dito.
