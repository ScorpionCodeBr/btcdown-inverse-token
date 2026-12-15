# Tese 154 — peso intermediário w = 0,5 do c
correlacionado com |r| sob expoente α < 2

> Tese radical (2026-12-15), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t154_c_estresse_w50.py`
> (semente fixa 154), cenário 167 cruza os mesmos.

## A pergunta

A T153 mediu só os extremos w ∈ {0; 1 LIN; 1 QUAD}
(c̄ = 10 bps, c_t = c̄·((1−w) + w·|r_t|/E|r|) LIN ou
c̄·((1−w) + w·r_t²/E[r²]) QUAD) e achou que, à mesma
média, o spread em estresse alarga a vantagem da
banda. Venue real mistura componente fixo e
componente de estresse: faltou o meio. Esta tese mede
w = 0,5 LIN e QUAD contra o c fixo na mesma grade:
α ∈ {1,5; 1,75}, γ-eq = 0,08, m = 10%, p ∈ {0; 0,5},
n ∈ {1; 4} fatias (células redundantes não
simuladas), pares BT9D15/BT9D20 (âncora)/BT9D25 em
UT675, UT45 nos pares BT9D20/BT9D25 e A75 no BT9D20;
L1 diário e oráculo BT3 na mesma forma/c/n. Pergunta:
ganho pareado e perda de NAV a w = 0,5 são metade dos
de w = 1 (interpolação linear segura para cotar c
efetivo, M4) ou há curvatura?

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²), F̄ ∈ {10; 50}
US$/chamada, formas GEOM, MIN25 e FIXO (média 30
dias, φ = −0,4/+0,4), 2.000 caminhos AR(1) de 90 dias
por forma (σ = 3,5%/dia, NAV inicial US$ 90.000).
Identidades em self-check: média incondicional de
c_t = c̄ a w = 0,5, w = 0 idêntico ao c fixo, salto
único +10% cobra exatamente c̄·(0,5 + 0,5·|r|/E|r|)
LIN (idem QUAD com r²/E[r²]), além das identidades de
expoente e permanente da T133/T134.

## Os números

- **O meio confirma a direção: vantagem alarga já a
  w = 0,5.** A vantagem mediana da âncora sobre o L1
  sobe de US$ 3.864 (c fixo) para US$ 3.936 (LIN
  w = 0,5) e US$ 3.904 (QUAD w = 0,5), ganho pareado
  mediano de +US$ 44 (LIN, faixa −28 a +144, positivo
  em 64/72 células) e +US$ 64 (QUAD, −99 a +195,
  55/72). Contra a T153 (w = 1, outra semente: +118
  LIN, +197 QUAD), o ganho a w = 0,5 é ~1/3 do de
  w = 1 — sublinear no ganho pareado, mas a comparação
  cruza sementes, então a curvatura é sugestiva, não
  medida na mesma semente.
- **A perda absoluta interpola ~linear.** Contra o c
  fixo de mesma média, o NAV mediano cai US$ 64 (LIN)
  e US$ 123 (QUAD) na âncora, contra US$ 107 e US$ 177
  no L1 — metade (LIN: 64 vs 128 da T153; QUAD: 123 vs
  235) da perda de w = 1. Em c efetivo sobre o giro
  mediano (~US$ 182 mil âncora, ~US$ 427 mil L1): a
  âncora paga como se c fosse ~14 bps (LIN w = 0,5) e
  ~17 bps (QUAD w = 0,5) em vez dos 10 de média,
  entre o fixo e os ~17/23 bps de w = 1. Cotar c
  efetivo continua a régua (M4); w entra como fator de
  interpolação do custo absoluto.
- **UT45 sem separação também no meio.** Diferença
  mediana UT45 − âncora de −US$ 35 (fixo), −US$ 35
  (LIN w = 0,5) e −US$ 25 (QUAD w = 0,5), com 31/72,
  31/72 e 33/72 células positivas — sinal oscilando
  entre as sementes 134–154, sem dose forte vencedora.
- **s* quase invariante a w.** O s* da âncora a n = 4,
  p = 0 (GEOM, F̄ = 50) fica em US$ 15,74/15,74/16,71
  (A150) e US$ 24,64/23,59/23,80 (A175) a
  fixo/LIN/QUAD w = 0,5 — fatiar economiza impacto, e
  o termo c·giro é o mesmo fatiado ou não.
- **O teto não se move.** Desvio máximo mediano do
  BT9D15UT675 abaixo do da âncora em 72/72 células e
  o do BT9D25 em 0/72, nos três c, p90 de 14,9% (D15)
  e 24,7% (D25) do NAV. w é decisão de
  venue/orçamento, não de promessa.

## Leitura

BT9D20UT675 segue: nem no meio do caminho (w = 0,5,
a mistura mais plausível de venue real) o spread em
estresse encolhe a vantagem da banda. O custo
absoluto interpola ~linear em w, então cotar c
efetivo com um w estimado da venue é seguro para
orçamento (M4); o ganho pareado sublinear sugere que
a maior parte do alargamento vem do trecho w → 1,
mas isso cruza sementes e não vira régua. Com
T151+T152+T153, c está fechado em nível, inclinação,
forma e peso. UT45 fora do candidato até evidência
fora do ruído. Teto D15/D20 pela promessa declarada.
Nada disto decide a Fase 2; prepara a decisão junto
da T26, T36, T90–T153 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): grade, não estimativa nem
cotação de keeper/gas/venue (M4) — w entre 0,5 e 1 na
mesma semente, c correlacionado com desvio
acumulado/regime/tamanho do trade, teto entre 15% e
25%, alvo só-teto entre 4,5% e 6,75% e piso entre
0,50 e 0,75 fora da grade, hedge parcial e movimento
de preço durante o TWAP não modelados, s* é razão de
medianas; medianas de 2.000 caminhos têm erro de
amostragem — o sinal robusto é a vantagem acima de
US$ 3,8 mil nos três c e a perda da âncora ~metade
da de w = 1, não a contagem do UT45, que oscilou
entre as sementes 134–154; desvio máximo só no
fechamento diário pós-decisão; funding fora do NAV.
Sem deploy, sem dinheiro real.
