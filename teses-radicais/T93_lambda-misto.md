# Tese 93 — λ assimétrico sob retornos mistos: o drama evapora, sobra o giro

Data: 2026-12-13. Números de
`simulation/sim_t93_lambda_misto.py` (self-checks OK,
semente fixa 93), cenário 106 cruza os mesmos números.
Nada aplicado ao contrato. Sem deploy, sem dinheiro real.

## A pergunta

A T92 mediu a catraca e o gatilho de beta em caminhos à
mão de retornos limpos e deixou duas ressalvas: com
retornos mistos o gatilho deixa de ser limpo, e nenhum
limiar foi varrido. Esta rodada roda as mesmas regras
sobre 2.000 caminhos sintéticos de 90 dias por regime
(lognormal diário): neutro (μ 0, σ 3,5%/dia), alta
(μ +0,3%/dia), queda (μ −0,3%/dia) e vol alta
(μ 0, σ 7%/dia). Regras: λ=1, λ=0,5, catraca e gatilho
de beta com limiares 1,10 / 1,25 / 1,50.

## Os números

- **No NAV, quase nada.** As medianas de 90 dias diferem
  por menos de ~1,3% entre regras em todos os regimes.
  Neutro: λ=1 US$ 85.302,57, λ=0,5 US$ 85.304,41,
  catraca US$ 85.310,79. Alta: US$ 65.025,83 /
  US$ 64.827,81 / US$ 65.216,41. Queda: US$ 111.723,99 /
  US$ 111.717,44 / US$ 111.251,50. Vol alta:
  US$ 72.767,49 / US$ 72.400,99 / US$ 73.737,46 — a maior
  distância, +1,33% da catraca sobre o λ=1. O desconto
  de decay de −24,06% → −9,10% do lateral perfeito
  (T91) não sobrevive como ganho de mediana quando os
  retornos misturam: ele era propriedade do caminho,
  não da regra.
- **A catraca é aposta de regime, não melhoria.** Vence
  o λ=1 em 63,40% dos caminhos no neutro, 79,10% no de
  alta e 68,75% no de vol alta, mas só 41,85% no de
  queda — vende a composição do crash, exatamente como
  a T92 já dizia, agora com frequência medida. Quem
  compra a catraca está vendendo o cenário em que o
  DOWN mais deveria pagar.
- **O gatilho 1,25 quase nunca dispara.** Sob retornos
  mistos ele aciona em 0,42% dos dias no neutro (0,61%
  na alta, 6,41% na vol alta) e fica colado no λ=0,5 —
  a "proteção quase grátis" da T92 era artefato do
  caminho limpo de +10%/dia. O limiar 1,10 dispara em
  8,45% dos dias no neutro (19,08% na vol alta) e fica
  entre a catraca e o λ=0,5 em mediana e em frequência
  de vitória (57,40% neutro, 67,10% vol alta). O limiar
  1,50 é o λ=0,5 com outro nome (1 disparo em 180.000
  dias no neutro).
- **O que sobra é giro — e ele é pequeno em maker.**
  λ=0,5 gira 57,16% do cheio no neutro e a catraca
  74,63%; em grade maker de 1,5 bps/lado isso economiza
  US$ 28,24 e US$ 16,73 por 90 dias sobre US$ 90.000
  (0,03% e 0,02% do NAV inicial; ~3x em taker). O
  benefício mensurável do λ parcial é custo de
  execução, e na grade maker ele é de segunda ordem.

## Leitura

Sob retornos mistos, λ<1 não é melhoria de produto: é
troca de payoff com efeito de mediana pequeno, sinal
dependente de regime e um desconto de giro modesto. Se
alguma variante usar λ parcial, a justificativa honesta
é custo de execução (e sobrevivência às fronteiras da
T91/T92), não NAV maior — e o material teria que
declarar que a catraca perde justamente no regime de
queda. O gatilho de beta, se existir, pede limiar perto
de 1,10 para disparar sob mistura, não 1,25. Nada disto
decide a Fase 2; prepara a decisão junto da T26, T36,
T90, T91, T92 e do pacote §10.

## Ressalvas

Caminhos sintéticos lognormais iid com semente fixa,
sem série real (M9): sem cauda gorda, agrupamento de
volatilidade, gap de fim de semana nem autocorrelação —
regimes reais podem favorecer ou punir cada regra de
forma diferente, e μ/σ são grade, não estimativa.
Medianas e frequências de 2.000 caminhos têm erro de
amostragem; diferenças abaixo de ~0,5% não devem ser
lidas como ranking fino. NAV bruto de funding e custos
internos, salvo a linha de giro/custo em grade maker
(nenhuma venue cotada, M4); piso zero do desenho base;
liquidação do short (fronteira C1) não modelada além
do zero do NAV bruto — nenhum caminho zerou nestes
regimes, o que diz mais sobre a grade do que sobre o
risco real de gap.
