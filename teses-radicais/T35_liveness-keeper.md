# Tese 35 — Liveness do keeper: o lote semanal precisa acontecer na hora?

**Fonte:** `simulation/sim_t35_keeper.py` + `simulation/results_t35_keeper.csv`
(self-checks passam; cenário 48 da simulação principal cruza os números).
**Não é decisão tomada.**

## A premissa questionada

O pacote §10 (colateral USDC, short 1x, lote semanal) assume que alguém
executa o lote toda semana. Se o keeper faltar, a quantidade do short `q`
fica congelada e a alavancagem deriva: após retorno `r` desde a âncora,
`L = (1+r)/(1-r)` (+10% → 1,222x; +50% → 3x; −10% → 0,818x; −50% →
0,333x). A fronteira de morte continua +100% acumulado desde a âncora —
mas sem reâncora ela é alcançada por composição de semanas comuns:
+50% e +50% matam, enquanto com reâncora semanal o mesmo caminho deixa
~US$ 23,5 mil. Falha de liveness não é só atraso operacional: é mudança
silenciosa de alavancagem, nos dois sentidos.

## Variantes modeladas

NAV0 US$ 90.000, 52 semanas, funding +5,6%/ano sobre o nocional no
início da semana, settle maker 0,03% em cada rebalanceamento (convenção
das T20–T34; SEMANAL reproduz o pacote, plano US$ 93.708,98).

- **SEMANAL** — rebalanceia toda semana (régua).
- **MISS1** — keeper falta no lote da semana 1, volta na semana 2.
- **FLAT1** — dead-man switch: faltou o lote, o short fecha no fim da
  semana 1 e só reabre no lote da semana 2 (sem exposição na semana 2).
- **BOUNTY** — terceiro permissionless executa o lote por recompensa
  ilustrativa de 0,1% do NAV (grade, não cotação; gás não modelado).
- **ATRASO2 / ATRASO4** — falha crônica: rebalanceia só a cada 2 / 4
  semanas o ano inteiro.

## Números

- **Uma falha isolada em semana calma é barata** (plano: MISS1
  US$ 93.736,96, até acima do semanal por economizar um settle; BOUNTY
  US$ 93.615,34). O custo é condicional ao caminho seguinte, não fixo.
- **Continuação de alta mata**: +50%/+50% — MISS1 zero vs SEMANAL
  US$ 23.477,69; +10% depois emboscada +90% — MISS1 zero vs SEMANAL
  US$ 8.516,51. FLAT1 sobrevive aos dois (US$ 46.854,43 / US$ 84.257,40)
  porque está fora do mercado — ao preço de também estar fora no crash.
- **Continuação de queda cobra sub-hedge**: −50%/−50% MISS1
  US$ 163.838,18 vs SEMANAL US$ 210.693,97; crash −10%×13 MISS1
  US$ 317.776,42 vs US$ 323.097,62; FLAT1 pior ainda (US$ 140.361,84 /
  US$ 293.437,75).
- **Reversão premia a falha**: +50% depois −33,3% MISS1 US$ 93.787,34 vs
  SEMANAL US$ 62.523,05; −50% depois +90% MISS1 US$ 98.363,35 vs
  US$ 14.187,39. Quem "defende" contra a falha está escolhendo exposição,
  não removendo risco.
- **Falha crônica vira outro produto**: ATRASO2/4 economizam settle no
  plano (US$ 94.439,24 / US$ 94.802,24) e apagam o decay no volátil
  (US$ 94.703,54 vs US$ 58.200,46 — é um alvo quinzenal/mensal disfarçado,
  família da T17), mas perdem em toda tendência (crash US$ 294.150,56 /
  US$ 251.768,07; rally +10%×7 US$ 42.010,06 / US$ 34.265,68) e morrem no
  +50%/+50% e na emboscada.
- **Bounty é a única defesa que preserva o produto**: custa ~0,1% uma vez
  e replica o semanal em todos os caminhos — se alguém aparecer por esse
  preço, o que a simulação assume e não prova.

## Trade-off

A favor do bounty permissionless (recompensa escalonada com o atraso,
paga do NAV ou de reserva): preserva −1x, sem keeper único, custo
condicional pequeno. Contra: recompensa/gás reais não cotados, corrida
de bots/MEV no resgate (primo da T31), e em NAV pequeno 0,1% pode não
pagar o gás — a defesa some justamente na escala inicial. FLAT1
(dead-man) protege a fronteira mas desliga o hedge por uma semana
inteira (primo da T29: troca de produto) e exige quem feche o short —
se ninguém executa o lote, quem executa o fechamento? Só funciona se o
fechamento for mais simples/barato que o lote ou disparado pela venue
(ordem condicional), o que não está desenhado. MISS1 sem defesa é aposta
de reversão involuntária.

## Recomendação registrada (sem decidir)

Desenhar liveness como parte do pacote §10, não como operação: lote
permissionless com recompensa escalonada desde o início (mesmo que o
keeper primário seja próprio), e medir o custo real de execução (gás +
recompensa mínima que atrai terceiro) junto do M4. Dead-man FLAT só se
o fechamento for executável por caminho mais simples que o lote;
senão é defesa que depende do mesmo ator que faltou. Decidir junto com
o pacote §10 e a Tese 4 (reconciliação já assume keeper que pode falhar).

## O que o responsável pelo projeto precisa decidir (Tese 35)

1. Lote permissionless com bounty escalonado entra no desenho do pacote
   §10, ou keeper único/owner basta na fase inicial?
2. Teto da recompensa (% do NAV) e quem paga: NAV, reserva ou taxa?
3. Dead-man switch (fechar o short se o lote atrasar X horas) é
   aceitável sabendo que desliga o hedge — e quem executaria o fecho?
4. Mint/resgate durante a falha: fila congela, precifica com L derivado
   ou pausa (conversa com a Tese 4)?

## Ressalvas

Probabilidade e duração de falha não estimadas (custo condicional, não
risco esperado); recompensa de 0,1% é grade sem fonte e gás/MEV do
resgate fora do modelo; caminhos à mão sem história real (M9 — a
frequência de semanas de ±50% decide o peso disto); morte só no
fechamento semanal (fronteiras otimistas, pico intra-semana fora);
funding constante (M8); mint/resgate durante a falha não modelado;
FLAT1 assume fechamento executável no fim da semana 1, justamente o
ponto fraco apontado acima.
