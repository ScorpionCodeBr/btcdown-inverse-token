# Tese 156 — w nos quartos do c correlacionado com
|r| na mesma semente, sob expoente α < 2

> Tese radical (2026-12-15), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t156_c_estresse_w_quartos.py`
> (semente fixa 156), cenário 169 cruza os mesmos.

## A pergunta

A T155 mediu w ∈ {0 (fixo); 0,5; 1} LIN/QUAD na
mesma semente e achou a curva quase linear (razão
ganho(0,5)/ganho(1) de 0,61 LIN e 0,56 QUAD), mas
ressalvou w = 0,25/0,75 fora da grade: entre os
pontos medidos podia haver curvatura. Esta tese
mede w ∈ {0 (fixo); 0,25; 0,5; 0,75; 1} LIN e QUAD
(c̄ = 10 bps, c_t = c̄·((1−w) + w·|r_t|/E|r|) LIN
ou c̄·((1−w) + w·r_t²/E[r²]) QUAD, média = c̄) na
mesma semente e grade: α ∈ {1,5; 1,75},
γ-eq = 0,08, m = 10%, p ∈ {0; 0,5}, n ∈ {1; 4}
fatias (células redundantes não simuladas), pares
BT9D15/BT9D20 (âncora)/BT9D25 em UT675, UT45 nos
pares BT9D20/BT9D25 e A75 no BT9D20; L1 diário e
oráculo BT3 na mesma forma/c/n. Pergunta: ganho
pareado e perda de NAV seguem a reta em w nos
quartos (ganho(w) ≈ w·ganho(1)) ou há curvatura
entre os pontos da T155?

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²), F̄ ∈ {10; 50}
US$/chamada, formas GEOM, MIN25 e FIXO (média 30
dias, φ = −0,4/+0,4), 2.000 caminhos AR(1) de 90
dias por forma (σ = 3,5%/dia, NAV inicial
US$ 90.000). Identidades em self-check: média
incondicional de c_t = c̄ a w ∈ {0,25; 0,5; 0,75;
1} nas duas formas, w = 0 idêntico ao c fixo,
salto único +10% cobra exatamente
c̄·(0,5 + 0,5·|r|/E|r|) LIN w = 0,5 (idem QUAD com
r²/E[r²]), além das identidades de expoente e
permanente da T133/T134.

## Os números

- **Nos quartos, a reta se confirma ponto a
  ponto.** Ganho pareado mediano da vantagem da
  âncora sobre o L1 contra o c fixo: LIN
  +US$ 21/+45/+66/+93 a w = 0,25/0,5/0,75/1
  (positivo em 61–65/72 células) e QUAD
  +US$ 38/+78/+126/+158 (60–68/72). As razões
  ganho(w)/ganho(1) são 0,23/0,48/0,71 (LIN) e
  0,24/0,49/0,80 (QUAD) contra 0,25/0,50/0,75 da
  reta — sem curvatura sistemática entre os
  pontos da T155. Vantagem mediana da âncora:
  US$ 3.678 (fixo) → 3.700/3.714/3.739/3.771
  (LIN) e 3.714/3.759/3.797/3.852 (QUAD), mínimo
  US$ 1.666 nas 72 células a c fixo, subindo com w.
- **A perda absoluta também é linear nos quartos.**
  Contra o c fixo de mesma média, o NAV mediano
  cai US$ 36/73/111/138 (LIN w = 0,25/0,5/0,75/1)
  e US$ 72/127/187/258 (QUAD) na âncora, contra
  US$ 56/114/170/227 e US$ 101/201/311/407 no L1.
  Em c efetivo sobre o giro mediano (~US$ 180 mil
  âncora): ~12/14/16/18 bps (LIN) e ~14/17/20/24
  bps (QUAD) em vez dos 10 de média — interpolar
  c efetivo em w é seguro em qualquer quarto (M4).
- **UT45 negativo nos nove c nesta semente.**
  Diferença mediana UT45 − âncora de −US$ 49
  (fixo) a −US$ 81 (LIN w = 1) e −US$ 119 (QUAD
  w = 1), com 20–29/72 células positivas — sinal
  oscilando entre as sementes 134–156, sem dose
  forte vencedora, e w maior não resgata o UT45.
- **s* quase invariante a w.** O s* da âncora a
  n = 4, p = 0 (GEOM, F̄ = 50) fica em
  US$ 20,82–22,53 (A150) e US$ 29,45–32,74 (A175)
  nos nove c, sem gradiente em w — fatiar
  economiza impacto, e o termo c·giro é o mesmo
  fatiado ou não.
- **O teto não se move.** Desvio máximo mediano do
  BT9D15UT675 abaixo do da âncora em 72/72 células
  e o do BT9D25 em 0/72, nos nove c, p90 de 14,9%
  (D15) e 24,7% (D25) do NAV. w é decisão de
  venue/orçamento, não de promessa.

## Leitura

BT9D20UT675 segue: medidos os quartos na mesma
semente, ganho pareado e perda absoluta seguem a
reta em w ponto a ponto, então interpolar c
efetivo entre o fixo e w = 1 com um w estimado da
venue é seguro para orçamento (M4) em qualquer
quarto — a ressalva w = 0,25/0,75 da T155 está
fechada. Com T151–T155, c está fechado em nível,
inclinação, forma, peso, curva e quartos. UT45
fora do candidato até evidência fora do ruído.
Teto D15/D20 pela promessa declarada. Nada disto
decide a Fase 2; prepara a decisão junto da T26,
T36, T90–T155 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): grade, não estimativa
nem cotação de keeper/gas/venue (M4) — c
correlacionado com desvio acumulado/regime/tamanho
do trade, teto entre 15% e 25%, alvo só-teto entre
4,5% e 6,75% e piso entre 0,50 e 0,75 fora da
grade, hedge parcial e movimento de preço durante
o TWAP não modelados, s* é razão de medianas;
medianas de 2.000 caminhos têm erro de amostragem
— o sinal robusto é a vantagem acima de US$ 3,6
mil nos nove c e as razões ganho(w)/ganho(1)
perto da reta, não a contagem do UT45, que oscilou
entre as sementes 134–156; desvio máximo só no
fechamento diário pós-decisão; funding fora do
NAV. Sem deploy, sem dinheiro real.
