# Tese 107 — Custo fixo + linear combinados, oráculo com banda

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t107_custo_combinado.py`
> (semente fixa 107), cenário 120 cruza os mesmos.

## A pergunta

A T105 precificou só o custo linear em |trade|, a
T106 só o fixo por chamada, e a T106 ressalvou os
dois não combinados e o oráculo sem banda — a
captura acima de 100% a F = 50 media a régua
diária, não a regra. Combinados os custos e com o
oráculo também usando a banda de 3% (ORAB3), o
desenho janela 10 / largura 0,10 / banda 3% segue
de pé? E os dois custos interagem ou simplesmente
somam?

## O desenho medido

Fixo F ∈ {0; 10; 50} US$ por chamada × linear
c ∈ {0; 5; 10} bps sobre |trade|, ambos cobrados
do NAV após o dimensionamento, para λ = 1 diário
(L1), L1 com banda de 3% (L1B3), W10L10 diário,
W10L10 com banda de 3% (W10L10B3) e oráculo com
banda de 3% (ORAB3, a régua nova), sob GEOM, MIN25
e FIXO (média 30 dias, φ = −0,4/+0,4, metade dos
dias em cada), 2.000 caminhos AR(1) de 90 dias por
forma (σ = 3,5%/dia, histórico prévio de 90 dias,
fase inicial aleatorizada 0–60 dias, NAV inicial
US$ 90.000). Captura líquida compara regra, L1
diário e ORAB3 todos no mesmo (F, c). Interação =
mediana por caminho de [arrasto combinado −
arrasto só-F − arrasto só-c]. Trocas medianas 3 nas
três formas; fração mediana de dias φ<0 de
48,9%/50,0%/50,0%.

## Os números

- **Os custos somam; não interagem.** A interação
  mediana é negativa e minúscula em toda a grade:
  no extremo F = 50, c = 10 bps vai de −US$ 2,17
  (W10L10B3 GEOM) a −US$ 10,52 (L1 MIN25), contra
  arrastos combinados de US$ 2.076,28–4.859,88 —
  menos de 0,25% do arrasto. O sinal negativo é o
  efeito mecânico de NAV menor gerar trades e
  chamadas sobre base menor. Precificar um custo
  de cada vez (T105, T106) não distorceu nada:
  a conta combinada é a soma das contas separadas.
- **A régua com banda conserta a captura.** Com o
  ORAB3 (38–40 chamadas, como o W10L10B3) no
  denominador, a captura do W10L10B3 fica abaixo
  de 100% em toda a grade e sobe com o custo, como
  deve: de 78,9%/46,9%/56,6% a custo zero para
  94,5%/79,9%/76,8% a F = 50, c = 10 bps
  (GEOM/MIN25/FIXO), com NAV mediano de
  US$ 84.807,16/84.187,86/83.766,02 contra
  US$ 85.070,19/85.126,02/84.981,97 do ORAB3. O
  >100% da T106 era mesmo a régua.
- **Combinado, o custo pune quem chama e quem
  gira — e a banda vira o termo dominante.** A
  F = 50, c = 10 bps o arrasto mediano é
  US$ 4.823,32–4.859,88 no L1 diário e
  US$ 4.709,44–4.740,49 no W10L10 diário (90
  chamadas os dois), contra US$ 2.076,28–2.106,17
  no W10L10B3 (38–39 chamadas): a banda corta o
  arrasto a menos da metade, e o W10L10 diário
  (captura 21,5%–34,8%) fica atrás até do L1B3
  (31,8%–34,8%) em MIN25/FIXO. Já a F = 10,
  c = 10 bps o W10L10B3 captura 84,0%/60,1%/64,8%
  com arrasto de US$ 597,68–605,97, contra
  US$ 1.304,90–1.313,28 do L1.
- **Sem custo, banda e λ adaptativo já se somam.**
  A F = 0, c = 0 o W10L10B3 (US$ 86.813,37/
  86.299,27/86.046,17) empata ou passa o W10L10
  diário (US$ 86.531,65/86.305,91/85.702,28) nas
  três formas, e o L1B3 é neutro (−US$ 4,09/
  −US$ 42,23/+US$ 192,94 contra o L1). A banda
  não é só defesa contra custo: é reset parcial
  dependente de estado, como a T106 já indicava.

## Leitura

Fecha as duas ressalvas restantes da T106: fixo e
linear somam sem interação relevante, e com o
oráculo na mesma política de chamada a captura
volta a ser legível (<100% em toda a grade,
subindo com o custo). O desenho que sai da
sequência T104–T107 é janela 7–10, largura
0,10–0,20, banda de chamada ~3% do NAV, com os
dois custos precificados juntos — e a banda, não
o λ, é o que protege o NAV quando o custo por
chamada é alto. Nada disto decide a Fase 2;
prepara a decisão junto da T26, T36, T90–T106 e
do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F/c/banda
são grade, não estimativa nem cotação de
keeper/gas/taxa (M4); funding fora do NAV;
banda sobre |trade-alvo|, não sobre o desvio de
delta; se a chamada diária já acontece por outro
motivo (funding, lote de mint/resgate), o F
marginal do ajuste é ~zero e a banda só vale pelo
decay e pelo linear; gas estocástico correlacionado
com volatilidade/congestão não modelado; delta
derivado entre chamadas e a fronteira de
liquidação não medidos; chamada do último dia
cobrada sem benefício posterior; captura é razão
de medianas contra o ORAB3, que conhece φ mas
também pula chamadas — régua mais justa, não
alcançável; medianas de 2.000 caminhos têm erro de
amostragem e diferenças abaixo de ~0,5% não são
ranking; piso zero, liquidação C1 não modelada
além do zero do NAV.
