# Tese 128 — Impacto superlinear no tamanho do trade

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t128_impacto_superlinear.py`
> (semente fixa 128), cenário 141 cruza os mesmos.

## A pergunta

A T127 ressalvou c superlinear fora da grade: com c
linear de 5 a 40 bps nenhum ranking de teto/dose
inverte, mas impacto de mercado cresce com o tamanho
do trade — e puniria dose forte (trades maiores no
disparo do teto) e banda larga (trades concentrados)
mais que o c linear medido. Esta tese mantém
c = 10 bps linear e soma impacto quadrático
γ · trade²/NAV por chamada, γ ∈ {0; 0,01; 0,04;
0,08}: num trade de 10% do NAV a taxa extra é
0/10/40/80 bps, num de 20% é 0/20/80/160 bps.
Pares BT9D15, BT9D20 (âncora), BT9D25, BT6D15 e
BT15D25 em parcial e UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20 como referência de
dose fraca.

## O desenho medido

Referências L1 diário, BT9 sem teto e oráculo BT3.
Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000 caminhos
AR(1) de 90 dias por forma (σ = 3,5%/dia, histórico
prévio de 90 dias, fase inicial aleatorizada 0–60
dias, NAV inicial US$ 90.000). Trocas medianas 3 nas
três formas; fração mediana de dias φ<0 de 50,0%
nas três. Identidades de sanidade em self-check:
γ = 0 reproduz o c linear exato e, num salto único
+10%, chamadas e giro não dependem de γ e o NAV cai
exatamente c·giro + γ·giro²/NAV pré-custo.

## Os números

- **O teto não inverte — e o apertado melhora.**
  BT9D15UT675 contra a âncora BT9D20UT675: fração
  vencendo o L1 ganha 11/12 células a γ = 0 e 12/12
  a γ = 0,04/0,08 (+0,15 a +5,45 pontos a γ = 0,08),
  NAV mediano perde em 11–12/12 em todo γ
  (−US$ 698 a +US$ 5 no conjunto). BT9D25 perde
  fração vencendo nas 12 células em todo γ, com ou
  sem UT45 (−3,45 a −0,70 ponto), e a vantagem de
  NAV do D25 erode no extremo (ganha 12/12 até
  γ = 0,04, 9/12 a γ = 0,08). O p90 do desvio máximo
  é imóvel em γ: 14,9% (D15), 19,8% (D20), 24,7%
  (D25) do NAV. A aritmética: quadrático premia
  fracionar — a γ = 0,08 o arrasto extra sobre
  γ = 0 é US$ 2.095 (mediana das células) no D15,
  US$ 2.197 na âncora, US$ 2.369 no BT15D25 e
  US$ 2.878 no L1 diário, cujo giro gigante
  (~US$ 425–432 mil/90 dias) domina o tamanho
  pequeno de cada trade. A vantagem mediana da
  âncora sobre o L1 sobe de US$ 3.549 (γ = 0) para
  US$ 3.856 (γ = 0,08).
- **Onde o impacto morde é a dose forte.** UT45
  contra UT675 no BT9D20: fração vencendo o L1
  ganha 8/12 células a γ = 0, 7/12 a γ = 0,01,
  5/12 a γ = 0,04 e só 2/12 a γ = 0,08; NAV
  mediano ganha 5/12 a γ = 0 e 0/12 a γ ≥ 0,04
  (−US$ 386 a −US$ 9). O espelho confirma: o A75
  (dose fraca, resíduo-alvo 15% do NAV) contra o
  UT675 perde fração vencendo nas 12 células a
  γ = 0 e já empata 6/12 a γ = 0,08, ganhando NAV
  mediano em 12/12 (+US$ 35 a +US$ 640); o parcial
  idem (fração 0/12 → 2/12, NAV 9/12 → 12/12).
  Dose forte compra confiabilidade com trades
  grandes no disparo — exatamente o que o termo
  quadrático taxa (arrasto extra a γ = 0,08:
  UT45 US$ 2.327 contra A75 US$ 1.974).
- **O arrasto absoluto é o preço real.** A γ = 0,08
  o NAV mediano da âncora cai de US$ 86.124 para
  US$ 83.898 (mediana das células) e o arrasto
  mediano sobe de US$ 919 para US$ 3.095/90 dias —
  impacto dessa ordem é argumento de viabilidade e
  de execução (fracionar a chamada no tempo corta o
  termo quadrático), não de teto.

## Leitura

A promessa de dois números da T126 sobrevive ao
impacto quadrático: teto apertado segue comprando
promessa e confiabilidade pagando NAV, teto folgado
segue sem resgate. O que muda é a dose: UT45 só é
candidato se o impacto real for fraco (γ ≲ 0,01,
≤10 bps extras num trade de 10% do NAV); com
impacto forte, UT675 — ou até dose fraca tipo A75 —
volta a empatar/vencer, e a escolha passa a depender
da curva de impacto cotada na venue (M4) e de a
execução poder fracionar a chamada (TWAP dentro do
disparo), o que o modelo não permite. Candidato
condicional: BT9D20UT675 sob impacto forte,
BT9D20UT45 sob impacto fraco; teto D15/D20 pela
promessa declarada, como na T126. Nada disto decide
a Fase 2; prepara a decisão junto da T26, T36,
T90–T127 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/γ,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ > 0,08, forma
raiz-quadrada de impacto (Almgren) em vez de
quadrática, impacto como fração do NAV (supõe
profundidade escalando com o vault; capacidade é a
T43), fracionamento/TWAP dentro da chamada (cortaria
o termo quadrático e resgataria a dose forte), c
correlacionado com |r|, rebate maker (c negativo),
teto entre 15% e 25%, alvo só-teto entre 4,5% e
6,75% e piso entre 0,50 e 0,75 fora da grade;
vencedor de grade tem viés de seleção e medianas de
2.000 caminhos têm erro de amostragem — diferenças
abaixo de ~0,5% não são ranking (o sinal robusto
aqui é a erosão monotônica do UT45 em γ, 8→7→5→2
células, e o p90 imóvel, não o NAV mediano célula a
célula); desvio máximo medido só no fechamento
diário pós-decisão, pico intradia e pré-chamada
maiores; parte do ganho do reforço é dose de λ, não
economia de custo, e pode não sobreviver a outra
janela/largura de rampa; funding fora do NAV; se a
chamada diária já acontece por outro motivo, o F
marginal é ~zero e teto apertado/dose forte vencem
por construção; fronteira de liquidação com delta
derivado não medida além do desvio; captura é razão
de medianas contra oráculo sem teto/piso; piso zero,
liquidação C1 não modelada além do zero do NAV.
