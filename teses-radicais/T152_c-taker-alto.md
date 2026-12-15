# Tese 152 — c taker alto (25/50 bps) sob expoente α < 2

> Tese radical (2026-12-15), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t152_c_taker_alto.py`
> (semente fixa 152), cenário 165 cruza os mesmos.

## A pergunta

A T151 mediu o lado maker (c ∈ {−5; 0; 10} bps) e
achou inclinação da vantagem da âncora sobre o L1
de ~US$ 19–28/bp, sem inversão. Faltava o lado
oposto: venue cara, taker sem desconto, c ∈
{10; 25; 50} bps sobre o giro, α ∈ {1,5; 1,75}
(A150/A175), γ-eq = 0,08 (G08), m = 10% do NAV,
p ∈ {0; 0,5} (P00/P50), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)), n ∈ {1; 4}
fatias (a T150 decidiu n ∈ {4; 8; 16}; n = 1 é a
base do s*), s = 0 com s* derivado por célula. A
previsão é c alto punir quem gira mais — o L1
diário gira ~2,4x a âncora — e a vantagem da banda
crescer ~linear em c; a pergunta é quanto do
orçamento da venue (M4) o c alto consome do NAV da
âncora e se a inclinação medida a c ≤ 10 extrapola
a 50 bps. A n = 1 o p é irrelevante (células
redundantes não simuladas). Pares BT9D15, BT9D20
(âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20; L1 diário e oráculo
BT3 na mesma forma/c/n.

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 47,8%/50,0%/50,0%. Identidades em
self-check: termo exato −c·giro no salto único
(c = 10/25/50 bps diferem só por rate·giro, giro
idêntico), além das identidades de expoente e
permanente da T133/T134.

## Os números

- **c alto alarga a vantagem da banda, na mesma
  inclinação da T151.** Giro mediano em 90 dias:
  L1 ~US$ 426 mil contra ~US$ 181 mil da âncora
  (n = 4, p = 0). A vantagem mediana da âncora
  sobre o L1 sobe de US$ 3.830 (c = 10) para
  US$ 4.221 (c = 25) e US$ 4.907 (c = 50), com
  mínimo de US$ 3.118 nas 72 células a c = 50.
  A inclinação é de ~US$ 25/bp nos seis grupos
  α/p/n (24,9–25,7), igual nos trechos 10→25 e
  25→50 — a reta da T151 extrapola sem curvatura:
  c é linear no giro e o giro quase não responde
  a c (a banda decide por desvio, não por custo).
- **O custo absoluto é o orçamento que importa.**
  De c = 10 para 50 bps o NAV mediano cai US$ 639
  na âncora (~US$ 16/bp) contra US$ 1.601 no L1
  (~US$ 40/bp). Ou seja: mesmo numa venue a
  50 bps a banda perde só ~0,7% do NAV inicial em
  90 dias a mais que a 10 bps — c alto é motivo
  para negociar a venue, não para redesenhar a
  banda; e quem comparasse contra o diário
  subestimaria o custo da venue em 2,5x.
- **UT45 sem separação em nenhum c.** Diferença
  mediana UT45 − âncora de −US$ 106/−93/−104 a
  c = 10/25/50, com 4/72, 3/72 e 7/72 células
  positivas — o giro do UT45 quase não difere do
  da âncora (perda de NAV de c = 10 a 50 de
  US$ 652 contra US$ 639), então c não tem onde
  morder: sinal segue oscilando entre as sementes
  134–152, agora negativo nos três c.
- **s* é invariante a c também no lado alto.** O
  s* mediano da âncora a n = 4, p = 0 fica em
  US$ 18,36/18,12/18,33 (A150) e
  US$ 26,70/26,28/26,20 (A175) a c = 10/25/50 —
  fatiar economiza impacto, e o termo linear
  c·giro é o mesmo fatiado ou não, de −5 a 50 bps
  (T151+T152).
- **O teto não se move.** O desvio máximo mediano
  do BT9D15UT675 fica abaixo do da âncora em
  216/216 células e o do BT9D25 em 0/216, com p90
  do desvio máximo mediano de 14,9% (D15) e 24,7%
  (D25) do NAV, em todo α/c/p/n. c é decisão de
  venue/orçamento, não de promessa.

## Leitura

Os dois lados de c fecham a favor do candidato:
BT9D20UT675 segue, e cotar a venue (M4) ganha a
régua completa — cada bp de c vale ~US$ 16/bp de
NAV da âncora em 90 dias e ~US$ 25/bp de vantagem
sobre o diário, linear de −5 a 50 bps sem
curvatura nem inversão em nenhum extremo
plausível (equilíbrio implícito a −115 bps ou
menos, T151; a 50 bps a vantagem passa de
US$ 4,9 mil). Venue cara não pede banda mais
larga nem dose mais forte: pede negociação de c,
porque a banda já gira 2,4x menos que o diário.
UT45 fora do candidato até evidência fora do ruído
(sinal oscilando entre as sementes 134–152). Teto
D15/D20 pela promessa declarada, como na T126.
Nada disto decide a Fase 2; prepara a decisão
junto da T26, T36, T90–T151 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n/c,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — c correlacionado
com |r| fora da grade (spread abre em estresse,
justo quando o rebalanceamento é forçado pelo
teto: o custo real de c alto concentra nos dias
ruins, o que torna US$ 639 um piso, não um teto,
para venue cara), teto entre 15% e 25%, alvo
só-teto entre 4,5% e 6,75% e piso entre 0,50 e
0,75 fora da grade, e p estilizado (permanente
real pode ser descoberta de preço, não custo),
hedge parcial e movimento de preço durante o TWAP
não modelados, impacto como fração do NAV (supõe
profundidade escalando com o vault; capacidade é a
T43), s* é razão de medianas; vencedor de grade
tem viés de seleção e medianas de 2.000 caminhos
têm erro de amostragem — diferenças abaixo de
~0,5% não são ranking (o sinal robusto aqui é a
vantagem da banda acima de US$ 3,1 mil mesmo a
c = 50, a inclinação de ~US$ 25/bp igual nos dois
trechos e o p90 imóvel, não o NAV mediano célula
a célula nem a contagem do UT45, que oscilou
entre as sementes 134–152); desvio máximo medido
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
