# Tese 127 — Custo proporcional c fora de 10 bps

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t127_custo_proporcional.py`
> (semente fixa 127), cenário 140 cruza os mesmos.

## A pergunta

A T126 ressalvou c ≠ 10 bps fora da grade: todas as
conclusões de teto/dose — D15 compra promessa
pagando NAV, D25 perde confiabilidade sem resgate
por dose, UT45 compra confiabilidade pagando giro —
foram medidas a c = 10 bps sobre |trade|. Se a venue
real cobrar 5 bps (maker barato) ou 40 bps (taker +
slippage), algum ranking inverte? Pares BT9D15,
BT9D20 (âncora), BT9D25, BT6D15 e BT15D25 em parcial
e UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20 como referência de dose fraca, com
c ∈ {5; 10; 20; 40} bps.

## O desenho medido

Referências L1 diário, BT9 sem teto e oráculo BT3.
Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000 caminhos
AR(1) de 90 dias por forma (σ = 3,5%/dia, histórico
prévio de 90 dias, fase inicial aleatorizada 0–60
dias, NAV inicial US$ 90.000). Trocas medianas 3 nas
três formas; fração mediana de dias φ<0 de 48,9%
(GEOM), 50,0% (MIN25) e 51,1% (FIXO). Identidade de
sanidade em self-check: num salto único +10%,
chamadas e giro não dependem de c e o NAV cai
exatamente c × giro.

## Os números

- **Nenhum ranking de teto/dose inverte entre 5 e
  40 bps.** BT9D15UT675 contra a âncora BT9D20UT675:
  fração vencendo o L1 ganha 11/12 células a 5 bps e
  12/12 a 10/20/40 bps (+0,30 a +2,80 pontos), NAV
  mediano ganha 0/12 a 5/10/20 bps e 1/12 a 40 bps
  (−US$ 597 a +US$ 26 no conjunto). BT9D25UT675 e
  BT9D25UT45 perdem fração vencendo nas 12 células
  em todo c (−0,55 a −2,45 pontos) — dose forte
  segue sem resgatar o teto folgado, mesmo com o
  giro menor valendo 8× mais a 40 bps. UT45 contra
  UT675 no BT9D20: NAV mediano perde 12/12 em todo
  c, fração vencendo ganha 7–9/12. A75 contra
  UT675: fração vencendo perde 12/12 em todo c.
  O p90 do desvio máximo é imóvel em c: 14,9%
  (D15), 19,8% (D20), 24,7% (D25) do NAV.
- **A aritmética explica a invariância.** As
  diferenças de giro entre candidatos vizinhos são
  pequenas: D15 gira US$ 6,6–10,7 mil a mais que a
  âncora em 90 dias, UT45 US$ 2,4–4,2 mil a mais,
  D25 US$ 4,5–6,9 mil a menos. Mesmo a 40 bps, isso
  vale US$ 10–43 — uma ordem abaixo dos buracos de
  NAV mediano (centenas de dólares) e sem efeito
  sobre a fração vencendo, que responde à frequência
  de gatilho. Nem os extremos viram: BT6D15UT675
  (giro +US$ 25,8–33,6 mil) ganha fração vencendo
  12/12 em todo c e NAV em só 2–4/12; BT15D25UT675
  (giro −US$ 36,1–41,0 mil) perde fração vencendo
  12/12 em todo c (−2,65 a −10,40 pontos).
- **Onde c manda é banda × L1 diário, não
  teto × dose.** O giro mediano do L1 é ~US$ 425–429
  mil/90 dias contra ~US$ 182 mil da âncora: subir c
  de 5 para 40 bps derruba o NAV mediano da âncora
  de US$ 85.035 para US$ 84.430 (mediana das células),
  mas derruba o L1 muito mais — a vantagem mediana
  da âncora sobre o L1 sobe de US$ 2.630 para
  US$ 3.474 e a fração vencendo o L1 sobe em todas
  as células (GEOM/LIN/F̄ = 50: 90,5% → 94,4%).
  Custo proporcional alto é argumento pela banda,
  não por um teto ou dose específicos.

## Leitura

c não é variável de decisão para teto/dose na faixa
5–40 bps: a promessa de dois números da T126
(teto = pior desvio; alvo absoluto no disparo =
confiabilidade) e o candidato BT9D20UT45/UT675
sobrevivem a qualquer c plausível de venue. A
cotação real de c (M4) continua importando para o
arrasto absoluto e a viabilidade — a 40 bps a
âncora paga ~US$ 730/90 dias só de custo
proporcional sobre o giro mediano — e para banda ×
diário, mas não precisa esperar para escolher teto
e dose. Nada disto decide a Fase 2; prepara a
decisão junto da T26, T36, T90–T126 e do pacote
§10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — c > 40 bps, c
correlacionado com |r| ou com o tamanho do trade
(impacto superlinear, que puniria dose forte mais
que o c linear medido), rebate maker (c negativo),
teto entre 15% e 25%, alvo só-teto entre 4,5% e
6,75% e piso entre 0,50 e 0,75 fora da grade;
vencedor de grade tem viés de seleção e medianas de
2.000 caminhos têm erro de amostragem — diferenças
abaixo de ~0,5% não são ranking (o sinal robusto
aqui é a ausência de inversão em 48 células por
comparação e o p90 imóvel em c, não o NAV mediano
célula a célula); desvio máximo medido só no
fechamento diário pós-decisão, pico intradia e
pré-chamada maiores; parte do ganho do reforço é
dose de λ, não economia de custo, e pode não
sobreviver a outra janela/largura de rampa; funding
fora do NAV; se a chamada diária já acontece por
outro motivo, o F marginal é ~zero e teto
apertado/dose forte vencem por construção; fronteira
de liquidação com delta derivado não medida além do
desvio; captura é razão de medianas contra oráculo
sem teto/piso; piso zero, liquidação C1 não modelada
além do zero do NAV.
