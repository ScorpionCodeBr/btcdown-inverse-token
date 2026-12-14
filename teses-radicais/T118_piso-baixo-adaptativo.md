# Tese 118 — Piso baixo e piso adaptativo no teto

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t118_piso_baixo_adaptativo.py`
> (semente fixa 118), cenário 131 cruza os mesmos.

## A pergunta

A T117 mediu pisos de λ {0,50; 0,75; 0,90} no
gatilho de teto e achou que 0,50 já entrega o
teto no p90 do desvio máximo carregado. A
ressalva deixou piso < 0,50 e piso adaptativo ao
tamanho do desvio fora da grade. Duas perguntas:
(1) onde, entre 0 e 0,50, o piso fixo passa a
entregar o p90? (2) um piso adaptativo — dose
que cresce com o desvio, mirando um resíduo
pós-decisão fixo como fração do teto — entrega
o mesmo p90 com menos giro que o piso fixo
0,50?

## O desenho medido

Pares BT9D15, BT9D20 e BT12D20, cada um em seis
variantes: parcial (sem piso), Q25/Q35/Q50
(piso fixo de λ no teto; Q50 é a âncora da T117)
e A50/A75 (adaptativo: no gatilho, λ =
max(λ da rampa, 1 − resíduo × teto × NAV /
desvio), mirando deixar o desvio pós-decisão em
50% ou 75% do teto nominal; banda sozinha segue
parcial W10L10). Referências L1 diário, BT9 sem
teto e oráculo BT3. Gas LIN (F ∝ |r|) e QUAD
(F ∝ r²) da T109, F̄ ∈ {10; 50} US$/chamada,
c = 10 bps sobre |trade|, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ =
3,5%/dia, histórico prévio de 90 dias, fase
inicial aleatorizada 0–60 dias, NAV inicial
US$ 90.000). Disparos de teto medianos em 90
dias: D15 9–11, D20 4–6 conforme a variante.
Trocas medianas 3 nas três formas; fração
mediana de dias φ<0 de 50,0% nas três.

## Os números

- **Q25 é o parcial, exatamente.** O piso 0,25
  nunca morde: o λ da rampa W10L10 já tem mínimo
  0,25, então max(λ, 0,25) = λ sempre. Diferença
  zero em NAV, giro, chamadas e fração vencendo
  o L1 nas 36 células (3 pares × 12). Piso fixo
  abaixo do mínimo da rampa é decoração — o
  eixo só existe acima de 0,25 nesta rampa.
- **Q35 não entrega o p90; o limiar está entre
  0,35 e 0,50.** Desvio máximo carregado p90:
  D15 parcial/Q25 24,7–25,5% do NAV → Q35
  20,0–20,6% → Q50 15,0–15,1%; D20 parcial/Q25
  27,1–27,7% → Q35 21,9–22,9% → Q50 19,9%
  (LIN/QUAD × 3 formas × F̄ ∈ {10; 50} × 3
  pares). O Q35 compra confiabilidade (fração
  vencendo o L1 sobe em 35 das 36 células contra
  o parcial, +0,00 a +2,35 pontos) e corta 0–1
  chamada com US$ 0,9 mil a US$ 3,8 mil de giro
  extra, mas a promessa de p90 ≤ teto continua
  exigindo piso fixo perto de 0,50.
- **O adaptativo A75 entrega o p90 com menos
  giro que o Q50.** P90 do A75: D15 14,9%, D20
  19,9% — igual ao Q50 dentro do ruído — com
  giro mediano US$ 2,3 mil a US$ 4,4 mil menor
  que o Q50 em 90 dias, conforme o par (D15 o
  maior). O preço é confiabilidade: fração
  vencendo o L1 do A75 fica −1,70 a +0,30
  pontos abaixo do Q50 (acima só em 4 das 36
  células), embora ainda suba contra o parcial
  nas 36 células (+0,30 a +2,90 pontos). Desvio
  médio carregado do A75 fica entre o Q35 e o
  Q50 (BT9D20: parcial 6,21–6,30% → Q35
  6,00–6,05%, A75 5,96–6,00%, Q50 5,73–5,77%).
  Chamadas: BT9D20 17 (parcial) → 16 (A75/Q35)
  → 15–16 (Q50); BT9D15 20 → 18 (A75/Q50).
- **O adaptativo A50 entrega o p90 e supera o
  Q50 em confiabilidade, pagando giro.** P90 do
  A50: D15 14,9%, D20 19,8–19,9%. Fração
  vencendo o L1 acima do Q50 em 34 das 36
  células (empate em 2, +0,00 a +2,10 pontos) e
  acima do parcial nas 36 (+0,55 a +4,80
  pontos), com giro US$ 0,2 mil a US$ 3,4 mil
  maior que o Q50 e o menor desvio médio das
  variantes medidas (BT9D20 5,62–5,64%). É a
  dose certa no evento grande: no salto de +20%
  do self-check (desvio pré-chamada de 50% do
  NAV, λ da rampa 0,25), o A50/A75 mantém o
  resíduo em ~10,5%/15,5% (o F do dia soma ao
  desvio) enquanto o Q50 deixa 25,6% — acima do
  teto, disparando de novo no dia seguinte.
- **NAV mediano ambíguo em todas as variantes.**
  Contra o parcial: Q35 −US$ 244,71 a
  +US$ 224,37, Q50 −US$ 218,57 a +US$ 403,00,
  A75 −US$ 153,54 a +US$ 237,95, A50
  −US$ 257,71 a +US$ 331,21 — sem sinal
  consistente. A75 contra Q50 é positivo em 18
  das 36 células; A50 contra Q50, em 15 das 36.

## Leitura

O terceiro eixo ganha forma: não é só a dose do
piso, é se a dose é fixa ou proporcional ao
evento. Piso fixo ≤ 0,25 é inerte nesta rampa e
0,35 não entrega a promessa de p90; o adaptativo
A75 entrega o mesmo p90 do Q50 gastando
US$ 2,3–4,4 mil a menos de giro, ao custo de
~1 ponto de confiabilidade, e o A50 troca giro
extra por confiabilidade acima do Q50 e resíduo
limitado mesmo no salto grande. Candidatos a
preparar: BT9D20A75 (promessa p90, giro mínimo)
ou BT9D20A50 (confiabilidade e cauda). Nada
disto decide a Fase 2; prepara a decisão junto
da T26, T36, T90–T117 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos/pisos/resíduos são grade, não
estimativa nem cotação de keeper/gas (M4) —
piso fixo entre 0,35 e 0,50, resíduo adaptativo
fora de {50%; 75%}, teto < 15%, BT6/BT15/BT18
com piso, reforço também na banda e c ≠ 10 bps
fora da grade; vencedor de grade tem viés de
seleção e medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui é o Q25 idêntico
ao parcial, o p90 do Q35 acima do teto e o do
A75/A50 no teto, não o NAV mediano); desvio
máximo medido só no fechamento diário
pós-decisão, pico intradia e pré-chamada maiores
— com keeper intradia de verdade o resíduo
pesaria mais e a dose ótima pode subir; o alvo
adaptativo é calculado sobre o NAV pré-custo, e
o F pago soma ao desvio pós-decisão; parte do
ganho da banda larga é dose de λ, não economia
de custo, e pode não sobreviver a outra
janela/largura de rampa (com rampa de mínimo
menor, piso fixo baixo voltaria a morder);
funding fora do NAV; se a chamada diária já
acontece por outro motivo, o F marginal é ~zero
e o piso só custa giro; fronteira de liquidação
com delta derivado não medida além do desvio;
captura é razão de medianas contra oráculo sem
teto/piso; piso zero, liquidação C1 não modelada
além do zero do NAV.
