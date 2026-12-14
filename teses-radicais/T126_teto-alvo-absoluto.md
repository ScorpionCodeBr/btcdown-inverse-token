# Tese 126 — Teto diferente de 20% com alvo absoluto só no teto

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t126_teto_alvo_absoluto.py`
> (semente fixa 126), cenário 139 cruza os mesmos.

## A pergunta

A T125 ressalvou teto ≠ 20% com alvo absoluto fora
da grade: UT15 = A75 só vale a 20% (15% do NAV =
75% do teto). Se o alvo no teto é absoluto
(UT675/UT45: resíduo ≤ 6,75%/4,5% do NAV na
chamada de teto), o teto em si ainda importa — ou
a dose desacopla a promessa do gatilho? Pares
BT9D15, BT9D20 (âncora), BT9D25, BT6D15 e BT15D25,
cada um em parcial, A75 só-teto (alvo de 75% do
teto: 11,25%/15%/18,75% do NAV conforme o teto) e
UT675/UT45.

## O desenho medido

Referências L1 diário, BT9 sem teto e oráculo BT3.
Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, c = 10 bps sobre
|trade|, formas GEOM, MIN25 e FIXO (média 30 dias,
φ = −0,4/+0,4), 2.000 caminhos AR(1) de 90 dias
por forma (σ = 3,5%/dia, histórico prévio de 90
dias, fase inicial aleatorizada 0–60 dias, NAV
inicial US$ 90.000). Trocas medianas 3 nas três
formas; fração mediana de dias φ<0 de 48,9%
(GEOM) e 50,0% (MIN25/FIXO). Identidades de
sanidade em self-check: UT1125 = A75 a teto 15% e
UT1875 = A75 a teto 25%, resultado idêntico no
salto +20%; no salto +10% o BT9D25 nem chama
(desvio 22,2% < teto 25%, trade parcial 5,6% <
banda 9%), com ou sem UT45.

## Os números

- **O teto manda no teto da promessa; a dose, na
  confiabilidade — são eixos separados, não
  substitutos.** O p90 do desvio máximo carregado
  segue o teto em todas as variantes com reforço:
  D15 14,9%, D20 19,8%, D25 24,6–24,7% do NAV —
  UT675 e A75 têm p90 praticamente igual no mesmo
  par (diferença ~0,1 ponto; contra o parcial, o
  reforço corta 4,7–10,6 pontos). Já a fração
  vencendo o L1 responde à dose: UT675 ganha do
  A75 em 10–12 de 12 células por par (+0,30 a
  +3,15 pontos nos pares BT9), pagando
  US$ 4,7–10,3 mil de giro. Alvo absoluto não
  desacopla a promessa do teto: ele fixa o resíduo
  **quando** o teto dispara; quem fixa o pior
  desvio carregado é o teto.
- **Teto apertado compra promessa e confiabilidade,
  pagando NAV.** BT9D15UT675 contra a âncora
  BT9D20UT675: fração vencendo ganha nas 12
  células (+0,25 a +2,30 pontos), desvio médio
  0,65–0,71 ponto menor, p90 14,9% contra 19,8% —
  mas NAV mediano perde nas 12 (−US$ 159,08 a
  −US$ 510,51), com 17 chamadas contra 15,
  disparos de teto 8–9 contra 4 e giro
  US$ 7,4–10,3 mil maior. Não é dominância: é
  preço declarado pela promessa mais forte.
- **Teto folgado economiza giro e perde a promessa;
  dose forte não resgata.** BT9D25UT675 contra a
  âncora: NAV mediano ambíguo (ganha 6 de 12,
  −US$ 279,55 a +US$ 556,67), 14 chamadas, giro
  US$ 5,7–6,9 mil menor — mas fração vencendo
  perde nas 12 células (−0,10 a −2,50 pontos),
  desvio médio 0,51–0,58 ponto maior e p90
  24,6–24,7%. Nem o UT45 fecha o buraco: o
  BT9D25UT45 perde fração vencendo nas 12 células
  tanto do BT9D20UT675 (−0,05 a −2,00 pontos)
  quanto do BT9D20UT45 (−0,40 a −1,85), mesmo
  ganhando NAV mediano em 10 de 12 contra este
  último com US$ 6,5–8,7 mil menos giro. Como na
  largura (T124/T125), frequência de gatilho não
  se compensa com dose.
- **Extremos confirmam o padrão.** BT6D15UT675 é o
  mais confiável da grade (fração vencendo ganha
  11 de 12 da âncora, empata 1; desvio médio
  ~1,29 ponto menor; p90 14,9%) e o mais caro:
  23 chamadas, giro US$ 29,9–32,4 mil maior, NAV
  mediano perde 11 de 12 (−US$ 887,17 a
  +US$ 71,89). BT15D25UT675/UT45 chama só 8× e
  economiza US$ 34,7–39,5 mil de giro, com NAV
  ambíguo, mas fração vencendo −2,95 a −9,85
  pontos atrás da âncora nas 12 células e desvio
  médio 1,85–1,97 ponto maior.

## Leitura

A promessa tem dois números declarados, não um:
o **teto** (pior desvio carregado, p90 ≈ teto) e
o **alvo absoluto no disparo** (resíduo ≤ 6,75%
ou 4,5% do NAV ali, que compra confiabilidade).
Candidato segue BT9D20UT45/UT675; D15 só se a
promessa declarada for p90 ≤ 15% do NAV, aceitando
o custo em NAV/chamadas medido acima; D25 só se a
promessa for explicitamente mais fraca em troca de
giro — dose forte no teto folgado não devolve a
confiabilidade do teto de 20%. Nada disto decide a
Fase 2; prepara a decisão junto da T26, T36,
T90–T125 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas (M4) — teto entre 15% e
25%, alvo só-teto entre 4,5% e 6,75%, piso entre
0,50 e 0,75 e c ≠ 10 bps fora da grade; vencedor
de grade tem viés de seleção e medianas de 2.000
caminhos têm erro de amostragem — diferenças
abaixo de ~0,5% não são ranking (o sinal robusto
aqui são o p90 seguindo o teto, o D15 ganhando
fração vencendo e perdendo NAV nas 12 células, e
o D25/UT45 não resgatando a fração vencendo, não
o NAV mediano célula a célula); desvio máximo
medido só no fechamento diário pós-decisão, pico
intradia e pré-chamada maiores; parte do ganho do
reforço é dose de λ, não economia de custo, e
pode não sobreviver a outra janela/largura de
rampa; funding fora do NAV; se a chamada diária
já acontece por outro motivo, o F marginal é
~zero e teto apertado/dose forte vencem por
construção; fronteira de liquidação com delta
derivado não medida além do desvio; captura é
razão de medianas contra oráculo sem teto/piso;
piso zero, liquidação C1 não modelada além do
zero do NAV.
