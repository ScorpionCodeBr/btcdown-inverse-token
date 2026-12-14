# Tese 134 — Impacto permanente sob expoente α < 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t134_permanente_expoente.py`
> (semente fixa 134), cenário 147 cruza os mesmos.

## A pergunta

A T133 ressalvou p > 0 sob α < 2 fora da grade: a
T130 mediu a fração permanente p só na quadrática
(α = 2) e a T133 mediu o expoente sem p. Aqui o
impacto é γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)),
com α ∈ {1,5; 1,75} (A150/A175), p ∈ {0; 0,5; 1}
(P00/P50/P100), casado com a quadrática a trade de
m = 10% do NAV, γ-eq = 0,08, n ∈ {1; 4; 8} fatias,
c = 10 bps, s = 0 com s* derivado por célula.
Fatiar só corta a parte temporária: a economia
prevista escala com (1−p)·(1−n^−(α−1)). A n = 1 o
p é irrelevante e a p = 1 o n é irrelevante — as
células redundantes não são simuladas (o BE de
P100 é zero por identidade e a base de P50/P100 é
a linha P00 n = 1). Pares BT9D15, BT9D20 (âncora)
e BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e
A75 no BT9D20; L1 diário e oráculo BT3 na mesma
forma/n (comparação justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000 caminhos
AR(1) de 90 dias por forma (σ = 3,5%/dia, histórico
prévio de 90 dias, fase inicial aleatorizada 0–60
dias, NAV inicial US$ 90.000). Trocas medianas 3 nas
três formas; fração mediana de dias φ<0 de
50,0–50,6%. Identidades em self-check: n = 1
qualquer p igual; p = 1 qualquer n igual a n = 1;
custo a p = 0,5 pelo fator 0,5 + 0,5/n^(α−1) nos
dois α, além das identidades de expoente da T133.

## Os números

- **O desconto (1−p) compõe com α sem surpresa.**
  Âncora, n = 4, mediana das 12 células: s* cai de
  US$ 19,86 (A150P00) para US$ 10,71 (A150P50) e
  de US$ 30,67 (A175P00) para US$ 16,51 (A175P50),
  e é zero a p = 1 por identidade. A razão
  s*(p = 0,5)/s*(p = 0) por célula tem mediana
  0,53–0,54 nos dois α (n = 4; 0,52 a n = 8) —
  perto do 0,5 previsto pela fórmula, levemente
  acima pelo realimentação do NAV e por s* ser
  razão de medianas. A economia mediana segue o
  mesmo desconto (A150 n = 4: US$ 894 → 467;
  A175: US$ 1.380 → 719).
- **A vantagem da banda a n = 1 não depende de p**
  (identidade) e replica a T133 com semente nova:
  vantagem mediana da âncora sobre o L1 de
  US$ 4.343 (A150) e US$ 4.090 (A175); arrasto
  mediano da âncora US$ 2.633/2.858 contra
  US$ 5.993/5.926 do L1. O L1 segue com s* uma
  ordem abaixo (n = 4: US$ 5,58/7,07 a p = 0,
  US$ 2,75/3,55 a p = 0,5).
- **Dose forte segue sem licença em todo p.**
  UT45 contra a âncora: diferença mediana de NAV
  de −US$ 191/−171 a n = 1 (A150/A175) e de
  −US$ 247 a −197 a n = 4/8 com p = 0 ou 0,5,
  vencendo em no máximo 2 das 12 células. Nem
  fatiar nem o p resgatam o UT45.
- **O teto não se move, de novo.** BT9D15UT675
  ganha fração vencendo da âncora em 12/12 células
  e BT9D25 em 0/12, com p90 do desvio máximo de
  14,9% (D15) e 24,7% (D25) do NAV, também a
  n = 4 com p = 0,5. p é decisão de
  execução/orçamento, não de promessa.

## Leitura

A ressalva da T133 fecha a favor do candidato:
BT9D20UT675 segue, e o orçamento de TWAP é
s*(α, n)·(1−p) aproximadamente também sob
α < 2 — a composição das duas ressalvas (T130 ×
T133) é multiplicativa e sem inversão: α fixa o
tamanho do bolo (s* n = 4 de ~US$ 20 a α = 1,5 a
~US$ 31 a α = 1,75, a p = 0) e p fixa a fração
que fatiar alcança. Cotar a venue (M4) continua
precisando da curva inteira (forma/expoente,
nível, p, s); esta grade só mostra que nenhum
cruzamento α × p resgata o diário nem a dose
forte. UT45 fora do candidato até evidência fora
do ruído. Teto D15/D20 pela promessa declarada,
como na T126. Nada disto decide a Fase 2; prepara
a decisão junto da T26, T36, T90–T133 e do
pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ-eq fixo em
0,08, m fixo em 10% (m ≠ 10% com α ≠ 3/2 segue
fora da grade), p fino (0,25/0,75) fora da grade
e p estilizado (permanente real pode ser
descoberta de preço, não custo), hedge parcial e
movimento de preço durante o TWAP não modelados,
impacto como fração do NAV (supõe profundidade
escalando com o vault; capacidade é a T43), s* é
razão de medianas e não mediana da razão, c
correlacionado com |r|, rebate maker (c negativo),
teto entre 15% e 25%, alvo só-teto entre 4,5% e
6,75% e piso entre 0,50 e 0,75 fora da grade;
vencedor de grade tem viés de seleção e medianas
de 2.000 caminhos têm erro de amostragem —
diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é a razão ~0,53 do desconto
(1−p) nos dois α, o UT45 abaixo da âncora em
todo p e o p90 imóvel, não o NAV mediano célula
a célula); desvio máximo medido só no fechamento
diário pós-decisão, pico intradia e pré-chamada
maiores; parte do ganho do reforço é dose de λ,
não economia de custo, e pode não sobreviver a
outra janela/largura de rampa; funding fora do
NAV; se a chamada diária já acontece por outro
motivo, o F marginal é ~zero e teto apertado/dose
forte vencem por construção; fronteira de
liquidação com delta derivado não medida além do
desvio; captura é razão de medianas contra
oráculo sem teto/piso; piso zero, liquidação C1
não modelada além do zero do NAV.
