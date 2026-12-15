# Tese 140 — γ fino sob expoente α < 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t140_gamma_fino.py`
> (semente fixa 140), cenário 153 cruza os mesmos.

## A pergunta

A T139 ressalvou γ fino (0,02/0,12) fora da grade:
a T137 mediu γ-eq ∈ {0,04; 0,08; 0,16} sob α < 2 e
achou a razão s*(γ)/s*(0,08) seguindo γ/0,08
levemente superlinear. Aqui α ∈ {1,5; 1,75}
(A150/A175), γ-eq ∈ {0,02; 0,04; 0,08; 0,12}
(G02/G04/G08/G12 — 10/20/40/60 bps extras num
trade de 10% do NAV), m = 10% do NAV, p ∈ {0; 0,5}
(P00/P50), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)),
n ∈ {1; 4} fatias, c = 10 bps, s = 0 com s*
derivado por célula. A previsão é interpolação:
s*(0,02)/s*(0,08) ≈ 0,25, s*(0,04)/s*(0,08) ≈ 0,50
e s*(0,12)/s*(0,08) ≈ 1,50, com o mesmo leve
excesso superlinear da T137, e a vantagem da âncora
sobre o L1 encolhendo com γ sem inverter nem no γ
fino. A pergunta é se a escala em γ interpola nos
pontos finos, se o γ fino separa a dose forte ou
move o teto. A n = 1 o p é irrelevante (células
redundantes não simuladas; a base de todo p > 0 é
a linha P00 n = 1 do mesmo α/γ). Pares BT9D15,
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
de dias φ<0 de 48,9%/50,0%/50,0%. Identidades em
self-check: custo linear em γ (razão exata γ/0,08
em qualquer trade, γ ∈ {0,02; 0,04; 0,12; 0,16}),
custo pelo fator p + (1−p)/n^(α−1) nos dois α,
n = 1 qualquer p igual, p = 1 qualquer n igual,
casamento exato a trade = m = 10%, além das
identidades de expoente da T133.

## Os números

- **A escala em γ interpola nos pontos finos.**
  Âncora, n = 4, p = 0, mediana das 12 células:
  s* vai de US$ 5,17 (G02) para 10,60 (G04), 19,50
  (G08) e 28,28 (G12) em A150 e de US$ 7,73 para
  14,63, 27,76 e 42,25 em A175. A razão por célula
  com mediana 0,28/0,52/1,54 (A150) e 0,27/0,54/1,54
  (A175) contra 0,25/0,50/1,50 previstos — o mesmo
  leve excesso superlinear da T137, sem quebra de
  interpolação entre 0,02 e 0,12. A p = 0,5 o s* cai
  para US$ 2,62/4,58/8,81/14,83 (A150) e
  4,04/6,98/13,51/21,95 (A175), com razões
  0,31/0,52/1,72 e 0,32/0,51/1,66 — o topo mais
  superlinear a p = 0,5 é compatível com ruído de
  razão de medianas (intervalo por célula largo).
  Ou seja: o orçamento de TWAP pode usar o termo
  (γ/0,08) interpolado em γ fino sem degrau; a
  γ = 0,02 o s* a n = 4 é só ~US$ 5–8 a p = 0
  (~US$ 3–4 a p = 0,5), então ordem extra cara não
  se paga sob impacto fino.
- **Nenhum γ fino resgata o diário.** Vantagem
  mediana da âncora sobre o L1 a n = 1, p = 0:
  US$ 3.263 (G02) → 3.500 (G04) → 4.192 (G08) →
  4.849 (G12) em A150, e US$ 3.185 → 3.343 → 3.992
  → 4.415 em A175. Mesmo a γ = 0,02 a vantagem da
  banda segue acima de ~US$ 3,1 mil; encolher o
  impacto estreita, não inverte.
- **Dose forte só perto de zero sob γ fino, sem
  separação.** UT45 contra a âncora: diferença
  mediana entre −US$ 121 e +US$ 20 nas 24
  combinações α × γ × p/n (132/288 células
  vencendo, mediana geral −US$ 18). Há gradiente
  em γ — a G02/G04 as medianas ficam entre −47 e
  +20, a G12 todas negativas (−25 a −105) — mas
  nenhum γ fino separa o UT45 de forma estável, e
  o sinal segue oscilando entre as sementes
  134–140.
- **O teto não se move.** BT9D15UT675 ganha
  fração vencendo da âncora em 279/288 células e
  BT9D25 em 0/288, com p90 do desvio máximo
  mediano de 14,9% (D15) e 24,7% (D25) do NAV, em
  todo α/γ/p/n. γ é decisão de execução/orçamento,
  não de promessa.

## Leitura

A ressalva da T139 fecha a favor do candidato:
BT9D20UT675 segue, e o orçamento de TWAP ganha a
interpolação em γ fino — s*(α, n)·(1−p)·
(m/0,10)^(2−α)·(γ/0,08) vale também entre os
pontos da T137, com o leve excesso superlinear
(~0,28 em vez de 0,25 a γ = 0,02; ~1,54 em vez de
1,50 a γ = 0,12). Combinado com as escalas das
T134–T139, cotar a venue (M4) precisa da curva
inteira e do custo s por ordem extra: sob impacto
fino o orçamento por fatia extra é pequeno
(~US$ 5–8 a γ = 0,02, n = 4, p = 0), e é o s cotado
contra o marginal de cada dobra que decide
n ∈ {4; 8; 16}. UT45 fora do candidato até
evidência fora do ruído (sinal oscilando entre as
sementes 134–140; o gradiente em γ sugere, no
máximo, dose forte condicional a γ fino cotado).
Teto D15/D20 pela promessa declarada, como na
T126. Nada disto decide a Fase 2; prepara a decisão
junto da T26, T36, T90–T139 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — m ≠ 10% sob
γ ≠ 0,08, p fino sob γ ≠ 0,08, γ abaixo de 0,02 e
n = 32 fora da grade e p estilizado (permanente
real pode ser descoberta de preço, não custo),
hedge parcial e movimento de preço durante o TWAP
não modelados (o marginal medido é teto, não
piso), impacto como fração do NAV (supõe
profundidade escalando com o vault; capacidade é
a T43), s* é razão de medianas e não mediana da
razão, c correlacionado com |r|, rebate maker
(c negativo), teto entre 15% e 25%, alvo só-teto
entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora
da grade; vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de amostragem
— diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é a interpolação da razão s*(γ)
nos dois α, a vantagem da banda acima de US$ 3 mil
mesmo a γ = 0,02 e o p90 imóvel, não o NAV mediano
célula a célula nem a contagem do UT45, que oscilou
entre as sementes 134–140); desvio máximo medido
só no fechamento diário pós-decisão, pico intradia
e pré-chamada maiores; parte do ganho do reforço é
dose de λ, não economia de custo, e pode não
sobreviver a outra janela/largura de rampa; funding
fora do NAV; se a chamada diária já acontece por
outro motivo, o F marginal é ~zero e teto
apertado/dose forte vencem por construção;
fronteira de liquidação com delta derivado não
medida além do desvio; captura é razão de medianas
contra oráculo sem teto/piso; piso zero, liquidação
C1 não modelada além do zero do NAV.
