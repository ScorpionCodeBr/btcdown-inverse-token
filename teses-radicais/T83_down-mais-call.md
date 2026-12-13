# Tese 83 — DOWN + call comprada: put sintética com convexidade do reset

Data: 2026-12-13. Números de
`simulation/sim_t83_down_call.py` (self-checks OK),
cenário 96 cruza os mesmos números. Nada aplicado ao contrato.
Sem deploy, sem dinheiro real.

## A pergunta

A T81 comparou o DOWN com a put comprada e a T82 com o short
perp direto; nenhuma tese mediu combinar o DOWN com uma call
ATM comprada sobre o mesmo nocional (1 BTC, strike
US$ 90.000, 30 dias, prêmio de US$ 5.893,13 a σ = 3%/dia na
grade da T81). A intuição é comprar de volta o teto de perda
que a put tem e o DOWN não tem: a call paga na alta o que o
DOWN perde.

## Os números

- **Um dia: paridade exata com a put.** Com x = P/US$ 90.000,
  DOWN = US$ 90.000·(2−x) e call = US$ 90.000·max(x−1, 0)
  somam US$ 90.000 + US$ 90.000·max(1−x, 0) para x ≤ 2: crash
  −50% rende P&L de US$ 39.106,87 nos dois; alta de +50% ou
  +100% perde só o prêmio, US$ 5.893,13, nos dois. Acima de
  +100% num dia o piso zero do NAV quebra a paridade a favor
  do combo, que vira só a call: BTC +200% rende
  US$ 84.106,87 contra −US$ 5.893,13 da put.
- **Tendência de 30 dias: o combo ganha dos dois lados.**
  Queda de −2%/dia: P&L US$ 67.129,41 contra US$ 35.013,28
  da put (o reset compõe, como na T81). Alta de +2%/dia:
  P&L US$ 26.223,00 contra −US$ 5.893,13 da put — o DOWN
  desliga a exposição ao cair (fecha US$ 49.093,59) e a call
  paga o intrínseco cheio de US$ 73.022,54. É a convexidade
  do reset somada à convexidade da opção: o combo é longo de
  tendência nos dois sentidos.
- **Lateral: paga prêmio E decay.** BTC parado em 30 dias:
  P&L −US$ 27.547,85 a ±10%/dia e −US$ 6.946,16 a ±2%/dia,
  contra −US$ 5.893,13 da put nos dois. O custo extra sobre a
  put é exatamente o decay do DOWN no caminho (US$ 21.654,71
  e US$ 1.053,03); na grade σ = 3%/dia o decay esperado de
  30 dias é US$ 2.397,49 (2,66% do nocional).
- **Capital: é o preço escondido.** O combo compromete
  US$ 95.893,13 (106,55% do nocional) contra só o prêmio de
  US$ 5.893,13 (6,55%) da put — 16,27x o capital para o
  mesmo payoff de um dia. Rolar a call ATM 12 vezes ao ano
  custa US$ 70.717,57 (78,58% do nocional) na grade, antes
  do decay do DOWN; a put rolada custa o mesmo prêmio sem o
  decay e sem travar os US$ 90.000,00.
- **Alta gradual extrema:** +10%/dia por 10 dias fecha
  DOWN + intrínseco em US$ 174.817,88 (BTC a US$ 233.436,82)
  — o combo lucra na alta que mais machuca o DOWN sozinho
  (US$ 31.381,06, T82). Quem teme o rally e quer manter a
  convexidade de queda tem aqui o instrumento; quem quer só
  seguro paga 16,27x o capital à toa.

## Leitura

O combo não é um hedge melhor: é uma posição longa de
volatilidade realizada com teto de perda de um dia, montada
com o DOWN como perna de queda. Para o projeto: (1) material
de comparação (T39/T69/T81/T82) pode mostrar o combo como a
resposta honesta a "e se eu quiser teto de perda sem abrir
mão da convexidade?" — com o capital de 106,55% do nocional
escrito ao lado, não escondido; (2) o teto de perda é de um
dia/paridade, não do caminho: no lateral o combo perde
4,67x o prêmio a ±10%/dia, então vender o combo como
"DOWN com seguro" seria falso; (3) se um dia houver série
com teto (T81), o combo mostra o custo de montar o teto por
fora — prêmio mais decay mais capital travado — que é a
régua do que a série poderia cobrar. Nada disto decide a
Fase 2; prepara a decisão junto da T15, T39, T69, T72, T73,
T81, T82 e do pacote §10.

## Ressalvas

Black-Scholes europeu r = 0 sem skew/smile nem spread (call
real de BTC tem skew; nenhuma venue cotada, M4), σ = 3%/dia
é a grade da T81, prêmio da call ATM igual ao da put por
paridade só sob r = 0. Call exercida só no vencimento, sem
venda do valor temporal nem ajuste de delta no caminho;
rolagem assume prêmio ATM constante sobre o nocional cheio.
Caminhos à mão sem série real (M9); DOWN bruto de custos
internos, funding do vault, desconto T40/T62 e impostos;
payoff diário do desenho base, com piso zero do NAV.
