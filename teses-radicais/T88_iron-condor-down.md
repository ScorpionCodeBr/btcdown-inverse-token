# Tese 88 — DOWN + iron condor: risco definido devolve o crash, mas não o piso

Data: 2026-12-13. Números de
`simulation/sim_t88_iron_condor.py` (self-checks OK),
cenário 101 cruza os mesmos números. Nada aplicado ao
contrato. Sem deploy, sem dinheiro real.

## A pergunta

A T87 vendeu o strangle ±10% (call US$ 99.000, put
US$ 81.000), recebeu US$ 4.904,97, capou qualquer queda de
um dia além de −10% em US$ 13.904,97 e descapou a perda de
alta (patrimônio zero a +55% num dia, −US$ 166.095,03 a
+100%). A correção clássica de quem vende volatilidade é
comprar as asas — put US$ 72.000 (−20%) e call
US$ 108.000 (+20%) — formando um iron condor sobre o DOWN.
As asas consertam a T87?

## Os números

- **As asas custam um terço do prêmio.** Call de
  US$ 108.000 por US$ 1.088,34 e put de US$ 72.000 por
  US$ 530,40: total US$ 1.618,74, 33,00% dos US$ 4.904,97
  vendidos. Prêmio líquido US$ 3.286,23 (3,65% do
  nocional), capital líquido US$ 86.713,77 (96,35%).
  Anualizado bruto: US$ 39.434,72/ano (43,82% do nocional,
  contra 65,40% da T87), antes de qualquer payoff.
- **Fora das asas, o combo volta a ser o DOWN.** Identidade:
  vencimento além de ±20% rende exatamente o P&L do DOWN
  sozinho menos US$ 5.713,77 (largura do spread
  US$ 9.000,00 menos o prêmio líquido). Crash de −50% num
  dia: +US$ 39.286,23 contra +US$ 45.000,00 do DOWN
  sozinho e +US$ 13.904,97 da T87 — o crash volta, com um
  desconto fixo de 6,35% do nocional. Entre −10% e −20%
  fica um platô de US$ 12.286,23. Em tendência de queda
  (−2%/dia, 30 dias): +US$ 67.308,77 contra
  +US$ 73.022,54.
- **A alta ganha teto, mas não piso.** Alta de +50% num
  dia: −US$ 50.713,77 (contra −US$ 76.095,03 da T87 e
  −US$ 45.000,00 do DOWN sozinho). A +100% ou +200% a
  perda para em −US$ 95.713,77 — teto existe, mas é maior
  que o capital líquido de US$ 86.713,77: patrimônio de
  −US$ 9.000,00, exatamente a largura do spread. Risco
  definido nas opções não é piso zero no combo, porque o
  DOWN zera e o spread ainda deve US$ 9.000,00; sem
  US$ 9.000,00 de margem extra o combo quebra o piso que o
  token sozinho garantia. Em tendência de alta
  (+2%/dia, 30 dias): −US$ 46.620,18 contra
  −US$ 40.906,41 — os mesmos US$ 5.713,77 de desconto.
- **O financiamento do decay encolhe junto.** BTC parado:
  +US$ 3.286,23, equilíbrio a +3,65% de alta num dia
  (contra +5,45% da T87). Lateral ±2%/dia: prêmio 3,12x o
  decay de US$ 1.053,03, combo +US$ 2.233,20 (contra 4,66x
  e +US$ 3.851,94). Lateral ±10%/dia: cobre só 15,18% do
  decay (contra 22,65%), combo −US$ 18.368,49 contra
  −US$ 21.654,71 do DOWN sozinho e −US$ 16.749,75 da T87 —
  no lateral violento as asas são custo puro, porque o
  vencimento volta ao centro e elas expiram sem valor.

## Leitura

O iron condor é a primeira estrutura da família de opções
(T81/T83/T84/T85/T86/T87) que não destrói o produto: o
crash volta (com desconto fixo de US$ 5.713,77) e a cauda
de alta ganha teto. Mas o preço é triplo: um terço do
prêmio vai para as asas, o financiamento do decay cai de
22,65% para 15,18% justo no lateral que dói, e o piso zero
do DOWN continua quebrado por US$ 9.000,00 sem margem
extra. Para o projeto: (1) se algum material mostrar venda
de volatilidade sobre o DOWN, a forma honesta é esta —
prêmio líquido, desconto de US$ 5.713,77 fora das asas e
patrimônio de −US$ 9.000,00 na alta extrema ao lado do
anualizado; (2) a estrutura é uma aposta binária no
vencimento dentro de ±10% — fora disso é o DOWN com um
imposto fixo; (3) nada disto decide a Fase 2; prepara a
decisão junto da T15, T39, T69, T72, T73, T81, T82, T83,
T84, T85, T86, T87 e do pacote §10.

## Ressalvas

Black-Scholes europeu r = 0 sem skew/smile nem spread
(com skew de queda as puts reais rendem mais e as calls
menos que a grade, e as asas têm spreads proporcionalmente
maiores; nenhuma venue cotada, M4), σ = 3%/dia é a grade
da T81/T83/T84/T85/T86/T87, strikes fixos em ±10%/±20% sem
varredura de distância nem de largura. Opções exercidas só
no vencimento, sem margem, liquidação intradiária, venda
de valor temporal nem ajuste de delta — na prática a
margem do condor é exigida desde o início e pode ser
chamada no caminho; prêmio anualizado com prêmio constante
sobre o nocional cheio. Caminhos à mão sem série real
(M9); DOWN bruto de custos internos, funding do vault,
desconto T40/T62 e impostos; payoff diário do desenho
base, com piso zero do NAV.
