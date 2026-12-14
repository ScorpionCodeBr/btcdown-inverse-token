# Tese 106 — Custo fixo por chamada (keeper/gas)

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t106_custo_fixo.py`
> (semente fixa 106), cenário 119 cruza os mesmos.

## A pergunta

A T105 precificou o giro com custo linear em
|trade| e ressalvou o custo fixo por trade:
"regra que ajusta todo dia pagaria o fixo todo
dia" — esse poderia inverter o sinal a favor do
λ = 1. Precificado o fixo, o λ adaptativo perde?
E pular o rebalanceamento quando o trade-alvo é
pequeno (banda) paga o próprio custo de rastreio?

## O desenho medido

Custo fixo F ∈ {0; 0,5; 2; 10; 50} US$ por
chamada de rebalanceamento, cobrado do NAV após
o dimensionamento, para λ = 1, oráculo e W10L10
diários e variantes com banda L1B1/L1B3/
W10L10B1/W10L10B3 (só chama se |trade-alvo| ≥ 1%
ou 3% do NAV; sem chamada, o delta deriva e
nenhum fixo é pago), sob GEOM, MIN25 e FIXO
(média 30 dias, φ = −0,4/+0,4, metade dos dias em
cada), 2.000 caminhos AR(1) de 90 dias por forma
(σ = 3,5%/dia, histórico prévio de 90 dias, fase
inicial aleatorizada 0–60 dias, NAV inicial
US$ 90.000). Captura líquida compara regra,
λ = 1 diário e oráculo diário todos no mesmo F.
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 48,9%/50,0%/50,0%.

## Os números

- **O fixo diário é imposto neutro, não inverte o
  sinal.** Quem chama todo dia paga 90 chamadas
  seja λ = 1, oráculo ou W10L10: o arrasto mediano
  é ~90·F para todos (a F = 10, US$ 882,95–902,19
  nas três políticas diárias e três formas) e a
  captura do W10L10 quase não se move de F = 0 a
  F = 10 (69,8% → 70,5% GEOM, 49,4% → 50,7% MIN25,
  54,8% → 53,8% FIXO). A ressalva da T105 não se
  confirma na forma diária: o fixo não distingue
  regra de referência porque o número de chamadas
  é o mesmo — quem distingue é a política de
  chamada, não o λ.
- **A banda corta chamadas sem custar NAV
  mediano.** W10L10B3 chama 38 vezes em 90 dias
  (contra 90) e já a F = 0 tem NAV mediano maior
  ou igual ao diário: US$ 87.875,92 contra
  US$ 87.766,74 (GEOM), US$ 85.934,30 contra
  US$ 85.592,66 (MIN25) e US$ 86.682,68 contra
  US$ 86.698,85 (FIXO, −US$ 16,17). Pular trade
  pequeno é reset parcial dependente de estado
  (família T26/T91): menos reset, menos decay de
  lateral — dentro do ruído de ~0,5%, a leitura
  honesta é "não custa", não "ganha". A banda do
  λ = 1 pula menos (L1B3: 60–61 chamadas, porque
  o trade-alvo sem λ é maior) e também é neutra
  a F = 0 (±US$ 117,39).
- **Com fixo alto, a banda domina e a captura
  quebra.** A F = 50 (arrasto diário de
  US$ 4.414,77–4.510,95, ~5% do NAV inicial em 90
  dias), W10L10B3 termina em US$ 86.088,48/
  84.098,86/84.824,77 contra US$ 83.121,45/
  81.171,20/82.214,01 do W10L10 diário, e até o
  L1B3 (US$ 83.167,07/81.567,86/82.702,44) passa o
  W10L10 diário nas três formas. A captura líquida
  passa de 100% (187,9%/197,4%/191,2%) porque o
  oráculo da régua chama todo dia e paga o imposto
  que a banda evita — a esse F, ler NAV absoluto,
  não captura.
- **Fixo é pergunta de escala do vault.** F é custo
  por vault, não por usuário: F = 10/dia arrasta
  ~1% do NAV em 90 dias num vault de US$ 90.000 e
  ~0,1% num de US$ 900.000. A banda de 3% economiza
  52 chamadas por trimestre (52·F) a custo de
  rastreio mediano ~zero nesta grade; o ponto de
  equilíbrio não aparece porque a banda já empata
  a F = 0.

## Leitura

Fecha a ressalva do custo fixo da T105: ele não
inverte o sinal contra o λ adaptativo — na forma
diária é neutro, e com banda vira aliado de quem
pula chamada, com o W10L10 pulando mais que o
λ = 1 (38 contra 60–61 chamadas na banda de 3%).
O desenho que sai da sequência T104–T106 é janela
7–10, largura 0,10–0,20 e banda de chamada ~3%
do NAV, com o custo linear da T105 e o fixo
desta tese ambos precificados. Nada disto decide
a Fase 2; prepara a decisão junto da T26, T36,
T90–T105 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F/bandas são
grade, não estimativa nem cotação de keeper/gas
(M4); fixo e linear não combinados (a T105 e esta
tese cobram um de cada vez); banda sobre
|trade-alvo|, não sobre o desvio de delta, e
oráculo com banda não medido (a captura a F alto
mede a régua, não a regra); se a chamada diária
já acontece por outro motivo (funding, lote de
mint/resgate), o F marginal do ajuste é ~zero e a
banda só vale pelo decay; gas estocástico
correlacionado com volatilidade/congestão não
modelado; delta derivado entre chamadas e a
fronteira de liquidação não medidos; chamada do
último dia cobrada sem benefício posterior, como
na T105; captura é razão de medianas; medianas de
2.000 caminhos têm erro de amostragem e diferenças
abaixo de ~0,5% não são ranking; piso zero,
liquidação C1 não modelada além do zero do NAV.
