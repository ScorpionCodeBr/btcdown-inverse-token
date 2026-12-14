# Tese 123 — Resíduo adaptativo também na banda

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t123_residuo_banda.py`
> (semente fixa 123), cenário 136 cruza os mesmos.

## A pergunta

A T122 ressalvou resíduo adaptativo também na
banda fora da grade: até aqui o adaptativo (A75)
só mirava resíduo no disparo de teto e o reforço
em toda chamada era piso fixo (Q75B, T120). A
dose adaptativa em toda chamada — mirar um teto
absoluto de resíduo pós-decisão em vez de uma
fração do desvio — entrega a confiabilidade do
Q75B mais barato, ou o piso fixo já é a forma
certa? O cruzamento aritmético no BT9: o A75B
mira resíduo de 6,75% do NAV (75% da banda de
9%) e o Q75B deixa 25% do desvio pré-chamada —
iguais a desvio de 27% do NAV; abaixo o Q75B
deixa menos, acima o A75B deixa menos.

## O desenho medido

Pares BT6D20, BT9D20 (âncora) e BT15D20, cada um
em parcial, A75 só-teto, Q75B (piso fixo em toda
chamada) e A50B/A75B/A100B (resíduo-alvo de
50%/75%/100% da banda em toda chamada, mantendo
o A75 no teto — vale o alvo mais forte).
Referências L1 diário, BT9 sem teto e oráculo
BT3. Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, c = 10 bps sobre
|trade|, formas GEOM, MIN25 e FIXO (média 30
dias, φ = −0,4/+0,4), 2.000 caminhos AR(1) de
90 dias por forma (σ = 3,5%/dia, histórico
prévio de 90 dias, fase inicial aleatorizada
0–60 dias, NAV inicial US$ 90.000). Trocas
medianas 3 e fração mediana de dias φ<0 de
50,0% nas três formas.

## Os números

- **No BT9, o A75B empata com o Q75B pagando
  menos giro.** Contra o Q75B: NAV mediano
  −US$ 132 a +US$ 121 (ganha 7 de 12 células),
  fração vencendo o L1 −0,75 a +0,60 ponto
  (ganha só 3 de 12), giro US$ 0,4–1,6 mil
  menor, mesmas 15 chamadas, desvio médio
  5,37–5,46% contra 5,33–5,42% e p90 imóvel em
  19,8% do NAV. Contra o A75 só-teto, o A75B
  compra fração vencendo nas 12 células
  (+0,45 a +2,85 pontos) e 1 chamada a menos
  pagando US$ 5,6–9,5 mil de giro, com NAV
  mediano ganhando em 10 de 12 células.
- **A50B compra confiabilidade e cobra NAV; A100B
  é a dose barata.** O BT9D20A50B vence o Q75B
  em fração vencendo em 10 de 12 células
  (−0,10 a +0,70 ponto) e desvio médio menor,
  mas perde NAV mediano nas 12 (−US$ 240 a
  −US$ 7) pagando US$ 1,1–2,2 mil a mais de
  giro. O A100B (alvo = banda inteira, 9% do
  NAV) compra +0,50 a +2,25 pontos de fração
  vencendo contra o A75 nas 12 células com só
  US$ 3,7–7,1 mil de giro — a dose adaptativa
  mais fraca já captura a maior parte do ganho
  de confiabilidade do reforço na banda.
- **A largura muda o significado do alvo.** No
  BT6 o alvo A75B é 4,5% do NAV e o resultado
  empata com o Q75B (NAV ganha 6 de 12, fração
  vencendo 6 de 12, giro US$ 0,8–2,1 mil
  maior). No BT15 o alvo A75B é 11,25% — fraco:
  economiza US$ 7,1–8,3 mil de giro contra o
  Q75B mas carrega desvio médio 0,32–0,39 ponto
  maior, 1 chamada a mais e fração vencendo
  ganhando só 5 de 12. E o BT15D20A100B é
  exatamente o A75 (zero chaves diferentes no
  CSV): alvo de 15% da banda larga = alvo do
  teto, a dose na banda nunca morde além dele.
  Alvo como fração da banda acopla a dose à
  largura; alvo absoluto (% do NAV) desacoplaria.

## Leitura

A forma da dose em toda chamada importa menos
que o tamanho dela no BT9: piso fixo e resíduo
adaptativo empatam em NAV, com o adaptativo
ligeiramente mais barato em giro e ligeiramente
pior em fração vencendo/desvio médio — a cauda
acima do cruzamento de 27% é rara demais nesta
grade para pagar. O candidato ganha uma forma
equivalente (BT9D20A75B ≈ Q75B), não um
substituto dominante; a escolha entre elas é
promessa declarada (resíduo pós-chamada ≤ 6,75%
do NAV é uma promessa mais legível que λ ≥
0,75) contra confiabilidade medida. Nada disto
decide a Fase 2; prepara a decisão junto da
T26, T36, T90–T122 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas (M4) — alvo absoluto em %
do NAV desacoplado da banda, alvo entre 75% e
100% da banda, piso entre 0,50 e 0,75 e c ≠ 10
bps fora da grade; vencedor de grade tem viés de
seleção e medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui é o empate
A75B≈Q75B no BT9 e o A100B idêntico ao A75 no
BT15, não o NAV mediano célula a célula); desvio
máximo medido só no fechamento diário
pós-decisão, pico intradia e pré-chamada
maiores; parte do ganho do reforço é dose de λ,
não economia de custo, e pode não sobreviver a
outra janela/largura de rampa; funding fora do
NAV; se a chamada diária já acontece por outro
motivo, o F marginal é ~zero e a dose mais forte
vence por construção; fronteira de liquidação
com delta derivado não medida além do desvio;
captura é razão de medianas contra oráculo sem
teto/piso; piso zero, liquidação C1 não modelada
além do zero do NAV.
