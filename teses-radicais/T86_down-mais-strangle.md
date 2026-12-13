# Tese 86 — DOWN + strangle comprado: o desconto vira zona morta

Data: 2026-12-13. Números de
`simulation/sim_t86_down_strangle.py` (self-checks OK),
cenário 99 cruza os mesmos números. Nada aplicado ao
contrato. Sem deploy, sem dinheiro real.

## A pergunta

A T85 mediu o straddle ATM junto com o DOWN (prêmio
US$ 11.786,26, σ = 3%/dia, 30 dias, grade da T81) e achou
2 puts por paridade, com rolagem de 157,15% do nocional ao
ano. A reação natural é a versão barata: strangle com
strikes ±10% (call US$ 99.000 a US$ 2.697,25, put
US$ 81.000 a US$ 2.207,71), prêmio total US$ 4.904,97 —
58,38% mais barato. O que o desconto compra e o que ele
cobra?

## Os números

- **O desconto cria uma zona morta mais cara que o prêmio
  cheio.** Entre +10% e +100% num dia, o combo perde
  US$ 13.904,97 constantes — mais que os US$ 11.786,26 do
  combo da T85 — porque a call só começa a pagar depois
  que o DOWN já perdeu os primeiros 10% (US$ 9.000) e daí
  em diante só empata com a perda do token. Alta de +50%:
  −US$ 13.904,97, onde o strangle sozinho ganharia
  US$ 31.095,03. O DOWN continua matando o lado de alta
  (T85), agora com um buraco de 10 pontos antes da call.
- **O equilíbrio piora nos dois lados.** Queda de −7,72%
  para empatar (contra −6,55% na T85) e alta de +115,45%
  (contra +113,10%; o piso zero do NAV continua sendo a
  única porta do lado de alta). Crash de −50% num dia:
  P&L US$ 76.095,03 contra US$ 78.213,74 da T85; +200% num
  dia devolve os mesmos US$ 76.095,03.
- **Onde o strangle ganha é onde as opções expiram sem
  valor.** BTC parado: −US$ 4.904,97 contra −US$ 11.786,26.
  Em 30 dias laterais a economia de prêmio de US$ 6.881,30
  aparece inteira: lateral ±10%/dia −US$ 26.559,68 contra
  −US$ 33.440,98; lateral ±2%/dia −US$ 5.957,99 contra
  −US$ 12.839,29. Em tendência o sinal inverte: o combo
  fica US$ 2.118,70 atrás do da T85 nos dois sentidos
  (−2%/dia: US$ 100.023,99 contra US$ 102.142,69;
  +2%/dia: US$ 18.211,17 contra US$ 20.329,87), porque o
  payoff perde US$ 9.000 de strike e economiza só
  US$ 6.881,30 de prêmio.
- **O preço continua sendo capital.** Capital comprometido
  US$ 94.904,97 (105,45% do nocional, contra 113,10% na
  T85) e rolagem de US$ 58.859,59/ano (65,40% do nocional,
  contra 157,15%) na grade — a rolagem cai muito, o
  capital quase não, porque quem trava é o DOWN.

## Leitura

Afastar os strikes não conserta o que a T85 achou: o combo
segue direcional, e o desconto de prêmio é pago com uma
zona morta de alta (+10% a +100%) onde a perda supera a do
straddle cheio. O strangle só vence nos caminhos em que as
opções morrem sem valor — ou seja, ele é uma aposta de
lateral mais barata, não volatilidade mais barata. Para o
projeto: (1) a família de opções (T81/T83/T84/T85) ganha a
régua do desconto — baratear o prêmio afastando strike
troca custo de rolagem por buraco de payoff, e a tabela
honesta mostraria os dois; (2) se um dia houver série
"volatilidade" sobre o DOWN, nem ATM nem ±10% a tornam
simétrica — o nome direcional da T85 continua valendo;
(3) quem quer o strangle compra o strangle sozinho por
5,45% do nocional, sem travar os outros 100%. Nada disto
decide a Fase 2; prepara a decisão junto da T15, T39,
T69, T72, T73, T81, T82, T83, T84, T85 e do pacote §10.

## Ressalvas

Black-Scholes europeu r = 0 sem skew/smile nem spread
(opções reais de BTC têm skew de queda: a put de
US$ 81.000 custa mais que a grade e a call de US$ 99.000
menos, o strangle real muda de preço e de equilíbrio;
nenhuma venue cotada, M4), σ = 3%/dia é a grade da
T81/T83/T84/T85, strikes fixos em ±10% sem varredura de
distância. Opções exercidas só no vencimento, sem venda
de valor temporal nem ajuste de delta; rolagem com prêmio
constante sobre o nocional cheio. Caminhos à mão sem série
real (M9); DOWN bruto de custos internos, funding do
vault, desconto T40/T62 e impostos; payoff diário do
desenho base, com piso zero do NAV.
