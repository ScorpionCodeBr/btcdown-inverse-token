# Tese 26 — Rebalanceamento por banda de preço: o relógio precisa ser o calendário?

**Data:** 2026-12-11 (rodada horária das 15:36 -03) · **Estado:** tese
preparada para decisão, nada adotado · **Simulação:**
`simulation/sim_t26_banda.py` → `simulation/results_t26_banda.csv`
(self-checks passam) · Cenário 39 da simulação principal cruza os números.

## A premissa questionada

O pacote §10 reancora por calendário: a cada 7 dias, aconteça o que
acontecer com o preço. A T23 escalonou esse calendário (7 tranches) e
a T18 trocou o gatilho por sinal direcional (momentum de 7 dias). A
T26 troca o relógio pelo preço, sem direção: a época termina quando o
BTC se moveu ±banda desde a âncora. Em mercado calmo, menos
liquidações e menos custo maker; em mercado violento, reancora antes
de a alavancagem efetiva derivar longe de 1 — e antes de uma tendência
intrasemana encostar na fronteira de liquidação (+100% na época, no
pacote 1x).

## Mecânica modelada

Pacote §10 (USDC, short 1x, maker 0,03%/liquidação, funding 5,6%/ano
pro-rata aos dias da época sobre o NAV da âncora), NAV0 = US$ 90.000,
364 dias, checagem da banda no fechamento diário. Variantes:
**PACOTE** (calendário 7d), **BANDA-5** e **BANDA-10** (banda com teto
de idade de 7d), **BANDA-10-ST** (banda 10% sem teto), **BANDA-25**
(banda larga com teto, só disjuntor) e **DIÁRIO** (régua). Época com
r ≥ +100% liquida; gap salta a banda sem disparar nada — banda checada
no fechamento não é stop.

## Números verificados (US$; épocas entre parênteses)

| caminho | pacote | banda-5 | banda-10 | b10 s/ teto | banda-25 | diário |
|---|---:|---:|---:|---:|---:|---:|
| Plano 364d | 93.708,98 (52) | 93.708,98 | 93.708,98 | 95.013,00 (1) | 93.708,98 | 85.336,80 |
| Osc. volátil ±3%/dia | 89.549,43 | 89.549,43 | 89.549,43 | 95.013,00 (1) | 89.549,43 | 62.074,97 |
| Osc. larga ±7%/dia | 73.799,63 | 15.996,94 (364) | 73.799,63 | 95.013,00 (1) | 73.799,63 | 15.996,94 |
| Osc. extrema ±12%/dia | 47.654,81 | 745,64 (364) | 745,64 (364) | 745,64 | 47.654,81 | 745,64 |
| Crash −2%/dia ×14 | 120.024,20 | 122.310,39 (55) | 120.867,80 (53) | 122.289,86 (3) | 120.024,20 | 112.595,34 |
| Rally +2%/dia ×14 | 67.939,81 | 69.795,96 (55) | 69.015,48 (53) | 70.278,36 (3) | 67.939,81 | 64.316,22 |
| Rally rápido +10%/dia ×7 | 4.901,34 | 44.745,47 (58) | 44.745,47 (58) | 45.357,07 (8) | 37.745,54 (54) | 40.821,21 |
| Queda lenta −0,3%/dia | 273.189,70 | 273.189,70 | 273.189,70 | 253.429,06 (11) | 273.189,70 | 253.865,23 |
| Emboscada +60% dia 1 | 37.544,09 | 37.481,00 (53) | 37.481,00 | 38.002,88 (2) | 37.481,00 | 34.142,60 |
| Emboscada +100% dia 1 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 |
| Crash em degraus −10%/sem | 323.097,62 | 323.027,82 (53) | 323.027,82 | 326.544,77 (14) | 323.097,62 | 294.552,21 |

## Leitura honesta

1. **Banda estreita é aposta de regime, e perde feio.** Reancorar no
   meio da oscilação é o decay em estado puro (+10%/−9,09% reancorado
   = 0,9818; sem reancorar = 1,0). A banda dispara exatamente nos
   movimentos grandes sem saber se são tendência ou oscilação: com
   oscilação diária de ±7%, a BANDA-5 dispara todo dia e entrega
   US$ 15.996,94 contra US$ 73.799,63 do pacote; com ±12%, até a
   BANDA-10 vira diária e entrega US$ 745,64 contra US$ 47.654,81.
   A largura "certa" depende da amplitude do regime, que é o que não
   se sabe antes (M9).
2. **Banda larga com teto é disjuntor, e aí ela é quase grátis.** A
   BANDA-25 é idêntica ao pacote em 11 dos 14 caminhos, perde só o
   settle extra na emboscada de +60% (US$ 37.481,00 vs 37.544,09) e
   salva o rally rápido intrasemana: +10%/dia ×7 leva a época semanal
   a +94,9% (quase a fronteira, L_eff ≈ 38 no fechamento) e o pacote
   a US$ 4.901,34; a BANDA-25 reancora 2 vezes e entrega
   US$ 37.745,54. É a mesma proteção que a T23 compra com 7 tranches
   (US$ 24.080,81 no caminho dela), sem custo fixo de keeper ×7 — mas
   também sem mint/resgate diário.
3. **Sem teto de idade, a banda vira a T17 extrema.** BANDA-10-ST no
   plano/oscilação nunca dispara: 1 época no ano, US$ 95.013,00 —
   "vence" porque não reancorar é o que elimina decay e custo. O
   preço é época sem prazo (fila de mint/resgate indefinida, L_eff de
   entrada derivando dentro da banda) e perder a composição da
   tendência lenta (queda −0,3%/dia: US$ 253.429,06 vs 273.189,70).
4. **Gap não perdoa, igual à T23.** +100% no dia 1 zera todas as
   variantes; a banda é checada no fechamento. Banda intradia exigiria
   keeper vigiando preço (custo/latência/fallback M4 não modelados) —
   aí ela vira prima da desalavancagem da Tese 7, não do calendário.

## Trade-offs e implicações para a Fase 2

- A favor (só a versão larga): protege o pior caso do lote semanal —
  tendência intrasemana até a fronteira — sem mudar custo, promessa
  nem cadência nos regimes normais; regra simples de contrato (âncora
  + banda + teto), combinável com a T23 (banda por tranche) ou
  substituta parcial dela.
- Contra: banda estreita é destrutiva e a fronteira entre "estreita"
  e "larga" é empírica (frequência real de oscilações diárias de
  ±12%/±25% é pergunta do M9, não deste modelo); disparo no
  fechamento pode executar no pior preço do dia seguinte (slippage
  não modelado); banda simétrica dispara também na queda — a versão
  só-para-cima (protege fronteira, não compõe crash) não foi separada
  nestes caminhos porque o teto de 7d disparava antes.

## Perguntas de decisão

1. Pacote §10 puro, com BANDA-25 como disjuntor, ou com tranches
   escalonadas (T23) — ou banda + tranches?
2. Se banda: largura (25%?) e simétrica ou só para cima?
3. Checagem no fechamento diário basta, ou keeper intradia (custo M4)?
4. Medir no M9 a frequência histórica de disparos de cada largura
   antes de decidir?

## Ressalvas

Caminhos à mão, sem história real (M9 — a frequência de oscilação
acima de cada banda é exatamente o que falta); funding constante
(M8); fronteira otimista e checagem só no fechamento (intradia
invisível); bandas 5/10/25% a priori, sem busca em grade; custo fixo
de keeper/gás por disparo não precificado; mint/resgate no meio da
época não desenhado; ajuste de delta (T20) mudaria o custo de todos
os disparos.
