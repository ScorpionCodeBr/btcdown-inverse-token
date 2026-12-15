# Tese 148 — m fino (7,5%/15%) sob γ ≠ 0,08, α < 2

> Tese radical (2026-12-15), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t148_m_fino_gamma.py`
> (semente fixa 148), cenário 161 cruza os mesmos.

## A pergunta

A T147 ressalvou m fino (7,5%/15%) sob γ ≠ 0,08
fora da grade: a T136 mediu m ∈ {5%; 10%; 20%} a
γ = 0,08 e a T142 mediu os cantos (5%/20% ×
0,04/0,16), mas os pontos interiores de m sob γ
baixo não foram medidos. Aqui α ∈ {1,5; 1,75}
(A150/A175), γ-eq ∈ {0,01; 0,08} (G010/G080),
m ∈ {7,5%; 10%; 15%} (M075/M100/M150),
p ∈ {0; 0,5} (P00/P50), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)), n ∈ {1; 4}
fatias, c = 10 bps, s = 0 com s* derivado por
célula. A previsão é a razão s*(m)/s*(10%) seguindo
(m/0,10)^(2−α) = 0,866/1,225 (A150) e 0,931/1,107
(A175) nos dois γ, sem gradiente em γ — o
orçamento multiplicativo valeria também nos pontos
interiores, não só nos cantos da T142. A pergunta
é se a escala interior se confirma sob γ baixo, se
algum m separa a dose forte ou move o teto. A
n = 1 o p é irrelevante (células redundantes não
simuladas; a base de p = 0,5 é a linha P00 n = 1 do
mesmo α/γ/m). Pares BT9D15, BT9D20 (âncora) e
BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e
A75 no BT9D20; L1 diário e oráculo BT3 na mesma
forma/n (comparação justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 50,0%/50,0%/50,0%. Identidades em
self-check: custo pelo fator p + (1−p)/n^(α−1)
nos dois α, razão de custo entre m igual a
(m/0,10)^(2−α) em qualquer γ/trade/p, razão entre
γ igual a γ/0,08, economia fracionária (1−p)
exata, n = 1 qualquer p igual, p = 1 qualquer n
igual, casamento exato a trade = m, além das
identidades de expoente da T133.

## Os números

- **A escala interior se confirma nos dois γ.**
  Mediana das razões por célula s*(m)/s*(10%) da
  âncora (n = 4, 24 células por combinação): a
  m = 7,5%, 0,853 (γ = 0,01) e 0,828 (γ = 0,08) em
  A150 contra 0,866 previstos, e 0,931/0,921 em
  A175 contra 0,931; a m = 15%, 1,237/1,246 em
  A150 contra 1,225 e 1,104/1,145 em A175 contra
  1,107. Sem gradiente sistemático em γ: o
  orçamento continua multiplicativo nos pontos
  interiores.
- **Em dólares, m fino move pouco.** Âncora,
  n = 4, p = 0, s* mediano a γ = 0,08:
  US$ 16,24/19,52/24,82 (A150, m = 7,5%/10%/15%)
  e US$ 26,77/28,52/31,98 (A175); a γ = 0,01,
  US$ 2,26/2,52/3,35 e US$ 3,79/4,32/4,32 — a
  p = 0,5, cerca de metade. Errar m entre 7,5% e
  15% erra o s* por no máximo ~±25% (A150) ou
  ~±10% (A175), sem mudar a ordem de grandeza da
  decisão de fatiar.
- **Nenhum m resgata o diário.** Vantagem mediana
  da âncora sobre o L1 acima de ~US$ 3,2 mil nas
  36 combinações α × γ × m × p/n (mínimo
  US$ 3.230, máximo US$ 4.592): a banda vence pelo
  gas/chamadas, não pelo ponto de casamento.
- **Dose forte sem separação.** UT45 contra a
  âncora: diferença mediana entre −US$ 179 e
  +US$ 69 nas 72 combinações α × γ × m × p/n ×
  teto (332/864 células vencendo). Mesma ordem de
  grandeza das sementes 134–147 (< 0,2% do NAV):
  o sinal segue oscilando e nenhum m separa o
  UT45.
- **O teto não se move.** O desvio máximo mediano
  do BT9D15UT675 fica abaixo do da âncora em
  432/432 células e o do BT9D25 em 0/432, com p90
  do desvio máximo mediano de 14,9% (D15) e 24,7%
  (D25) do NAV, em todo α/γ/m/p/n. m é decisão de
  execução/orçamento, não de promessa.

## Leitura

A ressalva do m fino sob γ ≠ 0,08 fecha a favor
do candidato: BT9D20UT675 segue, e o orçamento
s*(α,n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) continua
multiplicativo também nos pontos interiores de m
e sob γ baixo — cotar a venue (M4) continua
precisando da curva inteira (α, γ, m, p, s), mas
cada parâmetro pode ser cotado e aplicado
separadamente, e uma estimativa de m dentro de
7,5–15% basta para o s* ficar a ~±25% do valor
cotado. UT45 fora do candidato até evidência fora
do ruído (sinal oscilando entre as sementes
134–148). Teto D15/D20 pela promessa declarada,
como na T126. Nada disto decide a Fase 2; prepara
a decisão junto da T26, T36, T90–T147 e do pacote
§10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ = 0 exato
(venue sem impacto algum, só c linear), n = 128 e
m entre 7,5% e 15% fora dos pontos medidos fora
da grade e p estilizado (permanente real pode ser
descoberta de preço, não custo), hedge parcial e
movimento de preço durante o TWAP não modelados
(o marginal medido é teto, não piso), impacto como
fração do NAV (supõe profundidade escalando com o
vault; capacidade é a T43), s* é razão de medianas
e a razão s*(m)/s*(10%) é mediana de razões por
célula — a γ = 0,01 a economia absoluta é de
dezenas de dólares e as razões por célula variam
muito (0,53–1,92 em A150), leitura limitada pelo
ruído —, c correlacionado com |r|, rebate maker
(c negativo), teto entre 15% e 25%, alvo só-teto
entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora
da grade; vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de amostragem
— diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é a razão interior perto do
previsto nos dois γ, a vantagem da banda acima de
US$ 3,2 mil em toda combinação e o p90 imóvel, não
o NAV mediano célula a célula nem a contagem do
UT45, que oscilou entre as sementes 134–148);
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
