# Tese 144 — n = 64 fatias sob expoente α < 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t144_n64_alfa.py`
> (semente fixa 144), cenário 157 cruza os mesmos.

## A pergunta

A T143 ressalvou n = 64 fora da grade: a T141 mediu
o TWAP a n ∈ {1; 4; 8; 16; 32} sob α < 2 e achou a
quarta dobra (16→32) valendo ~1/3 da terceira por
ordem extra, já na casa dos centavos. Aqui α ∈
{1,5; 1,75} (A150/A175), γ-eq = 0,08 (G08 — 40 bps
extras num trade de 10% do NAV), m = 10% do NAV,
p ∈ {0; 0,5} (P00/P50), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)),
n ∈ {1; 4; 8; 16; 32; 64} fatias, c = 10 bps,
s = 0 com s* derivado por célula. A previsão é a
quinta dobra valendo ~1/4 a 1/3 da quarta por ordem
extra: o fator de impacto a p = 0 cai para 0,125
(A150) e 0,044 (A175) a n = 64, e a p = 0,5 o piso
permanente corta o ganho pela metade. A pergunta é
quanto vale a quinta dobra, se ela separa a dose
forte ou move o teto. A n = 1 o p é irrelevante
(células redundantes não simuladas; a base de todo
p > 0 é a linha P00 n = 1 do mesmo α). Pares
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
de dias φ<0 de 48,9%/50,0%/50,0%. Identidades em
self-check: custo pelo fator p + (1−p)/n^(α−1) em
n = 4/8/16/32/64 nos dois α, n = 1 qualquer p
igual, p = 1 qualquer n igual, casamento exato a
trade = m = 10%, além das identidades de expoente
da T133.

## Os números

- **A quinta dobra vale ~1/3 da quarta — e em
  dólares, troco.** Âncora, p = 0, mediana das
  12 células: o s* marginal de 32→64 é US$ 0,17
  (A150) e US$ 0,14 (A175), contra US$ 0,53/0,42
  do marginal de 16→32 na mesma semente (razão por
  célula com mediana 0,35/0,30) e US$ 1,44/1,29 do
  de 8→16. A p = 0,5 o marginal de 32→64 cai para
  US$ 0,11/0,06. O s* médio a n = 64 é só
  US$ 1,55/1,95 a p = 0 (US$ 0,73/0,90 a p = 0,5),
  com economia mediana total de US$ 1.398/1.780 em
  90 dias contra n = 1 — a quinta dobra acrescenta
  só ~US$ 59–78 dessa economia. Ou seja: ordem
  extra além de n = 32 só paga se custar menos de
  ~15 centavos, e a janela de execução mais longa
  (hedge parcial e movimento de preço durante o
  TWAP não modelados) torna esse marginal um teto,
  não um piso.
- **Nenhum n resgata o diário.** Vantagem mediana
  da âncora sobre o L1 acima de ~US$ 3,0 mil em
  todas as 22 combinações α × p/n (mínimo
  US$ 3.023, máximo US$ 4.504) — fatiar até 64 não
  inverte a banda.
- **Dose forte sem separação.** UT45 contra a
  âncora: diferença mediana entre −US$ 57 e +US$ 35
  nas 22 combinações α × p/n (123/264 células
  vencendo, mediana das medianas −US$ 12). Mesma
  ordem de grandeza das sementes 134–143
  (< 0,1% do NAV): o sinal segue oscilando e
  nenhum n separa o UT45.
- **O teto não se move.** O desvio máximo mediano
  do BT9D15UT675 fica abaixo do da âncora em
  264/264 células e o do BT9D25 em 0/264, com p90
  do desvio máximo mediano de 14,9% (D15) e 24,7%
  (D25) do NAV, em todo α/p/n. n é decisão de
  execução/orçamento, não de promessa.

## Leitura

A ressalva do n = 64 fecha a favor do candidato:
BT9D20UT675 segue, e a escada de marginais fecha
até a quinta dobra — cada dobra vale ~1/5 a 1/3
da anterior por ordem extra (4→8 ~US$ 4,1–4,8,
8→16 ~US$ 1,3–1,4, 16→32 ~US$ 0,4–0,5,
32→64 ~US$ 0,14–0,17, a p = 0). Decidir
n ∈ {4; 8; 16} pelo s cotado contra o marginal de
cada dobra; n = 32 só se a ordem extra for
praticamente grátis e n = 64 nem isso — a essa
altura o custo não modelado da janela longa
domina o ganho medido. Cotar a venue (M4)
continua precisando da curva inteira
(α, γ, m, p, s), mas a pergunta do n está
respondida em toda a grade: além de 16 fatias o
retorno é centavos. UT45 fora do candidato até
evidência fora do ruído (sinal oscilando entre as
sementes 134–144; nesta semente sem separação).
Teto D15/D20 pela promessa declarada, como na
T126. Nada disto decide a Fase 2; prepara a
decisão junto da T26, T36, T90–T143 e do
pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — m fino
(7,5%/15%) sob γ ≠ 0,08, p fino sob m ≠ 10%,
γ abaixo de 0,02 e n = 128 fora da grade e p
estilizado (permanente real pode ser descoberta de
preço, não custo), hedge parcial e movimento de
preço durante o TWAP não modelados (com n = 64 a
janela de execução é ainda mais longa, o que torna
essa ressalva mais pesada — o marginal medido é
teto, não piso), impacto como fração do NAV
(supõe profundidade escalando com o vault;
capacidade é a T43), s* é razão de medianas e o
marginal 32→64 é diferença de economias medianas,
c correlacionado com |r|, rebate maker (c
negativo), teto entre 15% e 25%, alvo só-teto
entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora
da grade; vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de amostragem
— diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é o marginal de 32→64 na casa
dos centavos nos dois α e nos dois p, a vantagem
da banda acima de US$ 3,0 mil em toda combinação
e o p90 imóvel, não o NAV mediano célula a célula
nem a contagem do UT45, que oscilou entre as
sementes 134–144); desvio máximo medido só no
fechamento diário pós-decisão, pico intradia e
pré-chamada maiores; parte do ganho do reforço é
dose de λ, não economia de custo, e pode não
sobreviver a outra janela/largura de rampa;
funding fora do NAV; se a chamada diária já
acontece por outro motivo, o F marginal é ~zero e
teto apertado/dose forte vencem por construção;
fronteira de liquidação com delta derivado não
medida além do desvio; captura é razão de medianas
contra oráculo sem teto/piso; piso zero,
liquidação C1 não modelada além do zero do NAV.
