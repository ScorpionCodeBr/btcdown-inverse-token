# Tese 125 — Alvo absoluto só no teto, e escalonado

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t125_residuo_absoluto_teto.py`
> (semente fixa 125), cenário 138 cruza os mesmos.

## A pergunta

A T124 ressalvou alvo absoluto também no teto fora
da grade: o U675 mira resíduo pós-decisão de 6,75%
do NAV em **toda** chamada, enquanto o A75 só-teto
mira 15% do NAV (75% do teto de 20%) só quando o
desvio cruza o teto. Um alvo absoluto só no teto
(UT45/UT675: 4,5%/6,75% do NAV na chamada de teto,
rampa parcial fora dele) perde alguma coisa contra
o U675 em toda chamada? E um escalonado U90T45
(9,0% na chamada de banda, 4,5% na de teto) compra
algo além do degrau forte sozinho?

## O desenho medido

Pares BT6D20, BT9D20 (âncora) e BT15D20, cada um
em parcial, A75 só-teto, U675 em toda chamada,
UT675, UT45 e U90T45. Referências L1 diário, BT9
sem teto e oráculo BT3. Gas LIN (F ∝ |r|) e QUAD
(F ∝ r²) da T109, F̄ ∈ {10; 50} US$/chamada,
c = 10 bps sobre |trade|, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Trocas medianas 3 e fração mediana de dias φ<0 de
50,0% nas três formas. Identidade de sanidade em
self-check: UT15 = A75 (15% do NAV = 75% do teto
de 20%), resultado idêntico no salto +20%.

## Os números

- **A dose só importa no teto: UT675 ≈ U675.** No
  BT15 o UT675 é **exatamente igual** ao U675 nas
  15 células (NAV mediano idêntico ao centavo): a
  chamada de banda larga ou já é chamada de teto,
  ou a rampa já deixa resíduo abaixo de 6,75%. No
  BT9 a diferença máxima de NAV mediano é
  US$ 16,20 (11 de 15 células exatas; fração
  vencendo o L1 dentro de ±0,10 ponto, giro dentro
  de ±US$ 0,2 mil). Só no BT6 o degrau de banda
  morde de verdade — e mesmo lá o UT675 empata em
  NAV (ganha 6 de 12, −US$ 66 a +US$ 123) pagando
  fração vencendo ganhando só 2 de 12 (−0,20 a
  +0,05 ponto). A promessa "resíduo ≤ 6,75% em
  toda chamada" e a promessa "resíduo ≤ 6,75% na
  chamada de teto" são, na grade, a mesma regra.
- **O escalonado colapsa no só-teto.** O U90T45 é
  exatamente igual ao UT45 no BT9 e no BT15 (15 de
  15 células) e quase igual no BT6 (diferença
  máxima de NAV US$ 57,10, NAV nunca ganha): o
  degrau fraco de 9,0% na banda quase nunca morde
  além da rampa. Escalonar não compra nada que o
  degrau forte sozinho não compre — é complexidade
  sem efeito medido.
- **Degrau forte no teto ajuda; o A75 é fraco
  demais.** O UT45 contra o U675: fração vencendo
  o L1 ganha 11 de 12 no BT6 (0,00 a +1,10 ponto),
  10 de 12 no BT9 (−0,30 a +0,60) e 10 de 12 no
  BT15 (−0,05 a +1,40), NAV mediano ganha 8–10 de
  12 por largura, ao custo de US$ 1,1–3,8 mil de
  giro a mais e desvio médio 0,08–0,13 ponto
  menor. Contra o A75 só-teto, o UT675 ganha
  fração vencendo nas 12 células em toda largura
  (+0,05 a +2,75 pontos) com desvio médio
  0,47–0,65 ponto menor, pagando US$ 6,0–10,1 mil
  de giro e NAV ambíguo. O p90 do desvio máximo
  fica em 19,8% do NAV em todas as variantes com
  alvo absoluto (o teto manda, T122); sem alvo,
  o parcial tem p90 de 27,0–28,4% na âncora.
- **A largura continua mandando.** O BT15D20UT675
  perde da âncora BT9D20U675 em fração vencendo
  nas 12 células (−8,25 a −2,35 pontos), e nem o
  UT45 no BT15 fecha o buraco (U90T45: −7,85 a
  −0,95 ponto): frequência de gatilho, não dose
  (T124), segue sendo o gargalo da banda larga.

## Leitura

A forma mais simples da promessa basta: declarar
o alvo absoluto **só no teto** — "quando o desvio
cruza 20% do NAV, a chamada deixa resíduo
≤ 6,75% (ou 4,5%) do NAV" — entrega o mesmo que
o alvo em toda chamada no BT9/BT15 e quase o
mesmo no BT6, sem degrau de banda para calibrar
nem escalonamento para manter. Candidato vira
BT9D20UT45 ou BT9D20UT675 (≈ U675 ≈ A75B ≈ Q75B),
com a escolha 4,5% × 6,75% trocando giro por
confiabilidade; largura continua decisão de F
real do keeper (M4). Nada disto decide a Fase 2;
prepara a decisão junto da T26, T36, T90–T124 e
do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas (M4) — alvo só-teto entre
4,5% e 6,75%, teto ≠ 20% com alvo absoluto
(UT15 = A75 só vale a 20%), piso entre 0,50 e
0,75 e c ≠ 10 bps fora da grade; vencedor de
grade tem viés de seleção e medianas de 2.000
caminhos têm erro de amostragem — diferenças
abaixo de ~0,5% não são ranking (o sinal robusto
aqui são as igualdades exatas UT675 = U675 no
BT15 e U90T45 = UT45 no BT9/BT15, e o UT45
ganhando fração vencendo em 10–11 de 12 por
largura, não o NAV mediano célula a célula);
desvio máximo medido só no fechamento diário
pós-decisão, pico intradia e pré-chamada maiores;
parte do ganho do reforço é dose de λ, não
economia de custo, e pode não sobreviver a outra
janela/largura de rampa; funding fora do NAV; se
a chamada diária já acontece por outro motivo, o
F marginal é ~zero e a dose mais forte vence por
construção; fronteira de liquidação com delta
derivado não medida além do desvio; captura é
razão de medianas contra oráculo sem teto/piso;
piso zero, liquidação C1 não modelada além do
zero do NAV.
