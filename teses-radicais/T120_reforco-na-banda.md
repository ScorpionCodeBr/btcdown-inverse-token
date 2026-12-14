# Tese 120 — Reforço também na banda

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t120_reforco_banda.py`
> (semente fixa 120), cenário 133 cruza os mesmos.

## A pergunta

A T117/T118/T119 reforçam a dose — piso de λ ou
resíduo adaptativo — só no gatilho de teto; a
chamada de banda sozinha segue parcial W10L10. A
ressalva da T119 deixou o reforço também na banda
fora da grade. Reforçar também a chamada comum
compra fração vencendo o L1 e desvio médio, e a
que preço em giro e chamadas — ou a dose extra só
paga onde o teto já pagava?

## O desenho medido

Pares BT9D15, BT9D20 e BT12D20, cada um em sete
variantes: parcial (sem piso), Q50 (piso fixo só
no teto, âncora da T117), Q50B/Q75B/Q90B (piso
fixo em toda chamada, banda ou teto) e A75/A90
(resíduo adaptativo só no teto, âncoras da T119).
Referências L1 diário, BT9 sem teto e oráculo
BT3. Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, c = 10 bps sobre
|trade|, formas GEOM, MIN25 e FIXO (média 30
dias, φ = −0,4/+0,4), 2.000 caminhos AR(1) de
90 dias por forma (σ = 3,5%/dia, histórico prévio
de 90 dias, fase inicial aleatorizada 0–60 dias,
NAV inicial US$ 90.000). Trocas medianas 3 e
fração mediana de dias φ<0 de 50,0% nas três
formas.

## Os números

- **Q50B é quase redundante: o piso de 0,50 na
  banda quase nunca morde fora do teto.** Contra
  o Q50 só-teto, o Q50B tem fração vencendo o L1
  idêntica nas 36 células, giro mediano idêntico
  nas 36 e NAV mediano de −US$ 47 a US$ 0. É
  aritmética, não acaso: a chamada de banda exige
  λ × desvio ≥ banda, então piso q só morde fora
  do teto se banda/q < teto — BT9D15 e BT12D20
  pedem q > 0,60 (o Q50B nunca morde fora do
  teto) e o BT9D20 pede q > 0,45, com janela
  estreita de desvio entre 18% e 20% do NAV.
- **Q75B e Q90B mordem — e compram
  confiabilidade, não p90.** O p90 do desvio
  máximo já estava no teto com qualquer reforço
  só-teto (D15 14,9–15,3%, D20 19,8–19,9% do
  NAV) e não se move. O que a dose na banda
  compra é desvio médio e fração vencendo o L1:
  contra o A75, o Q75B vence em fração nas 36
  células (+0,15 a +3,30 pontos) com desvio
  médio 0,55–0,68 ponto menor (BT9D20: 5,98–
  6,04% → 5,40–5,44%), e o Q90B vence nas 36
  (+0,70 a +3,25 pontos) com desvio médio
  0,72–0,84 ponto menor.
- **O preço é giro, e o NAV mediano não paga.**
  Contra o A75: Q75B gira US$ 8,2 mil a US$ 15,5
  mil a mais em 90 dias e Q90B, US$ 14,5 mil a
  US$ 25,6 mil a mais, com 1–2 chamadas a menos
  (dose maior espaça as chamadas: disparos de
  teto medianos caem de 5–10 no A75 para 4–8 no
  Q75B e 3–8 no Q90B). NAV mediano contra o A75:
  Q75B −US$ 391 a +US$ 156 (positivo em 7 das 36
  células), Q90B −US$ 689 a +US$ 292 (12 das
  36) — ambíguo e levemente contra, como nas
  doses só-teto. Contra o parcial, Q75B/Q90B
  vencem em fração nas 36 células (+0,65 a
  +5,90 e +1,20 a +6,40 pontos) pagando US$
  10,5–19,5 mil e US$ 16,1–29,6 mil de giro.

## Leitura

O eixo da banda só existe acima de q = banda/
teto: abaixo dele, reforço na banda é o mesmo
reforço no teto com outro nome (Q50B ≈ Q50).
Acima dele, a dose na banda é uma compra de
confiabilidade e desvio médio — não da promessa
p90, que o teto já entrega — a preço de giro
bem maior que o do adaptativo só-teto, sem sinal
de NAV. Candidatos a preparar seguem BT9D20A75/
A90 (p90 com giro mínimo) ou BT9D20Q50; Q75B só
se a promessa declarada for desvio médio ou
fração vencendo o L1, não o teto. Nada disto
decide a Fase 2; prepara a decisão junto da T26,
T36, T90–T119 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos/pisos são grade, não estimativa nem
cotação de keeper/gas (M4) — resíduo adaptativo
também na banda, piso entre 0,50 e 0,75, teto
< 15%, BT6/BT15/BT18 com reforço e c ≠ 10 bps
fora da grade; vencedor de grade tem viés de
seleção e medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui é a redundância
aritmética do Q50B e a troca giro ×
confiabilidade do Q75B/Q90B, não o NAV mediano);
desvio máximo medido só no fechamento diário
pós-decisão, pico intradia e pré-chamada maiores
— com keeper intradia de verdade a dose na banda
pesaria mais; parte do ganho da banda larga é
dose de λ, não economia de custo, e pode não
sobreviver a outra janela/largura de rampa;
funding fora do NAV; se a chamada diária já
acontece por outro motivo, o F marginal é ~zero
e a dose só custa giro; fronteira de liquidação
com delta derivado não medida além do desvio;
captura é razão de medianas contra oráculo sem
teto/piso; piso zero, liquidação C1 não modelada
além do zero do NAV.
