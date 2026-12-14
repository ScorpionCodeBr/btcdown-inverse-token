# Tese 129 — Fracionamento/TWAP dentro da chamada

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t129_fracionamento_twap.py`
> (semente fixa 129), cenário 142 cruza os mesmos.

## A pergunta

A T128 ressalvou fracionamento/TWAP fora da grade:
com impacto quadrático γ·trade²/NAV a dose forte
UT45 erode (fração vencendo o L1 8/12 células a
γ = 0, 2/12 a γ = 0,08), mas fatiar o trade da
chamada em n fatias iguais corta o termo quadrático
por n — n·γ·(trade/n)²/NAV = γ·trade²/(n·NAV) — ao
preço de (n−1) ordens extras por chamada e de hedge
parcial durante a execução. Esta tese mede
n ∈ {1; 2; 4; 8} sob γ ∈ {0,01; 0,04; 0,08},
c = 10 bps linear, custo por fatia extra s = 0 na
grade, com o ponto de equilíbrio s* derivado por
célula (economia mediana de NAV contra n = 1 dividida
por (n−1)·chamadas medianas): acima de s* por ordem
extra, fatiar não paga. Pares BT9D15, BT9D20
(âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20; L1 diário e oráculo
BT3 fatiam no mesmo n (comparação justa), e o
cruzamento UT45-fatiado contra UT675-n = 1 mede o
teto do resgate.

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000 caminhos
AR(1) de 90 dias por forma (σ = 3,5%/dia, histórico
prévio de 90 dias, fase inicial aleatorizada 0–60
dias, NAV inicial US$ 90.000). Trocas medianas 3 nas
três formas; fração mediana de dias φ<0 de
50,0–50,6%. Identidades de sanidade em self-check:
n = 1 reproduz a T128 exata e, num salto único +10%,
chamadas e giro não dependem de n e o NAV cai
exatamente c·giro + γ·giro²/(n·NAV pré-custo), com
NAV monotônico em n.

## Os números

- **Fatiar resgata a dose forte, na razão γ/n.**
  UT45 contra UT675 no mesmo n, BT9D20: a γ = 0,08 a
  fração vencendo o L1 vai de 1/12 células (n = 1)
  para 3/12 (n = 2), 9/12 (n = 4) e 10/12 (n = 8), e
  o NAV mediano de 0/12 para 5/12; a γ = 0,04, fração
  3/12 → 9/12 → 10/12 → 11/12. A equivalência é a
  esperada: (γ = 0,08, n = 8) reproduz (γ = 0,01,
  n = 1) — fração 10/12 nos dois, diferença mediana
  de NAV −US$ 70 nos dois — porque o modelo só enxerga
  γ/n. O espelho confirma: o A75 (dose fraca), que a
  γ = 0,08 e n = 1 ganhava fração em 7/12 células
  contra o UT675, volta a 2/12 com n = 8. Ou seja, a
  erosão da T128 não é da dose: é do trade único.
- **O equilíbrio s* é alto na banda e baixo no
  diário.** Economia mediana de NAV (90 dias) e s*
  por fatia extra, mediana das células: âncora
  BT9D20UT675 a γ = 0,08 economiza US$ 1.044 (n = 2,
  s* = US$ 69,60), US$ 1.623 (n = 4, s* = US$ 36,06)
  e US$ 1.900 (n = 8, s* = US$ 18,11), com 15 chamadas
  medianas; UT45 idem, s* um pouco maior (US$ 78,03 /
  39,47 / 19,78). A γ = 0,04 os s* caem pela metade
  (âncora n = 4: US$ 18,37) e a γ = 0,01 para
  US$ 4,58. O L1 diário economiza mais no absoluto
  (US$ 2.648 a γ = 0,08, n = 8) mas com 90 chamadas o
  s* desaba (n = 4: US$ 8,40; n = 8: US$ 4,20):
  fatiar paga onde as chamadas são poucas e grandes —
  exatamente o desenho de banda+teto — e mal paga no
  rebalanceamento diário. Se a ordem extra custar
  menos que ~US$ 18–36 (venue com TWAP nativo, sem
  gas por fatia), n = 4–8 a γ forte é ganho líquido
  mediano de US$ 1,6–1,9 mil/90 dias na âncora; se
  cada fatia for uma transação on-chain a F̄ = US$ 50,
  não paga nem a γ = 0,08.
- **O teto não se move.** BT9D15UT675 ganha fração
  vencendo da âncora em 12/12 células em todo n e γ
  (perdendo NAV mediano), BT9D25 perde fração em
  0/12 mesmo com UT45 fatiado, e o p90 do desvio
  máximo é imóvel em n: 14,9% (D15), 19,8% (D20),
  24,6–24,7% (D25) do NAV. Fracionamento é decisão de
  execução/dose, não de promessa.

## Leitura

A condição da T128 ("UT45 só sob impacto fraco")
vira condição de execução: UT45 com n ≥ 4 fatias
recupera o desempenho de impacto fraco mesmo a
γ = 0,08, desde que a ordem extra custe menos que
s* (≈US$ 36–39 a n = 4, γ = 0,08; ≈US$ 18 a
γ = 0,04) e que o hedge parcial durante o TWAP não
cobre o que o modelo não mede. Candidato condicional:
BT9D20UT45 com TWAP n = 4 se a venue oferecer
fracionamento barato (M4: cotar s e a curva de
impacto juntos); sem TWAP barato, vale a T128
(UT675 sob impacto forte). Teto D15/D20 pela promessa
declarada, como na T126. Nada disto decide a Fase 2;
prepara a decisão junto da T26, T36, T90–T128 e do
pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/γ/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — hedge parcial e
movimento de preço durante o TWAP não modelados
(fatia executa instantânea ao mesmo preço; na
prática o desvio fica aberto entre fatias e o preço
anda contra/a favor), impacto permanente vs
temporário não distinguidos (se parte do impacto for
permanente, fatiar corta menos que 1/n), forma
raiz-quadrada de impacto (Almgren) em vez de
quadrática, impacto como fração do NAV (supõe
profundidade escalando com o vault; capacidade é a
T43), s* é razão de medianas e não mediana da razão,
c correlacionado com |r|, rebate maker (c negativo),
teto entre 15% e 25%, alvo só-teto entre 4,5% e
6,75% e piso entre 0,50 e 0,75 fora da grade;
vencedor de grade tem viés de seleção e medianas de
2.000 caminhos têm erro de amostragem — diferenças
abaixo de ~0,5% não são ranking (o sinal robusto
aqui é a recuperação monotônica do UT45 em n e o
s* uma ordem de grandeza maior na banda que no L1,
não o NAV mediano célula a célula); desvio máximo
medido só no fechamento diário pós-decisão, pico
intradia e pré-chamada maiores; parte do ganho do
reforço é dose de λ, não economia de custo, e pode
não sobreviver a outra janela/largura de rampa;
funding fora do NAV; se a chamada diária já acontece
por outro motivo, o F marginal é ~zero e teto
apertado/dose forte vencem por construção; fronteira
de liquidação com delta derivado não medida além do
desvio; captura é razão de medianas contra oráculo
sem teto/piso; piso zero, liquidação C1 não modelada
além do zero do NAV.
