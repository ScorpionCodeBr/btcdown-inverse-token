# Tese 153 — c correlacionado com |r| (spread abre
em estresse) sob expoente α < 2

> Tese radical (2026-12-15), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t153_c_estresse.py`
> (semente fixa 153), cenário 166 cruza os mesmos.

## A pergunta

A T152 mediu c taker alto fixo (10/25/50 bps) e
ressalvou: c correlacionado com |r| fora da grade —
o spread abre em estresse, justo quando o
rebalanceamento é forçado pelo teto, então os
US$ 639 de perda da âncora de c = 10 a 50 bps
seriam piso, não teto. Esta tese mede isso com a
MESMA média incondicional: c̄ = 10 bps e
c_t = c̄·((1−w) + w·|r_t|/E|r|) (LIN) ou
c̄·((1−w) + w·r_t²/E[r²]) (QUAD), w ∈ {0; 1 LIN;
1 QUAD} — w = 0 é o c fixo da T151/T152. α ∈
{1,5; 1,75} (A150/A175), γ-eq = 0,08 (G08),
m = 10% do NAV, p ∈ {0; 0,5} (P00/P50), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)), n ∈ {1; 4}
fatias, s = 0 com s* derivado por célula. A
previsão era a âncora negociar nos dias grandes
(banda/teto), o c efetivo dela subir mais que o do
L1 diário e a vantagem da banda encolher à mesma
média. A n = 1 o p é irrelevante (células
redundantes não simuladas). Pares BT9D15, BT9D20
(âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20; L1 diário e oráculo
BT3 na mesma forma/c/n.

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
NAV inicial US$ 90.000). Identidades em
self-check: média incondicional de c_t = c̄ nos
dois w > 0, w = 0 idêntico ao c fixo, salto único
+10% com LIN w = 1 cobra exatamente c̄·|r|/E|r|
sobre o giro, além das identidades de expoente e
permanente da T133/T134.

## Os números

- **A previsão inverte: à mesma média, o estresse
  alarga a vantagem da banda.** A vantagem mediana
  da âncora sobre o L1 sobe de US$ 3.957 (c fixo)
  para US$ 4.113 (LIN) e US$ 4.239 (QUAD), com
  ganho pareado mediano de +US$ 118 (LIN, faixa
  −57 a +246) e +US$ 197 (QUAD, +47 a +457, positivo
  nas 72 células). O motivo: o giro do L1 também é
  proporcional a |r| — ele negocia todo dia, e
  negocia mais justo nos dias em que o spread abre;
  a banda negocia menos vezes e o giro dela não
  cresce tanto com |r| quanto o diário. Correlação
  com estresse pune quem gira sempre, não quem gira
  no teto.
- **O custo absoluto sobe para os dois, ~2x mais no
  diário.** Contra o c fixo de mesma média, o NAV
  mediano cai US$ 128 (LIN) e US$ 235 (QUAD) na
  âncora, contra US$ 247 e US$ 445 no L1. Em c
  efetivo sobre o giro mediano (~US$ 183 mil âncora,
  ~US$ 427 mil L1): a âncora paga como se c fosse
  ~17 bps (LIN) e ~23 bps (QUAD) em vez dos 10 de
  média; o L1, ~16 e ~20 bps. Ou seja, cotar c pela
  média subestima o custo da venue em 1,6–2,3x para
  qualquer regra — a régua da T152 (~US$ 16/bp da
  âncora) sobrevive, mas aplicada ao c efetivo, não
  ao c médio (M4).
- **UT45 sem separação também sob estresse.**
  Diferença mediana UT45 − âncora de −US$ 88 (fixo),
  −US$ 95 (LIN) e −US$ 119 (QUAD), com 7/72, 4/72 e
  3/72 células positivas — spread em estresse não
  cria onde a dose forte ganhe: sinal segue oscilando
  entre as sementes 134–153, negativo nos três c.
- **s* quase invariante à forma de c.** O s* mediano
  da âncora a n = 4, p = 0 fica em
  US$ 19,21/18,42/18,22 (A150) e
  US$ 26,31/27,00/26,78 (A175) a fixo/LIN/QUAD —
  fatiar economiza impacto, e o termo c·giro, fixo
  ou correlacionado, é o mesmo fatiado ou não.
- **O teto não se move.** O desvio máximo mediano do
  BT9D15UT675 fica abaixo do da âncora em 72/72
  células e o do BT9D25 em 0/72, nos três c, com p90
  do desvio máximo mediano de 14,9% (D15) e 24,7%
  (D25) do NAV. Forma de c é decisão de
  venue/orçamento, não de promessa.

## Leitura

A ressalva da T152 fecha a favor do candidato:
BT9D20UT675 segue, e nem o spread que abre em
estresse encolhe a vantagem da banda — alarga,
porque o diário gira 2,3x mais e gira mais nos dias
caros. O que muda é a cotação (M4): pedir c médio
sem a correlação subestima o custo em até ~2,3x;
cotar c efetivo (ponderado por |r| ou r²) ou pedir
o spread em dia de estresse junto. Com T151+T152,
c está fechado em nível (−5 a 50 bps), inclinação
(~US$ 25/bp de vantagem, ~US$ 16/bp de NAV da
âncora) e forma (fixo/LIN/QUAD à mesma média).
UT45 fora do candidato até evidência fora do ruído
(sinal oscilando entre as sementes 134–153). Teto
D15/D20 pela promessa declarada, como na T126.
Nada disto decide a Fase 2; prepara a decisão
junto da T26, T36, T90–T152 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n/c,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — c correlacionado
com o desvio acumulado (não só com |r_t| do dia),
com φ/regime ou com o tamanho do trade fora da
grade, teto entre 15% e 25%, alvo só-teto entre
4,5% e 6,75% e piso entre 0,50 e 0,75 fora da
grade, e p estilizado (permanente real pode ser
descoberta de preço, não custo), hedge parcial e
movimento de preço durante o TWAP não modelados,
impacto como fração do NAV (supõe profundidade
escalando com o vault; capacidade é a T43), s* é
razão de medianas; vencedor de grade tem viés de
seleção e medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui é o ganho pareado
QUAD positivo nas 72 células e a vantagem acima de
US$ 3,9 mil nos três c, não o NAV mediano célula a
célula nem a contagem do UT45, que oscilou entre as
sementes 134–153); desvio máximo medido só no
fechamento diário pós-decisão, pico intradia e
pré-chamada maiores; parte do ganho do reforço é
dose de λ, não economia de custo, e pode não
sobreviver a outra janela/largura de rampa; funding
fora do NAV; se a chamada diária já acontece por
outro motivo, o F marginal é ~zero e teto
apertado/dose forte vencem por construção;
fronteira de liquidação com delta derivado não
medida além do desvio; captura é razão de medianas
contra oráculo sem teto/piso; piso zero, liquidação
C1 não modelada além do zero do NAV.
