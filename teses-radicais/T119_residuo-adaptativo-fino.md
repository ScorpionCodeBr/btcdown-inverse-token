# Tese 119 — Resíduo adaptativo fino no teto

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t119_residuo_adaptativo_fino.py`
> (semente fixa 119), cenário 132 cruza os mesmos.

## A pergunta

A T118 mediu resíduos adaptativos {50%; 75%} do
teto e achou que o A75 entrega o p90 do teto com
menos giro que o piso fixo Q50. A ressalva deixou
resíduo fora de {50%; 75%} fora da grade. Duas
perguntas: (1) resíduo maior — dose menor, A85 ou
A90 — ainda entrega o p90, e a que preço em giro,
chamadas e fração vencendo o L1? (2) onde o
resíduo quebra a promessa — o A100, que mira
resíduo igual ao teto nominal, entrega?

## O desenho medido

Pares BT9D15, BT9D20 e BT12D20, cada um em oito
variantes: parcial (sem piso), Q50 (piso fixo,
âncora da T117/T118) e A50/A60/A75/A85/A90/A100
(adaptativo: no gatilho, λ = max(λ da rampa,
1 − resíduo × teto × NAV / desvio), mirando
deixar o desvio pós-decisão em 50% a 100% do
teto nominal; banda sozinha segue parcial
W10L10). Referências L1 diário, BT9 sem teto e
oráculo BT3. Gas LIN (F ∝ |r|) e QUAD (F ∝ r²)
da T109, F̄ ∈ {10; 50} US$/chamada, c = 10 bps
sobre |trade|, formas GEOM, MIN25 e FIXO (média
30 dias, φ = −0,4/+0,4), 2.000 caminhos AR(1)
de 90 dias por forma (σ = 3,5%/dia, histórico
prévio de 90 dias, fase inicial aleatorizada
0–60 dias, NAV inicial US$ 90.000). Trocas
medianas 3 e fração mediana de dias φ<0 de
50,0% nas três formas.

## Os números

- **A85 e A90 ainda entregam o p90 do teto.**
  Desvio máximo carregado p90: D15 14,9% do NAV
  e D20 19,9% para A50/A60/A75/A85/A90 — igual
  ao Q50 (D15 15,0–15,4%, D20 19,9%) dentro do
  ruído, contra 24,6–27,9% do parcial (LIN/QUAD
  × 3 formas × F̄ ∈ {10; 50} × 3 pares). Faz
  sentido aritmético: o resíduo-alvo fica abaixo
  do teto e o desvio de dia sem disparo também,
  então o máximo pós-decisão não passa do teto
  (mais o F do dia) enquanto o resíduo for
  menor que 100% dele.
- **A100 vaza o teto no p90.** Mirar resíduo
  igual ao teto deixa o F do dia empurrar o
  pós-decisão acima dele e re-disparar no dia
  seguinte (self-check: salto de +20% com
  λ = 0,25 deixa ~20,5% e 2 chamadas, contra
  ~18,5% e 1 chamada do A90). P90 do A100: D15
  15,1–15,6%, D20 20,1–20,5% do NAV — acima do
  teto nominal nas 36 células. O limiar do
  resíduo está entre 90% e 100% do teto.
- **Dose menor economiza giro e cobra
  confiabilidade.** Contra o A75: A85 gira
  US$ 0,7 mil a US$ 2,6 mil a menos em 90 dias
  e A90, US$ 0,9 mil a US$ 3,3 mil a menos, com
  0–1 chamada a mais (resíduo perto do teto
  re-dispara mais cedo: disparos medianos D20
  4–5 no A75 → 5 no A85/A90) e fração vencendo
  o L1 abaixo do A75 em 34 das 36 células
  (A85: −1,10 a +0,30 pontos; A90: −1,50 a
  −0,05 pontos). Contra o Q50, o A90 gira
  US$ 3,3 mil a US$ 7,2 mil a menos com
  −2,15 a +0,10 pontos de fração vencendo.
  Desvio médio carregado sobe com o resíduo
  (BT9D20: A50 5,63–5,68% → A75 5,95–6,03% →
  A90 6,08–6,15%, parcial 6,18–6,27%).
- **A60 é o meio-termo pelo outro lado.**
  Fração vencendo o L1 acima do A75 em 35 das
  36 células (−0,25 a +1,70 pontos) e acima do
  Q50 em 31 (empate em 2), pagando US$ 2,3 mil
  a US$ 5,4 mil de giro a mais que o A75, com
  desvio médio perto do Q50 (BT9D20
  5,74–5,80% contra 5,73–5,79%).
- **NAV mediano ambíguo, e nesta semente
  levemente contra o reforço.** Contra o
  parcial: A85 −US$ 202 a +US$ 91, A90 −US$ 270
  a +US$ 34, A100 −US$ 201 a +US$ 101, A60
  −US$ 398 a +US$ 18 — sem sinal consistente;
  A85/A90 contra o A75 são positivos em 31/28
  das 36 células, mas abaixo de ~0,5% do NAV.

## Leitura

O eixo do resíduo tem joelho, não ótimo pontual:
qualquer resíduo entre 50% e 90% do teto entrega
o mesmo p90, e a escolha é só quanta
confiabilidade (fração vencendo o L1, desvio
médio) se troca por giro e chamadas — A90/A85
para giro mínimo, A75 no meio, A60/A50 para
confiabilidade. A100 está fora: mira o teto e o
custo fixo vaza a promessa. Candidatos a
preparar: BT9D20A85/A90 (p90 com giro mínimo) ou
BT9D20A60 (confiabilidade perto do Q50 com dose
proporcional). Nada disto decide a Fase 2;
prepara a decisão junto da T26, T36, T90–T118 e
do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos/resíduos são grade, não estimativa
nem cotação de keeper/gas (M4) — resíduo entre
90% e 100%, teto < 15%, BT6/BT15/BT18 com
resíduo, reforço também na banda, piso fixo
entre 0,35 e 0,50 e c ≠ 10 bps fora da grade;
vencedor de grade tem viés de seleção e medianas
de 2.000 caminhos têm erro de amostragem —
diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é o p90 no teto até A90 e
acima dele no A100, e a troca giro ×
confiabilidade monotônica no resíduo, não o NAV
mediano); desvio máximo medido só no fechamento
diário pós-decisão, pico intradia e pré-chamada
maiores — com keeper intradia de verdade o
resíduo pesaria mais e a dose ótima pode subir;
o alvo adaptativo é calculado sobre o NAV
pré-custo, e o F pago soma ao desvio
pós-decisão (é o que quebra o A100); parte do
ganho da banda larga é dose de λ, não economia
de custo, e pode não sobreviver a outra
janela/largura de rampa; funding fora do NAV;
se a chamada diária já acontece por outro
motivo, o F marginal é ~zero e o resíduo só
custa giro; fronteira de liquidação com delta
derivado não medida além do desvio; captura é
razão de medianas contra oráculo sem
teto/piso; piso zero, liquidação C1 não
modelada além do zero do NAV.
