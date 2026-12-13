# Tese 89 — DOWN + asas assimétricas: a asa barata devolve o crash, a cara não devolve o piso

Data: 2026-12-13. Números de
`simulation/sim_t89_asas_assimetricas.py` (self-checks OK),
cenário 102 cruza os mesmos números. Nada aplicado ao
contrato. Sem deploy, sem dinheiro real.

## A pergunta

A T88 comprou as duas asas ±20% sobre o strangle vendido
±10% da T87 e pagou US$ 1.618,74 (33,00% do prêmio). Mas
as asas não são simétricas nem em preço nem em entrega:
a put de US$ 72.000 custa US$ 530,40 e a call de
US$ 108.000 custa US$ 1.088,34 — 2,05x — porque ±20%
aritmético não é simétrico em log (ln 1,2 = 0,182 contra
|ln 0,8| = 0,223; a put está mais longe). E a asa put
devolve o crash, que é o produto, enquanto a asa call só
põe teto numa perda que já passa do capital (patrimônio
de −US$ 9.000,00 na alta extrema da T88). Vale comprar
só uma asa — e qual?

## Os números

- **Só a asa put: prêmio líquido US$ 4.374,57** (4,86% do
  nocional, contra US$ 3.286,23 do condor inteiro e
  US$ 4.904,97 da T87 sem asas; anualizado bruto
  US$ 52.494,82, 58,33% do nocional antes de payoffs).
  A asa custa só 10,81% do prêmio vendido. Crash de −50%
  num dia: +US$ 40.374,57 — melhor que os +US$ 39.286,23
  da T88, com desconto de US$ 4.625,43 sobre o DOWN
  sozinho (largura US$ 9.000,00 menos o prêmio líquido).
  Tendência de queda (−2%/dia, 30 dias): +US$ 68.397,11
  contra +US$ 73.022,54. Equilíbrio a +4,86% de alta num
  dia (contra +3,65% da T88).
- **O financiamento do decay volta a subir.** Lateral
  ±10%/dia: o prêmio cobre 20,20% do decay (contra
  15,18% da T88 e 22,65% da T87), combo −US$ 17.280,15
  contra −US$ 18.368,49 da T88. Lateral ±2%/dia: 4,15x
  o decay, combo +US$ 3.321,54 contra +US$ 2.233,20.
  No lateral as opções expiram sem valor e a diferença
  para a T88 é exatamente a asa call não comprada
  (US$ 1.088,34).
- **O preço é a call vendida nua.** Alta de +50% num dia:
  −US$ 76.625,43 (a T87 menos o custo da asa put);
  patrimônio zero a +55% num dia, igual à T87; +100%:
  −US$ 166.625,43, patrimônio de −US$ 81.000,00.
  Tendência de alta (+2%/dia, 30 dias): −US$ 100.554,39
  contra −US$ 40.906,41 do DOWN sozinho. Sem a asa call
  não há teto nem risco definido: margem de call nua e
  liquidação intradiária cortam a posição antes do
  vencimento, no pior momento.
- **Só a asa call é o pior dos dois mundos.** Prêmio
  líquido US$ 3.816,62 (equilíbrio +4,24%), mas o crash
  continua capado: −50% num dia rende +US$ 12.816,62,
  menos que os +US$ 13.904,97 da T87 sem asa nenhuma —
  pagou-se o dobro da asa put para continuar vendendo o
  produto. Na alta extrema a perda para em
  −US$ 95.183,38 com patrimônio de −US$ 9.000,00: o
  mesmo piso quebrado da T88. A asa cara compra teto,
  não piso.
- **Parte da vantagem é convenção de strike.** Com asa
  put log-simétrica à call (US$ 75.000 = 90.000/1,2), o
  custo sobe para US$ 906,95 e o prêmio líquido cai para
  US$ 3.998,01 — mas a largura do spread cai para
  US$ 6.000,00 e o crash melhora para +US$ 42.998,01
  (desconto de só US$ 2.001,99). Ou seja: a assimetria
  de preço encolhe com strikes honestos, e o que sobra
  de vantagem é largura menor, não asa barata. Com skew
  real de queda a put encarece e a call barateia, o que
  corrói ainda mais a assimetria da grade.

## Leitura

Se venda de volatilidade sobre o DOWN aparecer em
material, a T88 continua sendo a forma de risco definido
— mas a T89 mostra que ela cobra US$ 1.088,34 pela asa
que menos entrega: a call não restaura o piso zero,
só limita o tamanho do patrimônio negativo. A asa que
protege o produto (put) é a barata na grade, e comprá-la
sozinha domina o condor em crash, prêmio e decay — ao
custo de reabrir a cauda de alta sem teto, que é
exatamente o risco que o token sozinho não tem. Para o
projeto: (1) qualquer comparação de venda de
volatilidade deve declarar qual cauda está segurada e
qual está nua, com o patrimônio na alta extrema ao lado
do prêmio; (2) strikes ±% aritméticos escondem
assimetria de log — material sério usa strikes
log-simétricos ou declara a distância em log; (3) nada
disto decide a Fase 2; prepara a decisão junto da T15,
T39, T69, T72, T73, T81–T88 e do pacote §10.

## Ressalvas

Black-Scholes europeu r = 0 sem skew/smile nem spread
(com skew de queda a put real custa mais e a call menos
que a grade, corroendo a assimetria medida; asas têm
spreads proporcionalmente maiores; nenhuma venue
cotada, M4), σ = 3%/dia é a grade da T81–T88, strikes
fixos sem varredura de distância nem de largura além da
sensibilidade log-simétrica. Opções exercidas só no
vencimento, sem margem, liquidação intradiária, venda
de valor temporal nem ajuste de delta — na prática a
call nua exige margem desde o início e pode ser
liquidada no caminho. Prêmio anualizado com prêmio
constante sobre o nocional cheio, caminhos à mão sem
série real (M9), DOWN bruto (custos internos, funding
do vault, desconto T40/T62, impostos fora), payoff
diário do desenho base com piso zero do NAV.
