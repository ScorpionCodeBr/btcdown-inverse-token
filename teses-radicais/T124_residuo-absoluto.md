# Tese 124 — Alvo absoluto de resíduo, desacoplado da banda

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t124_residuo_absoluto.py`
> (semente fixa 124), cenário 137 cruza os mesmos.

## A pergunta

A T123 ressalvou alvo absoluto em % do NAV
desacoplado da banda fora da grade: o A75B mira
75% da banda, então a mesma dose nominal vale
4,5% do NAV no BT6, 6,75% no BT9 e 11,25% no
BT15 — a largura muda o significado do alvo, e
no BT15 ele era fraco demais. Um alvo absoluto
igual em qualquer largura (U45/U675/U90: resíduo
pós-decisão de 4,5%/6,75%/9,0% do NAV em toda
chamada) resgata a banda larga, barateia a
estreita, ou só renomeia a dose do BT9?

## O desenho medido

Pares BT6D20, BT9D20 (âncora) e BT15D20, cada um
em parcial, A75 só-teto, Q75B, A75B (fração da
banda) e U45/U675/U90 (alvo absoluto, A75 mantido
no teto — vale o alvo mais forte). Referências L1
diário, BT9 sem teto e oráculo BT3. Gas LIN
(F ∝ |r|) e QUAD (F ∝ r²) da T109, F̄ ∈ {10; 50}
US$/chamada, c = 10 bps sobre |trade|, formas
GEOM, MIN25 e FIXO (média 30 dias, φ = −0,4/+0,4),
2.000 caminhos AR(1) de 90 dias por forma
(σ = 3,5%/dia, histórico prévio de 90 dias, fase
inicial aleatorizada 0–60 dias, NAV inicial
US$ 90.000). Trocas medianas 3 e fração mediana
de dias φ<0 de 50,0–51,1% nas três formas.
Identidades de sanidade exatas no CSV:
BT6D20U45 = BT6D20A75B e BT9D20U675 = BT9D20A75B
(zero de diferença nas 12 células cada).

## Os números

- **No BT15 o alvo absoluto resgata a dose, não
  a banda.** O BT15D20U675 contra o A75B: fração
  vencendo o L1 ganha 11 de 12 células (−0,30 a
  +1,60 ponto), desvio médio 0,27–0,31 ponto
  menor (6,73–6,76% contra 7,01–7,05%), 0–1
  chamada a menos, pagando US$ 4,5–6,8 mil de
  giro, NAV mediano ambíguo (−US$ 264 a +US$ 262,
  ganha 5 de 12). Contra o Q75B empata em NAV
  (ganha 6 de 12) com US$ 1,2–2,7 mil menos giro
  e fração vencendo ganhando só 5 de 12. Mas
  contra o BT9D20U675 continua perdendo fração
  vencendo nas 12 células (−7,20 a −2,05 pontos)
  com desvio médio 1,24–1,31 ponto maior: quem
  manda na confiabilidade da banda larga é a
  frequência do gatilho (9 contra 14–15 chamadas),
  não o tamanho da dose quando ela dispara. Nem
  o U45 no BT15 fecha esse buraco (−8,65 a −1,50
  pontos contra a âncora).
- **No BT6 a fração da banda superdosa; o alvo
  absoluto barateia.** O BT6D20U675 (6,75% contra
  os 4,5% do A75B) ganha NAV mediano em 11 de 12
  células (−US$ 96 a +US$ 369) com US$ 2,1–3,0 mil
  menos giro e mesmas chamadas, ao custo de
  fração vencendo ganhando só 2 de 12 (−1,40 a
  +0,35 ponto) e desvio médio 0,09–0,12 ponto
  maior. Contra o Q75B também empata ganhando
  (NAV 8 de 12, giro US$ 0,5–2,2 mil menor).
  Contra a âncora BT9D20U675, o BT6D20U675 ganha
  fração vencendo em 11 de 12 pagando 6 chamadas
  e US$ 19,5–23,6 mil de giro — a largura segue
  trocando custo por confiabilidade.
- **p90 imóvel e dose fraca tem limite.** O p90
  do desvio máximo fica em 19,8–19,9% do NAV em
  todas as variantes (o teto manda, T122). O
  U90 no BT15 ganha NAV do A75B em 9 de 12, mas
  no BT9 perde em 10 de 12 e no BT6 empata
  (5 de 12) com fração vencendo pior: alvo
  absoluto fraco demais vira dose fraca em
  qualquer largura.

## Leitura

O alvo absoluto é a forma certa de declarar a
promessa — "resíduo pós-chamada ≤ 6,75% do NAV"
significa o mesmo em qualquer largura, enquanto
"75% da banda" muda de dose com a largura — e
ele corrige os dois extremos da T123: resgata a
dose no BT15 e barateia a superdose no BT6, sem
mudar a âncora (BT9D20U675 = BT9D20A75B). O que
ele não faz é resgatar a banda larga: a
confiabilidade perdida no BT15 é frequência de
gatilho, não dose. Candidato vira BT9D20U675
(≈ A75B ≈ Q75B) com a promessa declarada em %
do NAV; largura continua decisão de F real do
keeper (M4). Nada disto decide a Fase 2; prepara
a decisão junto da T26, T36, T90–T123 e do
pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas (M4) — alvo absoluto entre
4,5% e 6,75% ou entre 6,75% e 9,0%, alvo
absoluto também no teto (hoje A75 = 15% do NAV),
piso entre 0,50 e 0,75 e c ≠ 10 bps fora da
grade; vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui são as identidades
exatas, o resgate da dose no BT15 sem resgate da
banda e o barateamento no BT6, não o NAV mediano
célula a célula); desvio máximo medido só no
fechamento diário pós-decisão, pico intradia e
pré-chamada maiores; parte do ganho do reforço é
dose de λ, não economia de custo, e pode não
sobreviver a outra janela/largura de rampa;
funding fora do NAV; se a chamada diária já
acontece por outro motivo, o F marginal é ~zero
e a dose mais forte vence por construção;
fronteira de liquidação com delta derivado não
medida além do desvio; captura é razão de
medianas contra oráculo sem teto/piso; piso
zero, liquidação C1 não modelada além do zero
do NAV.
