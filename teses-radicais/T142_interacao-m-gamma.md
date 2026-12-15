# Tese 142 — interação m × γ sob expoente α < 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t142_interacao_m_gamma.py`
> (semente fixa 142), cenário 155 cruza os mesmos.

## A pergunta

A T141 ressalvou m ≠ 10% sob γ ≠ 0,08 fora da
grade: a T136 mediu m ∈ {5%; 10%; 20%} a γ = 0,08,
a T137/T140 mediram γ a m = 10%, e o orçamento de
TWAP assumiu as escalas multiplicativas
s* ∝ (m/0,10)^(2−α)·(γ/0,08) sem nunca medir os
dois juntos. Aqui α ∈ {1,5; 1,75} (A150/A175),
pares (m, γ) nos quatro cantos (5%, 0,04),
(5%, 0,16), (20%, 0,04), (20%, 0,16) mais a base
(10%, 0,08) na mesma semente, p ∈ {0; 0,5}
(P00/P50), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)),
n ∈ {1; 4} fatias, c = 10 bps, s = 0 com s*
derivado por célula. A previsão multiplicativa para
a razão s*(m,γ)/s*(base) é 0,35/1,41/0,71/2,83
(A150) e 0,42/1,68/0,59/2,38 (A175) nos cantos
acima, com o leve excesso superlinear em γ da
T137/T140. A pergunta é se a interação confirma o
produto das escalas, se algum canto separa a dose
forte ou move o teto. A n = 1 o p é irrelevante
(células redundantes não simuladas; a base de todo
p > 0 é a linha P00 n = 1 do mesmo α/m/γ). Pares
BT9D15, BT9D20 (âncora) e BT9D25 em UT675, UT45
nos pares BT9D20/BT9D25 e A75 no BT9D20; L1 diário
e oráculo BT3 na mesma forma/n (comparação justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 51,1%/50,0%/50,0%. Identidades em
self-check: custo pelo fator p + (1−p)/n^(α−1) nos
dois α, razão de custo de cada canto contra a base
igual a (γ/0,08)·(m/0,10)^(2−α) em qualquer trade,
casamento exato a trade = m em cada canto, além
das identidades de expoente da T133.

## Os números

- **A multiplicatividade se confirma nos cantos.**
  Âncora, n = 4, p = 0, mediana das 12 células por
  canto: a razão s*(m,γ)/s*(base) é 0,35/1,39/
  0,69/2,76 (A150) e 0,44/1,65/0,56/2,37 (A175)
  contra 0,35/1,41/0,71/2,83 e 0,42/1,68/0,59/2,38
  previstos pelo produto das escalas — desvio de
  poucos centésimos, sem interação nova. Em
  dólares, o s* da âncora a p = 0 vai de US$ 7,29
  (A150, canto barato 5%/0,04) a US$ 53,74 (canto
  caro 20%/0,16), e de US$ 12,59 a US$ 68,34 no
  A175, contra US$ 18,79/28,85 na base. A p = 0,5
  as razões ficam mais ruidosas (0,32–2,66 A150,
  0,39–2,26 A175), mas seguem o mesmo produto.
- **Nenhum canto resgata o diário.** Vantagem
  mediana da âncora sobre o L1 acima de ~US$ 3,0
  mil em todos os cantos, n e p (mínimo US$ 3.041
  no A175 canto 5%/0,04 a n = 4, p = 0; máximo
  US$ 6.548 no A150 canto 20%/0,16 a n = 1) — o
  canto caro alarga a vantagem da banda, o barato
  não a inverte.
- **Dose forte negativa nesta semente, sem
  separação robusta.** UT45 contra a âncora:
  diferença mediana entre −US$ 341 e −US$ 7 nas 30
  combinações α × canto/n/p (108/360 células
  vencendo, mediana das medianas −US$ 69/−93 por
  α). É o sinal oposto ao da T141 e da mesma ordem
  de grandeza (< 0,4% do NAV): o sinal segue
  oscilando entre as sementes 134–142, e nenhum
  canto separa o UT45.
- **O teto não se move.** BT9D15UT675 ganha
  fração vencendo da âncora em 360/360 células e
  BT9D25 em 0/360, com p90 do desvio máximo
  mediano de 14,9% (D15) e 24,7% (D25) do NAV, em
  todo α/canto/n/p. m × γ é decisão de
  execução/orçamento, não de promessa.

## Leitura

A ressalva da T141 fecha a favor do candidato:
BT9D20UT675 segue, e o orçamento de TWAP pode
continuar multiplicativo —
s*(α, n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) — porque
os quatro cantos medidos juntos seguem o produto
das escalas medidas separadas, sem termo de
interação detectável nesta grade. O que muda entre
cantos é o nível: o s* varia ~7x do canto barato
ao caro, então cotar a venue (M4) precisa da curva
inteira (α, γ, m, p, s), não de um ponto — mas
basta cotar os parâmetros, sem precisar de uma
grade conjunta. UT45 fora do candidato até
evidência fora do ruído (sinal oscilando entre as
sementes 134–142; nesta semente negativo nas 30
combinações). Teto D15/D20 pela promessa declarada,
como na T126. Nada disto decide a Fase 2; prepara a
decisão junto da T26, T36, T90–T141 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — p fino sob
γ ≠ 0,08, γ abaixo de 0,02, m fino (7,5%/15%) sob
γ ≠ 0,08 e n = 64 fora da grade e p estilizado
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
são ranking (o sinal robusto aqui é a razão dos
cantos seguindo o produto previsto nos dois α, a
vantagem da banda acima de US$ 3 mil em todo canto
e o p90 imóvel, não o NAV mediano célula a célula
nem a contagem do UT45, que oscilou entre as
sementes 134–142); desvio máximo medido só no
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
