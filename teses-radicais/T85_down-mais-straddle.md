# Tese 85 — DOWN + straddle comprado: volatilidade de um lado só

Data: 2026-12-13. Números de
`simulation/sim_t85_down_straddle.py` (self-checks OK),
cenário 98 cruza os mesmos números. Nada aplicado ao
contrato. Sem deploy, sem dinheiro real.

## A pergunta

A família de opções mediu a put comprada (T81), o DOWN +
call (T83, put sintética com convexidade do reset) e o
collar (T84, o teto que não se autofinancia). Falta o
straddle: comprar call e put ATM ao mesmo tempo junto com
o DOWN, na esperança de ganhar com movimento grande nos
dois sentidos — volatilidade comprada mais o inverso.
O straddle sozinho custa US$ 11.786,26 de prêmio (2 ×
US$ 5.893,13, σ = 3%/dia, 30 dias, grade da T81). O que o
DOWN faz com ele?

## Os números

- **Num dia, DOWN + straddle = 2 puts, exatamente.** Por
  paridade: crash −50% rende P&L US$ 78.213,74 nos dois;
  alta +50% rende −US$ 11.786,26 nos dois; BTC parado,
  −US$ 11.786,26 nos dois. O DOWN mata o lado de alta do
  straddle (o straddle sozinho ganharia US$ 33.213,74 na
  alta de +50%) e dobra o lado de queda. Quem monta o
  combo achando que comprou volatilidade simétrica comprou
  duas puts com capital extra.
- **O equilíbrio é assimétrico.** No salto de um dia (ou no
  vencimento sem caminho), o combo empata com queda de
  −6,55% do BTC — o mesmo ponto da put sozinha — mas do
  lado de alta só empata acima de +113,10%, porque entre
  0% e +100% o DOWN perde exatamente o que a call ganha e
  o piso zero do NAV só devolve o lado de alta depois de
  +100% (a +200% num dia, P&L +US$ 78.213,74, o espelho do
  crash; as 2 puts ficam em −US$ 11.786,26).
- **Em 30 dias, quem separa é a convexidade do reset — a
  mesma da T84.** Tendência −2%/dia: combo US$ 102.142,69
  contra US$ 70.026,56 das 2 puts (+US$ 32.116,13);
  tendência +2%/dia: US$ 20.329,87 contra −US$ 11.786,26
  (os mesmos +US$ 32.116,13). Lateral ±10%/dia com BTC
  parado: −US$ 33.440,98 contra −US$ 11.786,26 (o decay de
  US$ 21.654,71 por cima do prêmio); lateral ±2%/dia:
  −US$ 12.839,29 contra −US$ 11.786,26.
- **O preço é capital e rolagem.** Capital comprometido
  US$ 101.786,26 (113,10% do nocional, 8,64x o prêmio do
  straddle sozinho, que não trava capital nenhum além do
  prêmio) e rolagem do straddle de US$ 141.435,14/ano
  (157,15% do nocional) na grade — o dobro da rolagem da
  call da T83.

## Leitura

Não existe volatilidade simétrica com DOWN dentro: o
token é uma perna direcional que converte o straddle em
put dobrada, e o que sobra de "volatilidade" é a
convexidade do reset, que já estava isolada no collar de
custo zero da T84 sem pagar prêmio nenhum. Para o projeto:
(1) o material de comparação (T81/T82/T83/T84) ganha a
régua que fecha a família — put é seguro, DOWN + call é
tendência com teto de um dia, collar é tendência sem
direção pagando decay, DOWN + straddle é 2 puts com
capital de 113,10%; (2) quem quer volatilidade simétrica
compra o straddle sozinho por 13,10% do nocional, sem
travar os outros 100%; (3) se um dia houver série
"volatilidade" sobre o DOWN, esta tese mostra que ela
nasce direcional — o nome teria de dizer isso. Nada disto
decide a Fase 2; prepara a decisão junto da T15, T39,
T69, T72, T73, T81, T82, T83, T84 e do pacote §10.

## Ressalvas

Black-Scholes europeu r = 0 sem skew/smile nem spread
(opções reais de BTC têm skew de queda: a put custa mais
que a call, o straddle real sai mais caro que a grade e a
paridade call = put não vale; nenhuma venue cotada, M4),
σ = 3%/dia é a grade da T81/T83/T84. Opções exercidas só
no vencimento, sem venda de valor temporal nem ajuste de
delta; rolagem com prêmio ATM constante sobre o nocional
cheio. Caminhos à mão sem série real (M9); DOWN bruto de
custos internos, funding do vault, desconto T40/T62 e
impostos; payoff diário do desenho base, com piso zero do
NAV.
