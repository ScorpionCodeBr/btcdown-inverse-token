# Tese 122 — Teto diferente de 20% nas larguras extremas

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t122_teto_extremos.py`
> (semente fixa 122), cenário 135 cruza os mesmos.

## A pergunta

A T121 varreu a largura com o mesmo teto D20 e
ressalvou teto ≠ 20% nas larguras extremas
(BT6D15, BT15D25) fora da grade. Teto apertado
resgata a banda larga — p90 menor sem pagar o
desvio médio dela — e teto folgado barateia a
estreita sem perder a promessa? O limiar
aritmético q > banda/teto vira 0,40/0,24/0,45/
1,00/0,60/0,72 nos pares medidos: no BT15D15 o
piso nunca morde fora do teto (banda = teto) e
no BT18D25 o Q75B mal morde.

## O desenho medido

Pares BT6D15, BT6D25, BT9D20 (âncora da
T120/T121), BT15D15, BT15D25 e BT18D25, cada um
em parcial (sem piso), A75 (resíduo adaptativo
só no teto) e Q75B (piso fixo em toda chamada).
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

- **O p90 segue o teto, não a largura.** Com
  A75, o p90 do desvio máximo fica em 14,9–15,0%
  do NAV nos pares D15, 19,8–19,9% no BT9D20 e
  23,7–24,8% nos pares D25 (parcial: 24,7–30,9%).
  Apertar o teto compra promessa p90 em qualquer
  largura; a pergunta é o preço nos outros eixos.
- **Teto apertado não resgata a banda larga.**
  O BT15D15A75 entrega p90 de 15,0% com 13
  chamadas (âncora BT9D20A75: 16), mas perde da
  âncora em NAV mediano nas 11 de 12 células
  (−US$ 616 a +US$ 36), em fração vencendo o L1
  em todas (−7,75 a −0,80 ponto) e carrega
  desvio médio maior (6,34–6,40% contra
  5,98–6,02%) — toda chamada dele é disparo de
  teto (13 de 13) e o resíduo A75 de 11,25% do
  NAV deixa o desvio alto entre chamadas. O
  Q75B melhora a fração vencendo contra o A75
  em 8 de 12 células pagando US$ 14,6–17,5 mil
  de giro, sem alcançar a âncora.
- **Teto folgado na banda larga só ganha NAV
  mediano a F̄ alto, pagando promessa.** O
  BT15D25A75 (9 chamadas) e o BT18D25A75 (8)
  vencem a âncora em NAV mediano a F̄ = 50 nas
  6 células cada (+US$ 293 a +US$ 818 e +US$ 87
  a +US$ 1.006) e perdem ou empatam a F̄ = 10,
  mas com p90 de 24,8%, desvio médio de
  7,94–8,10% e 8,75–8,86% e fração vencendo
  −8,65 a −2,70 e −10,90 a −3,30 pontos atrás
  da âncora. É a inversão com o F̄ da T121, mais
  funda: menos chamadas, promessa mais fraca.
- **Na banda estreita, teto folgado quase não
  muda nada — e teto apertado cobra.** O
  BT6D25A75 (21 chamadas, p90 23,8%, desvio
  médio 5,77–5,87%) fica perto da âncora em NAV
  mediano (ganha em 8 de 12 células) com fração
  vencendo +1,00 a +1,90 ponto a F̄ = 10 e
  −1,80 a −0,40 a F̄ = 50. O BT6D15A75 (24
  chamadas, p90 14,9%, desvio médio
  4,54–4,56%) compra a promessa mais forte e
  fração vencendo +3,40 a +5,35 pontos a
  F̄ = 10, mas perde NAV mediano da âncora a
  F̄ = 50 nas 6 células (−US$ 817 a −US$ 225).
  O Q75B vence o A75 em fração vencendo nos
  pares BT6D15/BT6D25/BT18D25 nas 12 células
  cada, pagando US$ 5,3–15,9 mil de giro.

## Leitura

Banda, teto e dose são três eixos que não se
substituem: o teto fixa a promessa p90, a
largura fixa chamadas/desvio médio e a dose
compra confiabilidade a preço de giro. Nenhum
par extremo domina o candidato BT9D20A75 (ou
Q75B, conforme a promessa, T120): BT15D15 só se
a promessa declarada for p90 ≤ 15% com poucas
chamadas, aceitando NAV e confiabilidade
menores; BT15D25/BT18D25 só com F̄ real alto e
promessa p90 de ~25% declarada; BT6D15 só com
F̄ baixo e promessa de confiabilidade. Nada
disto decide a Fase 2; prepara a decisão junto
da T26, T36, T90–T121 e do pacote §10 — e
reforça que o M4 (cotar o F real do keeper) e a
promessa declarada escolhem o par, não a grade.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos/pisos são grade, não estimativa nem
cotação de keeper/gas (M4) — teto fora de
{15%; 20%; 25%}, resíduo adaptativo também na
banda, piso entre 0,50 e 0,75 e c ≠ 10 bps fora
da grade; vencedor de grade tem viés de seleção
e medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui é o p90 seguindo
o teto e o BT15D15 perdendo nos outros eixos,
não o NAV mediano célula a célula); desvio
máximo medido só no fechamento diário
pós-decisão, pico intradia e pré-chamada
maiores; parte do ganho da banda larga é dose
de λ, não economia de custo, e pode não
sobreviver a outra janela/largura de rampa;
funding fora do NAV; se a chamada diária já
acontece por outro motivo, o F marginal é ~zero
e a banda estreita com teto apertado vence por
construção; fronteira de liquidação com delta
derivado não medida além do desvio; captura é
razão de medianas contra oráculo sem teto/piso;
piso zero, liquidação C1 não modelada além do
zero do NAV.
