# Tese 138 — n = 8 fatias sob expoente α < 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t138_n8_alfa.py`
> (semente fixa 138), cenário 151 cruza os mesmos.

## A pergunta

A T137 ressalvou n = 8 fora da grade: as
T129/T134–T137 mediram o TWAP só a n ∈ {1; 4} sob
α < 2 (a T135 incluiu n = 8 só nas identidades do
salto único). Aqui α ∈ {1,5; 1,75} (A150/A175),
γ-eq = 0,08 (G08 — 40 bps extras num trade de 10%
do NAV), m = 10% do NAV, p ∈ {0; 0,5} (P00/P50),
impacto γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)),
n ∈ {1; 4; 8} fatias, c = 10 bps, s = 0 com s*
derivado por célula. A previsão é retorno
decrescente forte: o fator de impacto a p = 0 cai
de 1 para 0,50/0,35 (A150, n = 4/8) e 0,35/0,21
(A175), então a segunda dobra economiza bem menos
que a primeira — o s* marginal de 4→8 (economia
extra ÷ (4 × chamadas)) deve ficar perto de 1/5
do s* médio de 1→4. A pergunta é quanto vale essa
segunda dobra, se ela separa a dose forte ou move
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
de dias φ<0 de 50,0%/50,0%/51,1%. Identidades em
self-check: custo pelo fator p + (1−p)/n^(α−1) em
n = 4/8 nos dois α, n = 1 qualquer p igual, p = 1
qualquer n igual, casamento exato a trade = m =
10%, além das identidades de expoente da T133.

## Os números

- **A segunda dobra vale ~1/5 da primeira.**
  Âncora, p = 0, mediana das 12 células: s* médio
  por fatia extra vai de US$ 18,79 (n = 4) para
  10,34 (n = 8) em A150 e de 27,34 para 14,20 em
  A175; a economia total sobe de US$ 845 para
  1.085 (A150) e de 1.230 para 1.491 (A175). O s*
  marginal de 4→8 tem mediana de US$ 4,32 (A150)
  e 4,71 (A175) — 23%/17% do s* de 1→4, perto do
  previsto pela forma do fator (22%/17%). A
  p = 0,5 o marginal cai para US$ 2,26/2,32
  (s* médio n = 8: 5,60/7,60). Ou seja: se a ordem
  extra custa mais que ~US$ 4–5 (p = 0) ou ~US$
  2,3 (p = 0,5), parar em 4 fatias; o orçamento
  da primeira dobra não autoriza a segunda.
- **Nenhum n resgata o diário.** Vantagem mediana
  da âncora sobre o L1 no mesmo n: US$ 4.183
  (n = 1) → 3.553 (n = 4) → 3.370 (n = 8) em A150
  p = 0, e US$ 3.884 → 3.276 → 3.152 em A175.
  Fatiar ajuda o diário também, mas a vantagem da
  banda segue acima de ~US$ 3,1 mil em todo n.
- **Dose forte sem separação, de novo.** UT45
  contra a âncora: diferença mediana entre −US$
  11 e +US$ 41 nas 10 combinações α × p/n (70/120
  células vencendo, mediana geral +US$ 20) — sinal
  positivo nesta semente, negativo na 137, em
  torno de zero nas 134–136. n = 8 não separa o
  UT45; o nível entre sementes segue oscilando
  mais que o efeito.
- **O teto não se move.** BT9D15UT675 ganha
  fração vencendo da âncora em 119/120 células
  (exceção GEOM-QUAD-F50 A150 n = 4: 0,8920 contra
  0,8925 — empate dentro do ruído) e BT9D25 em
  0/120, com p90 do desvio máximo mediano de
  14,9% (D15) e 24,7% (D25) do NAV, em todo
  α/p/n. n é decisão de execução/orçamento, não
  de promessa.

## Leitura

A ressalva da T137 fecha a favor do candidato:
BT9D20UT675 segue, e o orçamento de TWAP ganha o
termo de n explícito — s* médio por fatia extra
cai de ~US$ 19/27 (n = 4, p = 0) para ~US$ 10/14
(n = 8), mas a decisão de dobrar de 4 para 8 se
faz pelo marginal (~US$ 4,3–4,7 a p = 0, ~US$ 2,3
a p = 0,5), não pela média. Combinado com as
escalas das T134–T137 — s*(α, n)·(1−p)·
(m/0,10)^(2−α)·(γ/0,08) —, cotar a venue (M4)
precisa da curva inteira e do custo s por ordem
extra: é o s cotado contra o marginal que decide
n ∈ {4; 8}, e errar essa comparação por usar a
média superestima o valor da segunda dobra em
~2,4–3x. UT45 fora do candidato até evidência
fora do ruído (sinal negativo, zero, positivo,
negativo e positivo nas sementes 134–138). Teto
D15/D20 pela promessa declarada, como na T126.
Nada disto decide a Fase 2; prepara a decisão
junto da T26, T36, T90–T137 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ fino
(0,02/0,12), m ≠ 10% sob γ ≠ 0,08, p fino sob
γ ≠ 0,08 e n = 16 fora da grade e p estilizado
(permanente real pode ser descoberta de preço, não
custo), hedge parcial e movimento de preço durante
o TWAP não modelados (com n = 8 a janela de
execução é mais longa, o que torna essa ressalva
mais pesada — o marginal medido é teto, não piso),
impacto como fração do NAV (supõe profundidade
escalando com o vault; capacidade é a T43), s* é
razão de medianas e não mediana da razão, e o
marginal 4→8 é diferença de economias medianas,
c correlacionado com |r|, rebate maker (c
negativo), teto entre 15% e 25%, alvo só-teto
entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora
da grade; vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de amostragem
— diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é o marginal ~1/5 do s* de
1→4 nos dois α, a vantagem da banda acima de
US$ 3 mil em todo n e o p90 imóvel, não o NAV
mediano célula a célula nem a contagem do UT45,
que trocou de sinal entre as sementes 134–138);
desvio máximo medido só no fechamento diário
pós-decisão, pico intradia e pré-chamada maiores;
parte do ganho do reforço é dose de λ, não
economia de custo, e pode não sobreviver a outra
janela/largura de rampa; funding fora do NAV; se
a chamada diária já acontece por outro motivo, o
F marginal é ~zero e teto apertado/dose forte
vencem por construção; fronteira de liquidação
com delta derivado não medida além do desvio;
captura é razão de medianas contra oráculo sem
teto/piso; piso zero, liquidação C1 não modelada
além do zero do NAV.
