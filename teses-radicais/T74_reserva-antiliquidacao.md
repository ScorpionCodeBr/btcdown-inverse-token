# Tese 74 — DOWN como reserva anti-liquidação de empréstimo com colateral BTC

Data: 2026-12-13. Números de
`simulation/sim_t74_reserva_antiliquidacao.py` (self-checks OK),
cenário 87 cruza os mesmos números. Nada aplicado ao contrato.
Sem deploy, sem dinheiro real.

## A pergunta

A T39 mediu o DOWN como hedge de carteira de quem tem BTC; a
T68, como colateral de loop recursivo. Ninguém mediu o terceiro
uso: a **reserva de emergência de quem tomou USD emprestado
contra BTC**. Esse tomador não teme o retorno médio — teme um
preço: o de liquidação. Com capital extra `C` guardado para o
estresse, onde ele protege mais: em caixa (repagar a dívida),
em mais BTC de colateral, ou em DOWN vendido no estresse para
repagar?

Setup (grades ilustrativas sem fonte — medir é M4): 1 BTC a
US$ 90.000 de colateral, dívida `L` = US$ 45.000 (LTV 50%),
limiar de liquidação LT = 75% — sem reserva, liquida a
US$ 60.000 (−33,3%). Choque de um dia para `P`, reserva
deployada repagando dívida (caixa/DOWN) ou já dentro do
colateral (+BTC):

    caixa:  P* = (L − C) / LT
    +BTC:   P* = L / (LT · (1 + C/P0))
    DOWN:   reserva vale C·(2 − P/P0);  P* = (L − 2C)/(LT − C/P0)

## Os números

- **Metade da dívida em DOWN apaga o preço de liquidação.**
  Com C = US$ 22.500 (= L/2), a reserva em DOWN vale
  US$ 45.000 quando o BTC vai a zero num dia — repaga a dívida
  inteira, P\* = US$ 0. O mesmo C em caixa só empurra a
  liquidação para US$ 30.000 (−66,7%) e em +BTC de colateral
  para US$ 48.000 (−46,7%): colateral extra é a pior reserva,
  porque cai junto com o que ele deveria proteger. Com
  C = US$ 18.000: DOWN liquida a US$ 16.363,64 (−81,8%) contra
  US$ 36.000 do caixa e US$ 50.000 do +BTC. Com
  C = US$ 11.250 (L/4): DOWN US$ 36.000, caixa US$ 45.000,
  +BTC US$ 53.333,33. A eficiência de capital do seguro é
  ~2x a do caixa na fronteira — é o payoff convexo do −1x
  trabalhando exatamente no estado do mundo que importa.
- **No crash em tendência, a reserva paga a dívida e sobra.**
  Patrimônio inicial US$ 67.500 nos três casos (C = 22.500).
  Crash de −10%/dia × 10 (BTC US$ 31.381,06): reserva DOWN
  fecha patrimônio de **US$ 44.740,27** (fator 2,5937 — a
  reserva sozinha vale US$ 58.359,21, mais que a dívida),
  caixa US$ 8.881,06 (sobrevive por pouco: liquidação a
  US$ 30.000), +BTC −US$ 5.773,68 em aritmética pré-liquidação
  — na prática liquidado no caminho, ao cruzar US$ 48.000.
  Queda de −50% num dia: DOWN US$ 33.750, caixa US$ 22.500,
  +BTC US$ 11.250.
- **O prêmio do seguro é o arrasto na alta e no lateral.**
  Alta de +50% num dia: DOWN US$ 101.250 contra caixa
  US$ 112.500 e +BTC US$ 123.750 — o seguro custou
  US$ 11.250 contra o caixa num dia. Rally +10%/dia × 10:
  DOWN US$ 196.282,09, caixa US$ 210.936,82, +BTC
  US$ 246.796,03. Lateral volátil de 30 dias (BTC termina
  igual): a reserva derrete para US$ 17.086,32 (fator 0,7594,
  o decay da T72) e o patrimônio fica US$ 62.086,32 contra
  US$ 67.500 do caixa/+BTC. Quem não precisa do seguro paga
  ~US$ 5.413,68/mês de lateral volátil por ele, nessa grade.
- **Decay não desarma a reserva de uma vez — mas corrói a
  promessa.** Após 30 dias de lateral volátil e então um
  choque de −50%, a reserva deployada deixa dívida de
  US$ 19.370,52 sobre colateral de US$ 45.000 (LTV 43,05% —
  seguro, mas já não é "liquidação impossível"). Após 90
  dias de lateral (reserva US$ 9.853,28, fator 0,4379), o
  mesmo choque deixa LTV de 67,16%, perto do limiar de 75%.
  Reserva anti-liquidação em DOWN precisa de **recomposição
  periódica** (top-up para C = L/2), senão vira seguro
  vencido sem aviso.
- **Juros da dívida também comem a cobertura.** A 8%/ano
  (grade), em 1 ano a dívida vai a US$ 48.600 e o C
  necessário sobe para US$ 24.300; com C parado em
  US$ 22.500, o preço de liquidação volta de US$ 0 para
  US$ 7.200 (−92,0%) — ainda muito abaixo dos US$ 34.800 do
  caixa. A regra de dimensionamento é C ≥ L(t)/2, com L(t)
  crescendo: top-up é parte do produto, não detalhe.
- **O furo: reserva fora do protocolo não entra no LTV.**
  BTC −40% num dia (US$ 54.000): o protocolo vê LTV de
  83,33% e liquida, embora a reserva DOWN valha US$ 31.500.
  Repagando antes do bot, o patrimônio é US$ 40.500 e o LTV
  cai para 25,00%; liquidado antes (bônus grade de 5% sobre
  a dívida saindo do colateral), US$ 38.250 — a corrida custa
  US$ 2.250 e a posição em BTC. Sem automação, a reserva é
  uma promessa que depende de o tomador estar acordado, com
  gás e sem congestionamento, no pior minuto do mercado.

## Leitura

Isso é um produto nomeável que o desenho atual não tem:
**reserva anti-liquidação dimensionada em L/2**, vendida para
tomadores contra BTC — o público que mais sente o payoff
convexo do −1x e menos se importa com o decay, porque o
alternativo dele é liquidação com bônus. Mas a tese só fecha
com a peça de execução: a reserva precisa estar onde o LTV a
enxerga ou onde um keeper a deploya sozinho — escrow com
gatilho de LTV que vende DOWN e repaga automaticamente, ou
DOWN aceito como colateral com haircut (o que reabre a T68
pelo lado do protocolo). Reserva manual na carteira é a T39
com outro nome e o furo da corrida aberto. Segundo: o
dimensionamento honesto é dinâmico — C(t) ≥ L(t)/2 com top-up
contra decay e juros, e a divulgação é o preço de liquidação
resultante P\*, não o −1x. Terceiro: comparar com put (T15)
antes de prometer — put tem prêmio explícito e payoff com
piso; a reserva DOWN tem prêmio implícito (decay + arrasto) e
payoff que compõe na tendência, o que no crash lento é melhor
e no lateral é pior.

## Ressalvas

LT = 75%, bônus de 5% e juros de 8%/ano são grades
ilustrativas sem fonte (medir é M4); protocolos reais têm
liquidação parcial, leilão e oráculo próprios. DOWN bruto:
funding, custos internos do vault, desconto T40/T62 e taxa de
mint/resgate fora — vender a reserva no estresse paga o
desconto que houver (T40/T62), e é justamente no estresse que
ele abre. Deploy instantâneo ao preço do choque; gap com
congestionamento piora a corrida. Choque de um dia usa o
payoff linear 2 − P/P0 do desenho base (fronteira +50% da
liquidação do short fora — na alta extrema a reserva pode
zerar, o que para este uso é aceitável: não há liquidação na
alta). Sem série real (M9), impostos fora. Nada disto decide
a Fase 2; prepara a decisão junto da T15, T39, T68 e do
pacote §10.
