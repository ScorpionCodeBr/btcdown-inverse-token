# Tese 146 — p fino sob m ≠ 10% (interação p × m)

> Tese radical (2026-12-15), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t146_p_fino_m.py`
> (semente fixa 146), cenário 159 cruza os mesmos.

## A pergunta

A T145 ressalvou p fino sob m ≠ 10% fora da grade:
a T135 mediu p ∈ {0; 0,25; 0,5; 0,75} só a
m = 10% e a T136 mediu m ∈ {5%; 10%; 20%} só a
p ∈ {0; 0,5}, e o orçamento de TWAP assumiu o
desconto (1−p) independente do ponto de casamento
m, sem nunca medir os dois juntos nos quartos de
p. Aqui α ∈ {1,5; 1,75} (A150/A175), γ-eq = 0,08
(G080), m ∈ {5%; 10%; 20%} (M05/M10/M20), p ∈
{0; 0,25; 0,5; 0,75} (P00/P25/P50/P75), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)), n ∈ {1; 4}
fatias, c = 10 bps, s = 0 com s* derivado por
célula. A previsão é a razão s*(p)/s*(0) seguindo
(1−p) = 0,75/0,50/0,25 em qualquer m (a economia
de fatiar é proporcional a (1−p) exato na fórmula
do fator) e o nível s*(0) escalando com
(m/0,10)^(2−α). A pergunta é se a interação p × m
confirma o desconto independente de m, se algum m
separa a dose forte nos quartos de p ou move o
teto. A n = 1 o p é irrelevante (células
redundantes não simuladas; a base de todo p > 0 é
a linha P00 n = 1 do mesmo α/m). Pares BT9D15,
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
de dias φ<0 de 50,0% nas três formas. Identidades
em self-check: custo pelo fator p + (1−p)/n^(α−1)
nos dois α, economia fracionária
(1−fator(p,n))/(1−fator(0,n)) igual a (1−p) exato
em qualquer α/m/n, razão de custo entre m igual a
(m/0,10)^(2−α) em qualquer trade/p, n = 1 qualquer
p igual, p = 1 qualquer n igual, casamento exato a
trade = m, além das identidades de expoente da
T133.

## Os números

- **O desconto (1−p) não depende de m.** Âncora,
  n = 4, mediana das razões por célula s*(p)/s*(0):
  0,742–0,771 para p = 0,25, 0,489–0,514 para
  p = 0,5 e 0,229–0,270 para p = 0,75, contra
  0,75/0,50/0,25 previstos — nos três m (5%/10%/20%)
  e nos dois α, sem gradiente em m. A interação
  p × m é nula dentro do ruído, como a p × γ da
  T143: m só escala o nível.
- **O nível segue (m/0,10)^(2−α).** s* mediano da
  âncora a p = 0, n = 4: US$ 13,29/17,64/27,04
  (A150, m = 5%/10%/20%) e US$ 23,13/27,52/31,11
  (A175) — razões contra m = 10% de 0,75/1,53
  (A150, previstos 0,71/1,41) e 0,84/1,13 (A175,
  previstos 0,84/1,19).
- **Nenhum m resgata o diário.** Vantagem mediana
  da âncora sobre o L1 acima de ~US$ 3,6 mil nas 30
  combinações α × m × p/n (mínimo US$ 3.613, máximo
  US$ 5.108).
- **Dose forte sem separação.** UT45 contra a
  âncora: diferença mediana entre −US$ 176 e
  −US$ 39 nas 60 combinações α × m × p/n × teto
  (159/720 células vencendo). Negativa nesta
  semente, mesma ordem de grandeza das sementes
  134–145 (< 0,2% do NAV): o sinal segue oscilando
  e nenhum m separa o UT45 nos quartos de p.
- **O teto não se move.** O desvio máximo mediano
  do BT9D15UT675 fica abaixo do da âncora em
  360/360 células e o do BT9D25 em 0/360, com p90
  do desvio máximo mediano de 14,9% (D15) e 24,7%
  (D25) do NAV, em todo α/m/p/n. m e p são decisão
  de execução/orçamento, não de promessa.

## Leitura

A ressalva do p fino sob m ≠ 10% fecha a favor do
candidato: BT9D20UT675 segue, e o orçamento
s*(α,n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) continua
multiplicativo — p, m e γ escalam o s* de forma
separável, sem grade conjunta. Cotar a venue (M4)
continua precisando da curva inteira (α, γ, m, p,
s), mas cada parâmetro pode ser cotado e aplicado
separadamente. UT45 fora do candidato até
evidência fora do ruído (sinal oscilando entre as
sementes 134–146; nesta semente negativo). Teto
D15/D20 pela promessa declarada, como na T126.
Nada disto decide a Fase 2; prepara a decisão
junto da T26, T36, T90–T145 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — m fino
(7,5%/15%) sob γ ≠ 0,08, γ abaixo de 0,005 e
n = 128 fora da grade e p estilizado (permanente
real pode ser descoberta de preço, não custo),
hedge parcial e movimento de preço durante o TWAP
não modelados (o marginal medido é teto, não
piso), impacto como fração do NAV (supõe
profundidade escalando com o vault; capacidade é a
T43), s* é razão de medianas e a razão s*(p)/s*(0)
é mediana de razões por célula, c correlacionado
com |r|, rebate maker (c negativo), teto entre 15%
e 25%, alvo só-teto entre 4,5% e 6,75% e piso entre
0,50 e 0,75 fora da grade; vencedor de grade tem
viés de seleção e medianas de 2.000 caminhos têm
erro de amostragem — diferenças abaixo de ~0,5%
não são ranking (o sinal robusto aqui é a razão em
p seguindo (1−p) nos três m e nos dois α, a
vantagem da banda acima de US$ 3,6 mil em toda
combinação e o p90 imóvel, não o NAV mediano
célula a célula nem a contagem do UT45, que
oscilou entre as sementes 134–146); desvio máximo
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
