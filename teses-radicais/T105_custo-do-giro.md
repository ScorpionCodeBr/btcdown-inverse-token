# Tese 105 — Custo do giro precificado

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t105_custo_giro.py`
> (semente fixa 105), cenário 118 cruza os mesmos.

## A pergunta

A T104 mediu janelas e larguras com NAV bruto: a
rampa larga subia o giro monotonicamente, mas
nenhum custo por unidade de giro era cobrado além
do próprio reset. Precificado o giro, o ranking
das janelas 7–10 sobrevive — ou o custo come a
captura do λ adaptativo?

## O desenho medido

Custo c ∈ {0; 2,5; 5; 10} bps sobre |trade| de
cada rebalanceamento diário, cobrado do NAV após
o dimensionamento (diferença de segunda ordem),
para λ = 1, oráculo e W5L10/W7L10/W7L20/W10L10/
W10L30, sob GEOM, MIN25 e FIXO (média 30 dias,
φ = −0,4/+0,4, metade dos dias em cada), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias). Captura líquida compara
regra, λ = 1 e oráculo todos no mesmo custo.
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 50,0%/48,9%/50,0%.

## Os números

- **O custo é aliado relativo do λ adaptativo, não
  inimigo.** O λ = 1 gira US$ 436.652,88–440.379,18
  medianos em 90 dias, contra US$ 258.101–304.073
  das regras adaptativas: cortar exposição corta o
  giro do reset junto. A 10 bps o arrasto mediano
  do λ = 1 é US$ 420,93–423,30 (0,47% do NAV
  inicial), contra US$ 243,92–294,42 das adaptativas
  — e a captura líquida sobe com o custo em todas
  as células: W10L10 vai de 64,9%/47,8%/41,0%
  (GEOM/MIN25/FIXO) a custo zero para
  68,8%/52,8%/44,7% a 10 bps.
- **O ranking da T104 não muda em nenhum custo da
  grade.** W10L10 segue a melhor mediana na GEOM e
  na MIN25 (US$ 85.516,32 e US$ 86.381,28 a 10 bps)
  e W10L30 na FIXO (US$ 86.185,90); a janela 5 segue
  a pior adaptativa nas três formas a qualquer
  custo (captura a 10 bps: 49,5%/35,6%/30,5%).
  Não há custo de equilíbrio dentro de 0–10 bps que
  inverta janela ou largura — porque quem mais
  gira é a referência λ = 1, não a regra.
- **A rampa larga continua sendo dose, agora com
  preço.** W10L30 gira ~US$ 23 mil a mais que
  W10L10 e paga US$ 21,74–21,90 a mais de arrasto
  a 10 bps; vence o λ = 1 mais vezes (72,6%/77,8%/
  80,2% contra 68,2%/74,1%/75,5%) com mediana menor
  na GEOM/MIN25 e maior só na FIXO. O custo não
  resgata nem condena a largura: só precifica a
  dose em ~US$ 22 por trimestre a 10 bps.
- **Em termos absolutos todo mundo perde.** A
  10 bps o NAV mediano cai US$ 386,39–468,39 no
  λ = 1 e US$ 215,31–318,71 nas adaptativas entre
  custo zero e 10 bps: a captura líquida sobe
  porque a referência cai mais, não porque a regra
  ganhe. Ler captura sem o NAV absoluto engana.

## Leitura

Fecha a ressalva de custo da sequência T90–T104:
precificar o giro até 10 bps não muda a escolha
de janela 7–10 nem de largura 0,10–0,20, e o
argumento "λ adaptativo gira demais" inverte —
ele gira menos que o λ = 1 que substitui. O que
o custo cobra é de todos, e cobra mais da
referência. Nada disto decide a Fase 2; prepara
a decisão junto da T26, T36, T90–T104 e do
pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/custos são
grade, não estimativa; custo linear em |trade|
sem spread/impacto crescente nem custo fixo por
trade (keeper/gas por chamada mudaria o sinal:
regra que ajusta todo dia pagaria o fixo todo
dia); custo cobrado após o dimensionamento;
funding fora; captura é razão de medianas;
medianas de 2.000 caminhos têm erro de amostragem
e diferenças abaixo de ~0,5% não são ranking;
piso zero, liquidação C1 não modelada além do
zero do NAV.
