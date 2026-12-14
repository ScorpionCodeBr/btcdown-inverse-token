# Tese 121 — Largura da banda com reforço

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t121_largura_reforco.py`
> (semente fixa 121), cenário 134 cruza os mesmos.

## A pergunta

A T120 mediu o reforço também na banda só nos
pares BT9D15, BT9D20 e BT12D20 e ressalvou
BT6/BT15/BT18 com reforço fora da grade. A largura
estreita com dose domina a larga com dose, ou o
reforço resgata a banda larga — menos chamadas,
mesmo teto? O limiar aritmético da T120
(q > banda/teto para o piso morder fora do teto)
vira 0,30/0,45/0,75/0,90 nas larguras
BT6/BT9/BT15/BT18 com teto D20: no BT15D20 o Q75B
está exatamente no limiar e no BT18D20 até o Q90B
está — fora do teto, nenhum dos dois morde.

## O desenho medido

Pares BT6D20, BT9D20 (âncora da T120), BT15D20 e
BT18D20, cada um em cinco variantes: parcial (sem
piso), Q50 e A75 (reforço só no teto) e Q75B/Q90B
(piso fixo em toda chamada). Referências L1 diário,
BT9 sem teto e oráculo BT3. Gas LIN (F ∝ |r|) e
QUAD (F ∝ r²) da T109, F̄ ∈ {10; 50} US$/chamada,
c = 10 bps sobre |trade|, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Trocas medianas 3 e fração mediana de dias φ<0 de
50,0% nas três formas.

## Os números

- **A escada de largura a A75 é chamadas e giro
  contra desvio médio, com o p90 imóvel.** BT6D20:
  21–22 chamadas, giro mediano ~US$ 196 mil, desvio
  médio 5,29% do NAV. BT9D20: 16 chamadas, ~US$ 174
  mil, 5,96%. BT15D20: 10–11 chamadas, ~US$ 141
  mil, 7,34%. BT18D20: 9 chamadas, ~US$ 129 mil,
  7,98%. O p90 do desvio máximo fica em 19,8–19,9%
  nas quatro larguras com qualquer reforço só-teto
  (parcial: 26,6–28,1%) — o teto D20 entrega a
  promessa p90 em qualquer largura; quem muda com a
  largura é o desvio médio e a confiabilidade.
- **A largura ótima inverte com o F̄.** Contra o
  BT9D20A75, o BT15D20A75 perde NAV mediano a
  F̄ = 10 nas 6 células (−US$ 204 a −US$ 63) e ganha
  a F̄ = 50 nas 6 (+US$ 58 a +US$ 538); o BT18D20A75
  ganha em 5 de 6 a F̄ = 50 (−US$ 48 a +US$ 531). O
  BT6D20A75 faz o inverso: a F̄ = 50 perde nas 6
  (−US$ 362 a −US$ 80) e a F̄ = 10 ganha em 4 de 6,
  com fração vencendo o L1 +2,50 a +4,10 pontos.
  Em fração vencendo, porém, a banda larga perde em
  qualquer F̄: BT15D20A75 −2,60 a −7,80 pontos
  contra o BT9D20A75, BT18D20A75 −3,45 a −9,90.
- **O reforço não resgata a confiabilidade da
  banda larga.** O Q75B vence o A75 em fração
  vencendo o L1 nas 48 células (4 larguras × 12),
  +0,10 a +3,20 pontos, pagando US$ 8,2–12,2 mil
  de giro, com 1–2 chamadas a menos e desvio médio
  0,53–0,74 ponto menor; o Q90B vence em 46 de 48
  pagando US$ 13,6–18,3 mil. Mas o BT15D20Q75B
  segue −2,55 a −7,45 pontos atrás do BT9D20Q75B
  em fração vencendo, com desvio médio 1,25–1,31
  ponto maior, e o BT18D20Q75B, −3,80 a −11,30
  pontos e 1,83–1,92 ponto. E o NAV mediano do
  Q75B contra o A75 é negativo justamente nas
  larguras largas (BT15D20: positivo em 1 de 12
  células; BT18D20: 0 de 12).
- **Na banda larga, o "B" é nome, não mecanismo.**
  No BT15D20 o Q75B e no BT18D20 o Q75B/Q90B nunca
  mordem fora do teto (q ≤ banda/teto): todo o
  ganho deles contra o A75 é dose mais forte no
  gatilho de teto — disparos de teto medianos de
  5–7 por 90 dias —, não reforço da chamada comum.
  É o espelho da redundância do Q50B na T120.

## Leitura

Largura e dose não se substituem: a dose entrega
o p90 em qualquer largura e compra confiabilidade
a preço de giro, mas não devolve o desvio médio
nem a fração vencendo que a banda larga entrega
ao espaçar as chamadas. O candidato equilibrado
segue BT9D20A75 (ou Q50/Q75B conforme a promessa,
T120); BT6D20 só se o F̄ real for baixo e a
promessa for confiabilidade; BT15D20 só se o F̄
real for alto e a promessa declarada for p90 +
NAV mediano, aceitando desvio médio ~7,3% e
fração vencendo menor. BT18D20 é quase só-teto
(9 chamadas, 7–8 disparos de teto) e só se
justifica no extremo de F̄. Nada disto decide a
Fase 2; prepara a decisão junto da T26, T36,
T90–T120 e do pacote §10 — e reforça que o M4
(cotar o F real do keeper) é o que escolhe a
largura, não a grade.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos/pisos são grade, não estimativa nem
cotação de keeper/gas (M4) — teto ≠ 20% nas
larguras extremas (BT6D15, BT15D25), resíduo
adaptativo também na banda, piso entre 0,50 e
0,75 e c ≠ 10 bps fora da grade; vencedor de
grade tem viés de seleção e medianas de 2.000
caminhos têm erro de amostragem — diferenças
abaixo de ~0,5% não são ranking (o sinal robusto
aqui é a escada largura × desvio médio com p90
imóvel e a inversão com o F̄, não o NAV mediano
célula a célula); desvio máximo medido só no
fechamento diário pós-decisão, pico intradia e
pré-chamada maiores; parte do ganho da banda
larga é dose de λ, não economia de custo, e pode
não sobreviver a outra janela/largura de rampa;
funding fora do NAV; se a chamada diária já
acontece por outro motivo, o F marginal é ~zero
e a largura estreita vence por construção;
fronteira de liquidação com delta derivado não
medida além do desvio; captura é razão de
medianas contra oráculo sem teto/piso; piso zero,
liquidação C1 não modelada além do zero do NAV.
