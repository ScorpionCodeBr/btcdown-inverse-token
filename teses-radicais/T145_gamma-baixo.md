# Tese 145 — γ abaixo de 0,02 sob expoente α < 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t145_gamma_baixo.py`
> (semente fixa 145), cenário 158 cruza os mesmos.

## A pergunta

A T144 ressalvou γ abaixo de 0,02 fora da grade:
a T140 mediu γ-eq ∈ {0,02; 0,04; 0,08; 0,12} sob
α < 2 e achou a razão s*(γ)/s*(0,08) seguindo
γ/0,08 levemente superlinear, mas o piso da grade
era 0,02 (10 bps extras num trade de 10% do NAV).
Aqui α ∈ {1,5; 1,75} (A150/A175), γ-eq ∈
{0,005; 0,01; 0,02; 0,08} (G005/G010/G020/G080 —
2,5/5/10/40 bps extras num trade de 10% do NAV),
m = 10% do NAV, p ∈ {0; 0,5} (P00/P50), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)),
n ∈ {1; 4} fatias, c = 10 bps, s = 0 com s*
derivado por célula. A previsão é a escala da
T137/T140 extrapolando para baixo:
s*(0,005)/s*(0,08) ~ 0,0625, s*(0,01)/s*(0,08)
~ 0,125 e s*(0,02)/s*(0,08) ~ 0,25; e a vantagem
da âncora sobre o L1 encolhendo com γ sem inverter
nem no γ mais baixo — a γ → 0 o impacto some e
sobram gas e c. A pergunta é se a escala extrapola
abaixo de 0,02, se o γ baixo separa a dose forte
ou move o teto. A n = 1 o p é irrelevante (células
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
de dias φ<0 de 49,4%/50,0%/50,0%. Identidades em
self-check: custo linear em γ (razão exata γ/0,08
em qualquer trade, inclusive 0,005/0,01), custo
pelo fator p + (1−p)/n^(α−1) nos dois α, n = 1
qualquer p igual, p = 1 qualquer n igual,
casamento exato a trade = m = 10%, além das
identidades de expoente da T133.

## Os números

- **A escala em γ extrapola abaixo de 0,02.**
  Âncora, n = 4, p = 0, mediana das razões por
  célula contra γ = 0,08: 0,071/0,065 (A150/A175)
  a γ = 0,005 contra 0,0625 previstos, 0,132/0,128
  a γ = 0,01 contra 0,125 e 0,214/0,222 a
  γ = 0,02 contra 0,25 — os dois pontos novos
  caem sobre a reta γ/0,08 com o mesmo leve excesso
  superlinear da T137/T140, e o ponto de 0,02 fica
  um pouco abaixo nesta semente. Em nível, o s* da
  âncora a p = 0 vai de US$ 1,22/1,75 (γ = 0,005)
  a US$ 18,26/27,57 (γ = 0,08): a γ baixo, fatiar
  vale ~US$ 1–2 por ordem extra — se a venue cotar
  impacto nessa casa, o TWAP é quase irrelevante
  e o s cotado decide sozinho.
- **Nenhum γ baixo resgata o diário.** Vantagem
  mediana da âncora sobre o L1 acima de ~US$ 2,7
  mil nas 24 combinações α × γ × p/n (mínimo
  US$ 2.785, máximo US$ 4.049), encolhendo com γ
  como previsto (mediana das combinações
  ~US$ 2.820 a γ = 0,005 contra ~US$ 3.619 a
  γ = 0,08) sem inverter: mesmo com impacto quase
  zero, gas e c já separam a banda do L1.
- **Dose forte sem separação.** UT45 contra a
  âncora: diferença mediana entre −US$ 147 e
  +US$ 51 nas 48 combinações α × γ × p/n × teto
  (240/576 células vencendo). Mesma ordem de
  grandeza das sementes 134–144 (< 0,2% do NAV):
  o sinal segue oscilando e nenhum γ baixo separa
  o UT45.
- **O teto não se move.** O desvio máximo mediano
  do BT9D15UT675 fica abaixo do da âncora em
  288/288 células e o do BT9D25 em 0/288, com p90
  do desvio máximo mediano de 14,9% (D15) e 24,7%
  (D25) do NAV, em todo α/γ/p/n. γ é decisão de
  execução/orçamento, não de promessa.

## Leitura

A ressalva do γ abaixo de 0,02 fecha a favor do
candidato: BT9D20UT675 segue, e o orçamento
s*(α,n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) extrapola
para baixo até γ = 0,005 sem grade nova — abaixo
disso o s* da âncora já é ~US$ 1–2 e qualquer s
realista domina. Cotar a venue (M4) continua
precisando da curva inteira (α, γ, m, p, s), mas
se o γ cotado vier na casa de 0,005–0,01, fatiar
deixa de ser decisão: n = 1 ou 4 pelo s cotado,
sem TWAP elaborado. UT45 fora do candidato até
evidência fora do ruído (sinal oscilando entre as
sementes 134–145; nesta semente sem separação).
Teto D15/D20 pela promessa declarada, como na
T126. Nada disto decide a Fase 2; prepara a
decisão junto da T26, T36, T90–T144 e do
pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — m fino
(7,5%/15%) sob γ ≠ 0,08, p fino sob m ≠ 10%,
γ abaixo de 0,005 e n = 128 fora da grade e p
estilizado (permanente real pode ser descoberta de
preço, não custo), hedge parcial e movimento de
preço durante o TWAP não modelados (o marginal
medido é teto, não piso), impacto como fração do
NAV (supõe profundidade escalando com o vault;
capacidade é a T43), s* é razão de medianas e a
razão s*(γ)/s*(0,08) é mediana de razões por
célula, c correlacionado com |r|, rebate maker (c
negativo), teto entre 15% e 25%, alvo só-teto
entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora
da grade; vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de amostragem
— diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é a razão de s* sobre a reta
γ/0,08 nos dois pontos novos e nos dois α, a
vantagem da banda acima de US$ 2,7 mil em toda
combinação e o p90 imóvel, não o NAV mediano
célula a célula nem a contagem do UT45, que
oscilou entre as sementes 134–145); desvio máximo
medido só no fechamento diário pós-decisão, pico
intradia e pré-chamada maiores; parte do ganho do
reforço é dose de λ, não economia de custo, e pode
não sobreviver a outra janela/largura de rampa;
funding fora do NAV; se a chamada diária já
acontece por outro motivo, o F marginal é ~zero e
teto apertado/dose forte vencem por construção;
fronteira de liquidação com delta derivado não
medida além do desvio; captura é razão de medianas
contra oráculo sem teto/piso; piso zero,
liquidação C1 não modelada além do zero do NAV.
