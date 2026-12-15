# Tese 143 — p fino sob γ ≠ 0,08 (interação p × γ)

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t143_p_fino_gamma.py`
> (semente fixa 143), cenário 156 cruza os mesmos.

## A pergunta

A T142 ressalvou p fino sob γ ≠ 0,08 fora da
grade: a T135 mediu p ∈ {0; 0,25; 0,5; 0,75} só a
γ = 0,08, a T137/T140 mediram γ só a p ∈ {0; 0,5},
e o orçamento de TWAP assumiu o desconto (1−p)
independente do nível γ sem nunca medir os dois
juntos nos quartos de p. Aqui α ∈ {1,5; 1,75}
(A150/A175), γ-eq ∈ {0,04; 0,08; 0,16}
(G04/G08/G16), m = 10% do NAV, p ∈
{0; 0,25; 0,5; 0,75} (P00/P25/P50/P75), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)),
n ∈ {1; 4} fatias, c = 10 bps, s = 0 com s*
derivado por célula. A previsão é a razão
s*(p)/s*(0) seguir (1−p) = 0,75/0,50/0,25 em
qualquer γ — na fórmula do fator a economia
fracionária de fatiar é exatamente (1−p), sem
depender de α, γ ou n — e o nível s*(0) escalar
com γ/0,08. A pergunta é se a interação p × γ
confirma o desconto independente de γ, se algum
γ separa a dose forte nos quartos de p ou move o
teto. A n = 1 o p é irrelevante (células
redundantes não simuladas; a base de todo p > 0 é
a linha P00 n = 1 do mesmo α/γ). Pares BT9D15,
BT9D20 (âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20; L1 diário e
oráculo BT3 na mesma forma/n (comparação justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 48,9%/50,0%/48,9%. Identidades em
self-check: custo pelo fator p + (1−p)/n^(α−1) nos
dois α, economia fracionária
(1−fator(p,n))/(1−fator(0,n)) igual a (1−p) exato
em qualquer α/γ/n, razão de custo entre γ igual a
γ/0,08 em qualquer trade/p, além das identidades
de expoente da T133.

## Os números

- **O desconto (1−p) não depende de γ.** Âncora,
  n = 4, mediana das razões por célula (12 células
  por combinação): s*(p)/s*(0) para p =
  0,25/0,5/0,75 é 0,74/0,52/0,28 (A150, G04),
  0,74/0,48/0,24 (A150, G08) e 0,75/0,51/0,27
  (A150, G16); 0,74/0,52/0,28 (A175, G04),
  0,75/0,50/0,25 (A175, G08) e 0,76/0,49/0,27
  (A175, G16) — contra 0,75/0,50/0,25 previstos,
  desvio de poucos centésimos e sem gradiente em
  γ: nem o impacto barato nem o caro entortam a
  curva em p. O que γ muda é o nível: s* da
  âncora a p = 0 vai de US$ 9,11 (G04) a 19,52
  (G08) a 39,32 (G16) no A150, e de US$ 12,91 a
  28,37 a 55,50 no A175; a p = 0,75 sobra cerca de
  um quarto disso (US$ 2,57–10,58 no A150,
  US$ 3,90–14,27 no A175).
- **Nenhum γ resgata o diário, em nenhum quarto
  de p.** Vantagem mediana da âncora sobre o L1
  acima de ~US$ 3,5 mil em todas as combinações
  α × γ × p/n (mínimo US$ 3.532 no A175, G04,
  n = 4, p = 0; máximo US$ 5.834 no A150, G16,
  n = 1) — impacto barato e p alto não invertem a
  banda.
- **Dose forte negativa nesta semente, sem
  separação robusta.** UT45 contra a âncora:
  diferença mediana entre −US$ 167 e −US$ 8 nas 30
  combinações α × γ/p/n (72/360 células vencendo,
  mediana das medianas −US$ 49/−48 por α). Mesmo
  sinal da T142 e oposto ao da T141, mesma ordem
  de grandeza (< 0,2% do NAV): o sinal segue
  oscilando entre as sementes 134–143, e nenhum
  quarto de p nem γ separa o UT45.
- **O teto não se move.** O desvio máximo mediano
  do BT9D15UT675 fica abaixo do da âncora em
  360/360 células e o do BT9D25 em 0/360, com p90
  do desvio máximo mediano de 14,9% (D15) e 24,7%
  (D25) do NAV, em todo α/γ/p/n. p × γ é decisão
  de execução/orçamento, não de promessa.

## Leitura

A ressalva da T142 fecha a favor do candidato:
BT9D20UT675 segue, e o orçamento de TWAP pode
continuar multiplicativo —
s*(α, n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) — porque
o desconto (1−p) medido nos quartos de p não
muda de forma quando γ dobra ou cai pela metade:
γ escala o nível do s* (~4x de G04 a G16 a
p = 0), p escala a fração que sobra, e os dois
não interagem de forma detectável nesta grade.
Cotar a venue (M4) continua precisando da curva
inteira (α, γ, m, p, s), mas basta cotar os
parâmetros separadamente, sem grade conjunta
p × γ. UT45 fora do candidato até evidência fora
do ruído (sinal oscilando entre as sementes
134–143; nesta semente negativo nas 30
combinações). Teto D15/D20 pela promessa
declarada, como na T126. Nada disto decide a
Fase 2; prepara a decisão junto da T26, T36,
T90–T142 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ abaixo de
0,02, m fino (7,5%/15%) sob γ ≠ 0,08, p fino sob
m ≠ 10% e n = 64 fora da grade e p estilizado
(permanente real pode ser descoberta de preço, não
custo), hedge parcial e movimento de preço durante
o TWAP não modelados (o marginal medido é teto, não
piso), impacto como fração do NAV (supõe
profundidade escalando com o vault; capacidade é a
T43), s* é razão de medianas, c correlacionado com
|r|, rebate maker (c negativo), teto entre 15% e
25%, alvo só-teto entre 4,5% e 6,75% e piso entre
0,50 e 0,75 fora da grade; vencedor de grade tem
viés de seleção e medianas de 2.000 caminhos têm
erro de amostragem — diferenças abaixo de ~0,5% não
são ranking (o sinal robusto aqui é a razão em p
seguindo (1−p) nos três γ e nos dois α, a vantagem
da banda acima de US$ 3,5 mil em toda combinação e
o p90 imóvel, não o NAV mediano célula a célula
nem a contagem do UT45, que oscilou entre as
sementes 134–143); desvio máximo medido só no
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
