# Tese 151 — rebate maker (c negativo) sob expoente α < 2

> Tese radical (2026-12-15), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t151_rebate_maker.py`
> (semente fixa 151), cenário 164 cruza os mesmos.

## A pergunta

A T150 fechou a escada de fatias (n até 128) e
ressalvou, como toda a grade desde a T127, o
rebate maker (c negativo) fora da grade: c ficou
fixo em 10 bps taker em T127–T150. Aqui c ∈
{−5; 0; 10} bps sobre o giro (c < 0 = rebate
maker recebido por unidade de giro), α ∈
{1,5; 1,75} (A150/A175), γ-eq = 0,08 (G08 — 40 bps
extras num trade de 10% do NAV), m = 10% do NAV,
p ∈ {0; 0,5} (P00/P50), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)), n ∈ {1; 4}
fatias (a T150 decidiu n ∈ {4; 8; 16}; n = 1 é a
base do s*), s = 0 com s* derivado por célula. A
previsão é o rebate favorecer quem gira mais — o
L1 diário e a dose forte UT45 — porque c é linear
no giro; a pergunta é se 15 bps de amplitude
(de +10 taker a −5 maker) invertem a banda,
separam o UT45 ou movem o teto/s*. A n = 1 o p é
irrelevante (células redundantes não simuladas).
Pares BT9D15, BT9D20 (âncora) e BT9D25 em UT675,
UT45 nos pares BT9D20/BT9D25 e A75 no BT9D20; L1
diário e oráculo BT3 na mesma forma/c/n.

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 49,4%/50,0%/48,9%. Identidades em
self-check: rebate exato −c·giro no salto único
(c = −5/0/+10 bps diferem só por rate·giro, giro
idêntico), além das identidades de expoente e
permanente da T133/T134.

## Os números

- **O rebate paga quem gira — e mesmo assim não
  inverte a banda.** Giro mediano em 90 dias:
  L1 ~US$ 430 mil contra ~US$ 182 mil da âncora
  (n = 4, p = 0). De c = +10 para c = −5 bps o NAV
  mediano sobe US$ 611 no L1 e só US$ 247 na
  âncora — o rebate devolve ~2,5x mais ao diário.
  Mas a vantagem mediana da âncora sobre o L1 cai
  só de US$ 3.918 (c = +10) para US$ 3.526
  (c = −5), com mínimo de US$ 1.664 nas 72 células
  a c = −5: nenhum c da grade inverte. A
  inclinação da vantagem é de ~US$ 19–28 por bp
  conforme α/p/n; extrapolando a reta, o rebate de
  equilíbrio seria de −115 a −224 bps — uma ordem
  de grandeza acima de qualquer rebate maker real.
  Ou seja: a banda não é um artefato do custo
  taker; ela vence pelo gas/chamadas e pelo
  impacto, não pelo c linear.
- **UT45 sem separação em nenhum c.** Diferença
  mediana UT45 − âncora entre −US$ 40 e −US$ 26
  (mediana das 72 células) nos três c, com 21/72,
  21/72 e 26/72 células positivas a c = −5/0/+10 —
  o giro do UT45 (~US$ 184 mil) quase não difere
  do da âncora, então o rebate não tem onde morder:
  sinal segue oscilando entre as sementes 134–151.
- **s* é invariante a c.** O s* mediano da âncora
  a n = 4 fica em US$ 19,04/18,80/18,73 (A150,
  p = 0) e US$ 26,35/26,04/26,99 (A175, p = 0) a
  c = −5/0/+10 — fatiar economiza impacto, e o
  termo linear c·giro é o mesmo fatiado ou não.
  Decidir n pelo s cotado continua valendo igual
  em venue maker ou taker.
- **O teto não se move.** O desvio máximo mediano
  do BT9D15UT675 fica abaixo do da âncora em
  216/216 células e o do BT9D25 em 0/216, com p90
  do desvio máximo mediano de 14,9% (D15) e 24,7%
  (D25) do NAV, em todo α/c/p/n. c é decisão de
  venue/orçamento, não de promessa.

## Leitura

A ressalva do rebate fecha a favor do candidato:
BT9D20UT675 segue, e cotar a venue (M4) ganha um
número a mais — cada bp de c vale ~US$ 16/bp de
NAV da âncora em 90 dias (mediana) e ~US$ 19–28/bp
de vantagem sobre o diário, mas nenhum rebate
plausível muda o ranking: seria preciso
−115 bps ou mais. Se a venue pagar rebate maker,
o ganho é orçamento (US$ 247 medianos de +10 a
−5 bps), não desenho; e o risco não modelado do
maker — não-preenchimento, fila e seleção adversa,
o hedge parcial durante a espera — pesa contra
esse ganho, porque aqui o rebate é recebido em
100% do giro, sem espera. UT45 fora do candidato
até evidência fora do ruído (sinal oscilando entre
as sementes 134–151). Teto D15/D20 pela promessa
declarada, como na T126. Nada disto decide a
Fase 2; prepara a decisão junto da T26, T36,
T90–T150 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n/c,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — c correlacionado
com |r| (rebate real só com preenchimento, e o
maker preenche justamente quando o preço anda
contra ele: seleção adversa e não-preenchimento
não modelados, o que torna o ganho do rebate um
teto, não um piso), teto entre 15% e 25%, alvo
só-teto entre 4,5% e 6,75% e piso entre 0,50 e
0,75 fora da grade, e p estilizado (permanente
real pode ser descoberta de preço, não custo),
hedge parcial e movimento de preço durante o TWAP
não modelados, impacto como fração do NAV (supõe
profundidade escalando com o vault; capacidade é a
T43), s* é razão de medianas e o rebate de
equilíbrio é extrapolação linear da inclinação
medida entre −5 e +10 bps, não simulação a
−115 bps; vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de amostragem
— diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é a vantagem da banda acima de
US$ 1,6 mil mesmo a c = −5, a inclinação de
~US$ 19–28/bp e o p90 imóvel, não o NAV mediano
célula a célula nem a contagem do UT45, que oscilou
entre as sementes 134–151); desvio máximo medido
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
