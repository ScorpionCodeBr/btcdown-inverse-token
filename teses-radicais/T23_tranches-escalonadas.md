# Tese 23 — Tranches escalonadas: o lote semanal não precisa ser um bloco só

**Data:** 2026-12-11. **Estado:** tese radical nova, simulada
(`simulation/sim_t23_escalonado.py`, stdlib only, self-checks passam),
integrada ao material de decisão e à simulação principal (cenário 36)
na mesma rodada. **Não é decisão tomada** — é material para o responsável pelo projeto
decidir, junto com o pacote §10 (é uma variante dele, não um rival).

## A premissa questionada

O pacote §10 (USDC, short 1x, liquidação semanal maker) cobra o seu
preço de produto na Tese 12: mint/resgate em lote semanal, espera de
até T+7, porque o vault inteiro tem **uma única âncora semanal**.
A T23 pergunta se a âncora precisa ser única. Divida o vault em 7
tranches iguais, cada uma rebalanceando num dia diferente da semana:
cada tranche continua liquidando 1x por semana (o custo maker
proporcional total é o mesmo, 0,03% do NAV/semana) e recebendo
funding sobre o nocional 1x, mas o NAV agregado existe todo dia —
mint/resgate **diário** volta a ser possível sem liquidação diária.

O mecanismo econômico é composto parcial diário a custo semanal:
todo dia 1/7 do vault realiza PnL e reancora. Em tendência isso
compõe ganho (crash) ou corta a perda linear (rally) mais cedo que o
bloco semanal, sem pagar a liquidação diária cheia.

## As trilhas (USDC, passos diários, 364 dias, NAV0 = US$ 90.000)

- **SEMANAL** — 1 tranche, rebalanceia a cada 7 dias (pacote §10).
- **ESC-7** — 7 tranches iguais; a tranche *i* rebalanceia nos dias
  *i*+1, *i*+8, … (primeira semana com períodos de 1–7 dias).
- **DIÁRIO** — 1 tranche, rebalanceia todo dia (régua: mint diário
  com liquidação diária maker, 0,03%/dia).

Tranche entre rebalanceamentos: `NAV_i = A_i·(2 − P/P_âncora)` +
funding acumulado (`A_i · 5,6%/ano / 365` por dia, baseline 2026).
No rebalanceamento: custo maker 0,03% do NAV da tranche e nova
âncora. `P ≥ 2·P_âncora` no fechamento liquida a tranche (terminal,
sem ressurreição). Pesos derivam livremente, sem re-equalização.
`L_eff = Σ A_i·P/P_âncora_i / NAV` é a alavancagem que um entrante
compra de fato naquele dia.

## Os números

| caminho (364d) | semanal | esc-7 | diário |
|---|---:|---:|---:|
| Plano | 93.693,04 | 93.693,06 | 85.322,28 |
| Lateral +2%/−1,96% diário | 91.804,07 | 91.804,06 | 73.970,57 |
| Crash −3%/dia ×14 | 133.082,89 | **134.576,50** | 129.049,53 |
| Rally +3%/dia ×14 | 55.604,40 | **56.720,34** | 55.705,18 |
| Rally +10%/dia ×7 | 4.900,21 | **24.080,81** | 40.814,25 |
| Emboscada +60% dia 100 | 37.537,53 | 37.537,53 | 34.136,76 |
| Emboscada +100% dia 100 | 0 | 0 (7/7 tranches) | 0 |
| Queda −50% dia 100 | 140.489,31 | 140.489,33 | 127.976,87 |
| Ciclo semanal líquido zero | 93.693,04 | 93.388,14 | 53.401,01 |

Leitura:

- **Custo igual, composto melhor em tendência.** Plano e lateral
  diário empatam com o semanal ao centavo; crash rende
  +US$ 1.493,61 e rally +US$ 1.115,94 sobre o semanal, porque 1/7
  reancora por dia. O diário, que compõe tudo, perde do ESC-7 no
  crash (129.049,53) porque paga liquidação todo dia.
- **Rally rápido é onde o bloco semanal quase morre.** +10%/dia ×7
  (+94,9% na semana) deixa o semanal com US$ 4.900,21 (fronteira
  +100%/semana); o ESC-7 termina com US$ 24.080,81, sem liquidar
  nenhuma tranche — as reancoragens diárias parciais afastam a
  fronteira na prática. É proteção parecida com a da Tese 7, mas
  simétrica e sem regra de desalavancagem: vem da estrutura.
- **Salto instantâneo não perdoa.** +100% num dia zera as 7 tranches
  juntas (âncoras todas perto do preço pré-salto) e +60% empata com
  o semanal ao centavo. Escalonar protege contra alta *gradual*,
  não contra gap.
- **Transiente de bootstrap.** No ciclo semanal líquido zero o
  ESC-7 fica US$ 304,90 atrás: a primeira semana tem períodos de
  1–7 dias e trava parte do ciclo. É custo único — no ano 2 do
  mesmo caminho a razão de crescimento dos dois é idêntica
  (1,041), verificado rodando 728 dias.
- **Fase não diversifica.** Num ciclo de 10 dias líquido zero
  rotacionado em 10 fases, a amplitude do resultado final é
  US$ 7.117,16 no semanal e US$ 7.594,33 no ESC-7 — *maior*. A
  intuição "média de 7 fases" falha porque os pesos das tranches
  derivam e compõem; o escalonamento não remove a sorte do dia da
  âncora, só a redistribui.

## O preço que a tabela não mostra

- **O entrante não compra −1x puro.** `L_eff` desvia de 1 conforme
  as âncoras se dispersam: desvio máximo de 19,94% no crash e
  30,49% no rally (médias de 0,84% e 1,19%); após a emboscada de
  +60%, `L_eff` chega a ~4x o NAV (desvio de 299,39%) e volta a 1
  ao longo da semana, 1/7 por dia. Justo registrar: o semanal tem o
  mesmo desvio dentro da semana (máx. 32,28% no crash, 59,48% no
  rally, média parecida) — a diferença é que no semanal existe um
  dia conhecido em que `L_eff = 1` exato, e no ESC-7 nunca existe.
  Mint diário sobre NAV agregado vende exposição média, não −1x da
  entrada; isso precisa estar escrito no produto.
- **Custo fixo ×7.** A igualdade de custo vale para a taxa maker
  *proporcional*. Keeper, gás e qualquer custo fixo por liquidação
  são pagos 7x por semana. Se o custo fixo por liquidação for `g`,
  o ESC-7 paga `6g` a mais por semana que o semanal — contra um
  ganho medido de ~US$ 1.100–1.500 por episódio de tendência de
  14 dias sobre US$ 90.000. Em vault pequeno, `g` decide.
- **Contrato não desenhado.** Alocação do dinheiro novo entre
  tranches (pro-rata aos pesos correntes? só na tranche do dia?),
  resgate quando uma tranche liquidou, contabilidade de 7 âncoras
  e o que acontece com tranche morta (fica morta, diluindo o
  produto para sempre, ou é recapitalizada pelas outras?) — nada
  disso existe hoje. A simulação assume tranche morta terminal e
  pesos livres.

## Trade-off e recomendação (sem decidir)

O ESC-7 é a primeira tese que melhora o pacote §10 **por dentro**:
mesmo custo proporcional, mint/resgate diário em vez de espera T+7,
composto parcial que vence o bloco semanal em tendência e
sobrevivência muito maior a rally gradual rápido — sem mudar
lastro, venue nem promessa de −1x semanal por tranche. O que ele
cobra é complexidade de contrato, custo fixo de keeper ×7 e uma
promessa de entrada mais honesta e mais feia ("exposição média de
7 âncoras", `L_eff` ≠ 1 no dia da compra). Não protege contra gap
de +100% nem diversifica a fase do ciclo.

Recomendação registrada: **candidato a variante do pacote §10**,
decidir junto com ele — se o pacote for aceito, a pergunta vira
"bloco semanal ou ESC-7?", e a resposta depende de (a) quanto vale
mint diário para o produto, (b) custo fixo real por liquidação na
venue/chain escolhida e (c) aceitação do `L_eff` de entrada. Se o
pacote for recusado, a T23 arquiva junto, porque ela pressupõe
USDC + short 1x.

## O que o responsável pelo projeto precisa decidir (Tese 23)

1. **Mint/resgate diário** vale a complexidade das 7 tranches, ou a
   espera T+7 do lote semanal é aceitável como produto?
2. Aceita vender **exposição média** (`L_eff` desvia de 1 no dia da
   entrada; ~4x logo após um salto de +60%), desde que escrito?
3. **Tranche morta**: fica morta diluindo o produto, é
   recapitalizada pelas vivas, ou o fundo de seguro a reabre?
4. Medir o **custo fixo por liquidação** (keeper/gás) junto da
   escolha de venue — é ele, não a taxa maker, que pode matar o
   ESC-7 em vault pequeno?

## Ressalvas

Caminhos a mão, sem história real (M9); funding constante +5,6%/ano
(M8: em crash tende negativo, o que reduziria o ganho do crash nas
três trilhas); fronteira de liquidação otimista (fechamento diário,
sem margem de manutenção, taxas de liquidação nem intradia);
funding acumulado diariamente sobre a âncora (o pacote modela
semanal — o plano termina em US$ 93.693,04 contra US$ 93.708,98 do
modelo semanal, diferença de convenção, não de economia);
mint/resgate diário sobre o agregado não desenhado em contrato;
custo fixo de keeper/gás não precificado.
