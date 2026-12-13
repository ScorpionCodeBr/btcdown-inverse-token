# Tese 84 — Collar sobre o DOWN: o teto "grátis" entrega o crash

Data: 2026-12-13. Números de `simulation/sim_t84_collar.py`
(self-checks OK), cenário 97 cruza os mesmos números. Nada
aplicado ao contrato. Sem deploy, sem dinheiro real.

## A pergunta

A T83 comprou o teto de perda com uma call ATM (prêmio
US$ 5.893,13, σ = 3%/dia, 30 dias, grade da T81) e pagou
prêmio + decay + capital de 106,55% do nocional. O passo
natural é o collar: vender uma put para financiar a call,
idealmente a custo zero. Quanto a put vendida realmente
financia, e o que ela cobra em troca?

## Os números

- **Put fora do dinheiro vale pouco na grade.** Strike
  US$ 81.000 (−10%) paga US$ 2.207,71, só 37,46% do prêmio
  da call; US$ 72.000 (−20%) paga US$ 530,40 (9,00%);
  US$ 67.500 (−25%) paga US$ 206,22 (3,50%). A volatilidade
  total de 30 dias na grade é ~16,4%, então a put −10% já
  está longe.
- **Custo zero exige vender a put ATM — e apaga o produto
  por um dia.** Só o strike US$ 90.000 paga os US$ 5.893,13
  inteiros. Mas DOWN + call ATM − put ATM = US$ 90.000
  constantes para qualquer BTC até +100% num dia: crash
  −50% rende P&L US$ 0,00 e alta +50% rende US$ 0,00. O
  teto grátis entrega todo o ganho de crash de um dia, que
  é a razão de existir do DOWN.
- **O que sobra no custo zero é só a convexidade do reset.**
  Em 30 dias: tendência −2%/dia e +2%/dia rendem os mesmos
  US$ 32.116,13 (payoff = DOWN + variação assinada do BTC);
  lateral ±10%/dia com BTC parado perde US$ 21.654,71, o
  decay puro. É uma posição longa de tendência realizada
  sem direção — interessante, mas não é hedge nem inverso.
- **Collar parcial (strike 81.000) troca crash por prêmio.**
  Prêmio líquido US$ 3.685,42, capital US$ 93.685,42. Num
  dia: crash −50% rende US$ 5.314,58 (payoff bruto tetado em
  2·90.000 − 81.000 = US$ 99.000) contra US$ 39.106,87 do
  combo da T83; alta +50% perde só o prêmio líquido,
  −US$ 3.685,42 contra −US$ 5.893,13. Em 30 dias: queda
  −2%/dia US$ 37.430,71 (T83: US$ 67.129,41), alta +2%/dia
  US$ 28.430,71 (T83: US$ 26.223,00), lateral ±10%/dia
  −US$ 25.340,13 (T83: −US$ 27.547,85). Economiza
  US$ 2.207,71 de prêmio e entrega US$ 33.792,29 do crash
  de um dia.
- **A put vendida pede margem.** Cash-secured, o capital
  total vai a US$ 174.685,42 no strike 81.000 (194,09% do
  nocional) e US$ 167.362,73 no 72.000 (185,96%) — pior que
  os 106,55% da T83, salvo margem de portfólio que reconheça
  o DOWN como offset da put vendida, o que nenhuma venue
  cotada garante aqui (M4).

## Leitura

Não existe teto grátis sobre o DOWN: financiar a call
vendendo put é vender exatamente o payoff que o detentor
comprou. Para o projeto: (1) material de comparação
(T81/T82/T83) pode fechar a família de opções com esta
régua — put comprada é seguro, DOWN + call é tendência com
teto de um dia, collar é tendência sem direção pagando
decay; (2) se um dia houver série com teto (T81), o collar
mostra que o teto não se autofinancia com a cauda de queda,
então o preço da série tem de vir de prêmio explícito, não
de "custo zero"; (3) o custo zero simétrico (+US$ 32.116,13
nos dois sentidos de tendência) é a forma mais limpa de
isolar o valor da convexidade do reset — e o lateral de
−US$ 21.654,71 é o preço dela. Nada disto decide a Fase 2;
prepara a decisão junto da T15, T39, T69, T72, T73, T81,
T82, T83 e do pacote §10.

## Ressalvas

Black-Scholes europeu r = 0 sem skew/smile nem spread (put
real de BTC tem skew de queda, prêmio maior que o da grade
— o financiamento real seria melhor que 37,46% e o custo
zero exigiria strike abaixo do ATM; nenhuma venue cotada,
M4), σ = 3%/dia é a grade da T81/T83. Opções exercidas só
no vencimento, sem venda de valor temporal nem ajuste de
delta; margem cash-secured é o extremo conservador e a de
portfólio é hipótese sem venue. Caminhos à mão sem série
real (M9); DOWN bruto de custos internos, funding do vault,
desconto T40/T62 e impostos; payoff diário do desenho base,
com piso zero do NAV.
