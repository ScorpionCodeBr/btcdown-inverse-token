# Tese 141 — n = 32 fatias sob expoente α < 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t141_n32_alfa.py`
> (semente fixa 141), cenário 154 cruza os mesmos.

## A pergunta

A T140 ressalvou n = 32 fora da grade: a T139 mediu
o TWAP a n ∈ {1; 4; 8; 16} sob α < 2 e achou a
terceira dobra (8→16) valendo ~1/3 da segunda por
ordem extra. Aqui α ∈ {1,5; 1,75} (A150/A175),
γ-eq = 0,08 (G08 — 40 bps extras num trade de 10%
do NAV), m = 10% do NAV, p ∈ {0; 0,5} (P00/P50),
impacto γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)),
n ∈ {1; 4; 8; 16; 32} fatias, c = 10 bps, s = 0 com
s* derivado por célula. A previsão é a quarta dobra
valendo ~1/4 a 1/3 da terceira por ordem extra: o
fator de impacto a p = 0 cai para 0,177 (A150) e
0,074 (A175) a n = 32, e a p = 0,5 o piso permanente
corta o ganho pela metade. A pergunta é quanto vale
a quarta dobra, se ela separa a dose forte ou move
o teto. A n = 1 o p é irrelevante (células
redundantes não simuladas; a base de todo p > 0 é
a linha P00 n = 1 do mesmo α). Pares BT9D15,
BT9D20 (âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20; L1 diário e oráculo
BT3 na mesma forma/n (comparação justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 52,2%/50,0%/50,0%. Identidades em
self-check: custo pelo fator p + (1−p)/n^(α−1) em
n = 4/8/16/32 nos dois α, n = 1 qualquer p igual,
p = 1 qualquer n igual, casamento exato a
trade = m = 10%, além das identidades de expoente
da T133.

## Os números

- **A quarta dobra vale ~1/3 da terceira — e em
  dólares, quase nada.** Âncora, p = 0, mediana das
  12 células: o s* marginal de 16→32 é US$ 0,52
  (A150) e US$ 0,41 (A175), contra US$ 1,53/1,39
  do marginal de 8→16 na mesma semente (razão por
  célula com mediana 0,33/0,31) e US$ 4,30/4,62 do
  de 4→8. A p = 0,5 o marginal de 16→32 cai para
  US$ 0,27/0,21. O s* médio a n = 32 é só
  US$ 3,08/3,81 a p = 0 (US$ 1,53/1,94 a p = 0,5),
  com economia mediana total de US$ 1.431/1.770 em
  90 dias contra n = 1 — a quarta dobra acrescenta
  só ~US$ 100–140 dessa economia. Ou seja: ordem
  extra custando mais que ~US$ 0,5 não se paga na
  quarta dobra; n = 32 só entra se a ordem extra
  for praticamente grátis.
- **Nenhum n resgata o diário.** Vantagem mediana
  da âncora sobre o L1: US$ 4.396 (A150) e
  US$ 4.150 (A175) a n = 1, encolhendo para
  US$ 3.361/3.199 a n = 32 (p = 0) — fatiar ajuda
  também o diário, mas a vantagem da banda segue
  acima de ~US$ 3,1 mil em todo n.
- **Dose forte positiva nesta semente, sem
  separação robusta.** UT45 contra a âncora:
  diferença mediana entre +US$ 13 e +US$ 78 nas 18
  combinações α × p/n (145/216 células vencendo,
  mediana das medianas +US$ 40). É o sinal oposto
  ao da T137/T140 e da mesma ordem de grandeza
  (< 0,1% do NAV): o sinal segue oscilando entre
  as sementes 134–141, e n = 32 não separa o UT45.
- **O teto não se move.** BT9D15UT675 ganha
  fração vencendo da âncora em 216/216 células e
  BT9D25 em 1/216, com p90 do desvio máximo
  mediano de 14,9% (D15) e 24,7% (D25) do NAV, em
  todo α/p/n. n é decisão de execução/orçamento,
  não de promessa.

## Leitura

A ressalva da T140 fecha a favor do candidato:
BT9D20UT675 segue, e a escada de marginais fica
completa até a quarta dobra — cada dobra vale
~1/5 a 1/3 da anterior por ordem extra, e a
16→32 já está na casa dos centavos por ordem
(~US$ 0,4–0,5 a p = 0, ~US$ 0,2–0,3 a p = 0,5).
Combinado com as escalas das T134–T140, cotar a
venue (M4) precisa da curva inteira e do custo s
por ordem extra: é o s cotado contra o marginal
de cada dobra que decide n ∈ {4; 8; 16}, e n = 32
só se s for quase zero — lembrando que o marginal
medido é teto, não piso (janela de execução mais
longa, preço durante o TWAP não modelado). UT45
fora do candidato até evidência fora do ruído
(sinal oscilando entre as sementes 134–141; nesta
semente positivo nas 18 combinações, mas pequeno).
Teto D15/D20 pela promessa declarada, como na
T126. Nada disto decide a Fase 2; prepara a decisão
junto da T26, T36, T90–T140 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — m ≠ 10% sob
γ ≠ 0,08, p fino sob γ ≠ 0,08, γ abaixo de 0,02 e
n = 64 fora da grade e p estilizado (permanente
real pode ser descoberta de preço, não custo),
hedge parcial e movimento de preço durante o TWAP
não modelados (com n = 32 a janela de execução é
ainda mais longa, o que torna essa ressalva mais
pesada — o marginal medido é teto, não piso),
impacto como fração do NAV (supõe profundidade
escalando com o vault; capacidade é a T43), s* é
razão de medianas e o marginal 16→32 é diferença
de economias medianas, c correlacionado com |r|,
rebate maker (c negativo), teto entre 15% e 25%,
alvo só-teto entre 4,5% e 6,75% e piso entre 0,50
e 0,75 fora da grade; vencedor de grade tem viés
de seleção e medianas de 2.000 caminhos têm erro
de amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui é o marginal da
quarta dobra na casa dos centavos nos dois α, a
vantagem da banda acima de US$ 3 mil em todo n e
o p90 imóvel, não o NAV mediano célula a célula
nem a contagem do UT45, que oscilou entre as
sementes 134–141); desvio máximo medido só no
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
