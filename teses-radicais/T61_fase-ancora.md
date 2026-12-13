# Tese 61 — Fase da âncora: onde cai a fronteira do "dia" decide o resultado

> Tese radical, 2026-12-13. Não é decisão tomada. Números de
> `simulation/sim_t61_fase_ancora.py` (stdlib only, self-checks
> passam) e `results_t61_fase_ancora.csv`; cenário 74 da
> simulação principal cruza os mesmos números. Caminhos à mão,
> sem história real (M9). Fase uniforme e "1 de N coortes
> cortada" são hipóteses ilustrativas, não medidas. Bruto de
> funding/taxas.

## A premissa questionada

O BTC negocia 24/7: não existe fechamento natural. O "dia" do
alvo −1x diário é uma escolha de relógio (ex.: 00:00 UTC), e
nenhuma tese precifica a **fase** dessa fronteira. A mesma ida e
volta do BTC dá resultados diferentes conforme a excursão e a
reversão caiam dentro de um dia-âncora ou atravessem a
fronteira — porque o fator diário do DOWN é `1 − r`, e partir o
caminho no extremo compõe dois fatores que não se cancelam.

Modelo: DOWN inicial US$ 100, fator diário `max(0, 1 − r)`
(NAV = 2·P0 − P).

## Números

| Caso | Preço DOWN |
|---|---:|
| Ida e volta dentro do dia (qualquer tamanho) | US$ 100,00 |
| Spike +20% e reversão, corte no topo | US$ 93,33 |
| Spike +33,3% e reversão, corte no topo | US$ 83,34 |
| Spike +50% e reversão, corte no topo | US$ 66,67 |
| Crash −20% e reversão, corte no fundo | US$ 90,00 |
| Crash −33,3% e reversão, corte no fundo | US$ 66,67 |
| Crash −50% e reversão, corte no fundo | US$ 0,00 |
| 10 spikes +50% cortados no topo | US$ 1,73 |
| 2 coortes defasadas, spike +50% / crash −50% | US$ 83,33 / US$ 50,00 |
| 4 coortes defasadas, spike +50% / crash −50% | US$ 91,67 / US$ 75,00 |
| 24 coortes defasadas, spike +50% / crash −50% | US$ 98,61 / US$ 95,83 |
| Fase uniforme, excursão 2h, spike/crash esperado | US$ 97,22 / US$ 91,67 |
| Fase uniforme, excursão 6h, spike/crash esperado | US$ 91,67 / US$ 75,00 |
| Fase uniforme, excursão 12h, spike/crash esperado | US$ 83,33 / US$ 50,00 |

## Leitura

1. **A fronteira pode zerar o token com o BTC de volta ao
   início.** Crash de −50% e reversão de +100% dentro do mesmo
   dia-âncora: DOWN parado em US$ 100. Com a fronteira no fundo,
   o segundo dia é um dia de +100% e o DOWN vai a US$ 0 — morte
   terminal causada pelo relógio, não pelo caminho líquido do
   BTC. O spike simétrico (+50%, reversão −33,3%) cortado no
   topo deixa US$ 66,67: o corte no fundo é sempre pior que o
   corte no topo do mesmo tamanho (a reversão de um crash é um
   retorno positivo maior que a excursão).
2. **Não é evento raro por construção, é loteria de fase.**
   Sob fase uniforme, uma excursão de 2h tem 8,33% de chance de
   conter a fronteira; o valor esperado do crash −50% já é
   US$ 91,67, e o de uma excursão de 12h é US$ 50,00. Quem
   escolhe a hora da âncora escolhe quais excursões históricas
   teriam matado o token — sem história real (M9), essa escolha
   hoje é cega.
3. **Defasar coortes dilui a fase, ao preço de fragmentar.**
   N sub-vaults/coortes em fases distintas (modelo estilizado:
   1 cortada, N−1 dentro do dia) levam o crash −50% de US$ 0
   para US$ 50,00 (N=2), US$ 75,00 (N=4) e US$ 95,83 (N=24).
   Contra: N lotes de keeper (custo fixo da T53 multiplicado),
   liquidez e NAV fragmentados (T40), e a promessa vira média
   de fases — nenhum holder tem mais o −1x de um dia definido.
   A T37 (coortes transitórias) e a T34 (âncora TWAP/clamp)
   atacam vizinhanças; nenhuma precifica a fase em si.
4. **A hora da âncora também é superfície de ataque e de
   justiça.** Fronteira conhecida e fixa concentra o
   front-running do rebalanceamento (T31) num instante
   previsível e faz mint/resgate logo antes/depois da fronteira
   comprarem exposições diferentes pelo mesmo NAV publicado.

## Trade-off

Declarar a fase (hora UTC fixa, justificativa, e o que acontece
se o keeper atrasar e deslocar a fronteira de fato — T35) custa
papel. Defasar coortes compra seguro de fase com custo fixo e
fragmentação. Não fazer nada mantém uma loteria silenciosa cujo
pior caso é terminal. A medição que falta é do M9: com série
horária real, quantas excursões históricas atravessariam cada
fase candidata, e qual fase minimiza o dano sem virar overfit.

## Recomendação registrada (sem decidir)

Declarar a política de fase no pacote §10: hora da âncora e
justificativa, regra para atraso do keeper (fronteira desloca ou
vale o preço da hora marcada?), e se há defasagem de coortes —
decidir junto com o pacote §10, a T31, a T34, a T35 e a T37, com
a medição de fases no M9 antes de fixar a hora.

## Perguntas para o responsável pelo projeto

1. Qual hora de âncora (UTC) e com qual critério — convenção de
   venue, liquidez, ou medição no M9?
2. Keeper atrasado: a fronteira desloca para a hora da execução
   ou ancora no preço da hora marcada (oráculo histórico)?
3. Coortes defasadas (2/4/24) valem o custo fixo e a
   fragmentação, ou fase única declarada basta?
4. A fase entra no backtest do M9 como variável reportada
   (resultado por fase), para a escolha não ser cega?
