# Tese 155 — curva em w do c correlacionado com
|r| na mesma semente, sob expoente α < 2

> Tese radical (2026-12-15), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t155_c_estresse_curva_w.py`
> (semente fixa 155), cenário 168 cruza os mesmos.

## A pergunta

A T153 mediu w = 1 (semente 153) e a T154 mediu
w = 0,5 (semente 154): o ganho pareado a w = 0,5
saiu ~1/3 do de w = 1, mas a comparação cruzava
sementes, então a curvatura era sugestiva, não
medida. Esta tese mede w ∈ {0 (fixo); 0,5 LIN;
1 LIN; 0,5 QUAD; 1 QUAD} (c̄ = 10 bps,
c_t = c̄·((1−w) + w·|r_t|/E|r|) LIN ou
c̄·((1−w) + w·r_t²/E[r²]) QUAD, média = c̄) na
mesma semente e grade: α ∈ {1,5; 1,75},
γ-eq = 0,08, m = 10%, p ∈ {0; 0,5}, n ∈ {1; 4}
fatias (células redundantes não simuladas), pares
BT9D15/BT9D20 (âncora)/BT9D25 em UT675, UT45 nos
pares BT9D20/BT9D25 e A75 no BT9D20; L1 diário e
oráculo BT3 na mesma forma/c/n. Pergunta: ganho
pareado e perda de NAV crescem linear em w (a
w = 0,5, metade do de w = 1) ou a curva é
sublinear/convexa?

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²), F̄ ∈ {10; 50}
US$/chamada, formas GEOM, MIN25 e FIXO (média 30
dias, φ = −0,4/+0,4), 2.000 caminhos AR(1) de 90
dias por forma (σ = 3,5%/dia, NAV inicial
US$ 90.000). Identidades em self-check: média
incondicional de c_t = c̄ a w ∈ {0,5; 1}, w = 0
idêntico ao c fixo, salto único +10% cobra
exatamente c̄·(0,5 + 0,5·|r|/E|r|) LIN w = 0,5
(idem QUAD com r²/E[r²]), além das identidades de
expoente e permanente da T133/T134.

## Os números

- **Na mesma semente, a curva é quase linear — o
  ~1/3 era ruído entre sementes.** Ganho pareado
  mediano da vantagem da âncora sobre o L1 contra
  o c fixo: +US$ 51 (LIN w = 0,5, positivo em
  62/72 células) e +US$ 84 (LIN w = 1, 66/72);
  +US$ 63 (QUAD w = 0,5, 63/72) e +US$ 112 (QUAD
  w = 1, 62/72). A razão ganho(0,5)/ganho(1) é
  0,61 (LIN) e 0,56 (QUAD) — levemente acima da
  metade linear, longe do ~1/3 sugerido cruzando
  as sementes 153/154. Vantagem mediana da âncora:
  US$ 4.005 (fixo) → 4.041/4.078 (LIN 0,5/1) e
  4.071/4.047 (QUAD 0,5/1; a mediana QUAD não é
  monótona, o ganho pareado é).
- **A perda absoluta também interpola ~linear.**
  Contra o c fixo de mesma média, o NAV mediano
  cai US$ 58/144 (LIN w = 0,5/1) e US$ 136/288
  (QUAD) na âncora, contra US$ 114/224 e
  US$ 196/392 no L1 — razão perda(0,5)/perda(1) de
  0,40–0,47 na âncora. Em c efetivo sobre o giro
  mediano (~US$ 179 mil âncora): ~13/18 bps (LIN)
  e ~18/26 bps (QUAD) em vez dos 10 de média.
  Cotar c efetivo com w estimado continua seguro
  para orçamento (M4), agora com a curva medida
  numa semente só.
- **UT45 negativo nos cinco c nesta semente.**
  Diferença mediana UT45 − âncora de −US$ 157
  (fixo), −149/−141 (LIN 0,5/1) e −136/−94 (QUAD
  0,5/1), com 18–25/72 células positivas — sinal
  oscilando entre as sementes 134–155, sem dose
  forte vencedora.
- **s* quase invariante a w.** O s* da âncora a
  n = 4, p = 0 (GEOM, F̄ = 50) fica em
  US$ 20,09/17,63/17,06/17,56/18,42 (A150) e
  US$ 28,18/28,86/28,04/28,28/25,65 (A175) a
  fixo/LIN0,5/LIN1/QUAD0,5/QUAD1 — fatiar
  economiza impacto, e o termo c·giro é o mesmo
  fatiado ou não.
- **O teto não se move.** Desvio máximo mediano do
  BT9D15UT675 abaixo do da âncora em 72/72 células
  e o do BT9D25 em 0/72, nos cinco c, p90 de 14,9%
  (D15) e 24,7% (D25) do NAV. w é decisão de
  venue/orçamento, não de promessa.

## Leitura

BT9D20UT675 segue: medidos w = 0,5 e w = 1 na
mesma semente, ganho pareado e perda absoluta
crescem quase linear em w, então interpolar c
efetivo entre o fixo e w = 1 com um w estimado da
venue é seguro para orçamento (M4) — a curvatura
forte sugerida cruzando sementes não se confirma.
Com T151+T152+T153+T154, c está fechado em nível,
inclinação, forma, peso e curva. UT45 fora do
candidato até evidência fora do ruído. Teto
D15/D20 pela promessa declarada. Nada disto decide
a Fase 2; prepara a decisão junto da T26, T36,
T90–T154 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): grade, não estimativa
nem cotação de keeper/gas/venue (M4) — w = 0,25/
0,75, c correlacionado com desvio
acumulado/regime/tamanho do trade, teto entre 15%
e 25%, alvo só-teto entre 4,5% e 6,75% e piso
entre 0,50 e 0,75 fora da grade, hedge parcial e
movimento de preço durante o TWAP não modelados,
s* é razão de medianas; medianas de 2.000 caminhos
têm erro de amostragem — o sinal robusto é a
vantagem acima de US$ 4,0 mil nos cinco c e a
razão ganho(0,5)/ganho(1) perto de 0,5–0,6, não a
contagem do UT45, que oscilou entre as sementes
134–155; desvio máximo só no fechamento diário
pós-decisão; funding fora do NAV. Sem deploy, sem
dinheiro real.
