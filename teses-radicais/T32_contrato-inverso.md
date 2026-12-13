# Tese 32 — Contrato inverso (margem em BTC): a fronteira de +50% é do desenho ou da moeda da margem?

**Data:** 2026-12-11 (rodada horária das 21:36 -03) · **Estado:** tese
preparada para decisão, nada adotado · **Simulação:**
`simulation/sim_t32_inverso.py` → `simulation/results_t32_inverso.csv`
(self-checks passam) · Cenário 45 da simulação principal cruza os
números.

## A premissa questionada

O C1 — liquidação a ~+50% por período com colateral wBTC e short
2x — vale porque nas venues candidatas a margem do short é fixa em
dólar: na GMX v2 shorts tomam colateral em stablecoin (wBTC postado
é convertido para USDC) e na Hyperliquid a margem também é USDC.
A perda de 2x o movimento zera uma margem que não valoriza com o
BTC. O pacote §10 contorna dobrando a fronteira para ~+100%, mas
ao preço de trocar o colateral para USDC: despeg (cenário 25,
−13% no NAV com o BTC parado), swap de resgate (cenário 26,
haircut de 0,0744 BTC no resgate de 7,4388 BTC a 100 bps) e a
perda da identidade "lastreado em BTC" que dá nome ao projeto. A
T20 registrou o contrato inverso como fora do modelo. A T32
pergunta: e se a margem for em BTC de verdade — perp inverso
(coin-margined), contratos denominados em dólar, liquidação em
BTC?

## A identidade que decide

Vault com 1 BTC de margem e short inverso de `C = 2·NAV0` dólares
em contratos a `P0`. O PnL do short em BTC é `C·(1/P − 1/P0)`, e a
equity em BTC é `1 + 2·P0·(1/P − 1/P0) = 2·P0/P − 1`. Em dólar:
`P·(2·P0/P − 1) = 2·P0 − P` — exatamente o NAV do modelo. Pela
metade: 3 BTC; +50%: 0,3333 BTC; +100%: zero (self-checks da
simulação). O resgate em BTC sai da própria margem, sem swap
USDC→wBTC. O payoff bruto é idêntico ao linear; o que muda é onde
a margem zera: a perda em BTC do short encolhe quando o preço sobe
(convexidade do `1/P`), então a equity em BTC só zera a +100%,
não a +50%. Com margem de manutenção `mm` sobre o nocional em BTC
(`C/P`), a liquidação vem quando `equity_BTC = mm·C/P`, ou seja
`P/P0 = 2·(1−mm)`: `mm = 1%` ilustrativo ⇒ fronteira de +98% (o
pacote com o mesmo `mm = 1%` liquidaria a +98,02% — manutenção
aperta os dois quase igual; a tabela modela o pacote bruto e o
inverso com e sem `mm` para mostrar o tamanho do efeito).

## Mecânica modelada

Semanal, NAV0 = US$ 90.000, 52 semanas, mesma convenção das
T20–T31. Cada semana é (retorno de fechamento, retorno de pico
intra-semana, funding, choque de colateral) — o pico existe porque
liquidação é intra-período, não no fechamento. Funding baseline
+5,6%/ano sobre o nocional (M2), salvo o caminho de funding
negativo. Liquidação terminal com NAV zero (convenção dos cenários
20–22).

- **LINEAR2** (desenho atual, margem USDC): nocional 2x, settle
  maker 0,06% do NAV/semana, funding `2·f`, fronteira pico ≥ +50%
  (otimista — manutenção puxa para baixo, C1). Rodado em época
  semanal para isolar a moeda da margem; o desenho original é
  diário, o que muda custo e fronteira por período, não a
  identidade.
- **INVERSO2** (margem BTC): nocional 2x em contratos dólar,
  settle 0,06%/semana e funding `2·f` — **mesmas grades do linear,
  ilustrativas**: taxa e funding de venue inversa não são cotação
  do repo, e o funding inverso é outro mercado (a taxa pode
  diferir da linear). O modelo isola fronteira e colateral; não
  promete carry. Fronteira pico ≥ +100%.
- **INVERSO_MM1**: igual, fronteira +98% (`mm = 1%` derivado acima;
  `mm` real depende de venue e tamanho).
- **PACOTE** (§10, USDC, short 1x): settle 0,03%/semana, funding
  `f`, fronteira +100% bruta (plano US$ 93.708,98, baseline
  conhecido). Só ele sofre o despeg do caminho L (×0,87 na semana
  1, cenário 25).

## Números verificados (NAV final, US$; 52 semanas)

| caminho | linear2 | inverso2 | inverso_mm1 | pacote |
|---|---:|---:|---:|---:|
| Plano | 97.567,75 | 97.567,75 | 97.567,75 | 93.708,98 |
| Volátil +10%/−9,09% sem | 60.644,04 | 60.644,04 | 60.644,04 | 58.200,46 |
| Crash −10%/sem ×13 | 335.975,27 | 335.975,27 | 335.975,27 | 323.097,62 |
| Rally +2%/sem | 34.202,14 | 34.202,14 | 34.202,14 | 32.812,03 |
| Emboscada +60% sem 1 | 0,00 | 39.152,99 | 39.152,99 | 37.544,09 |
| Emboscada +90% sem 1 | 0,00 | 9.945,61 | 9.945,61 | 9.461,65 |
| Emboscada +99% sem 1 | 0,00 | 1.183,40 | 0,00 | 1.036,92 |
| Emboscada +100% sem 1 | 0,00 | 0,00 | 0,00 | 0,00 |
| Spike +60% intra-sem 1, reverte | 0,00 | 97.567,75 | 97.567,75 | 93.708,98 |
| Spike +99% intra-sem 1, reverte | 0,00 | 97.567,75 | 0,00 | 93.708,98 |
| Plano, funding −20%/ano | 58.370,57 | 58.370,57 | 58.370,57 | 72.512,68 |
| Plano, despeg USDC −13% sem 1 | 97.567,75 | 97.567,75 | 97.567,75 | 81.526,81 |

Leituras:

- **Sem liquidação, linear e inverso são o mesmo número** (plano,
  volátil, crash, rally idênticos ao centavo nas mesmas grades): o
  formato do contrato não muda o payoff, muda a fronteira e a
  moeda da margem. Quem vende o inverso como "mais retorno" está
  vendendo a grade de funding, não o contrato.
- **A fronteira dobra sem trocar o colateral.** Emboscada de +60%
  numa semana: LINEAR2 zero, INVERSO2 US$ 39.152,99 (pacote
  US$ 37.544,09). Spike de +60% intra-semana que reverte inteiro:
  LINEAR2 zero mesmo com fechamento plano, INVERSO2 termina o ano
  como se nada tivesse acontecido (US$ 97.567,75). É o C1 resolvido
  pela moeda da margem, mantendo lastro e resgate em BTC — sem
  despeg (caminho L: pacote US$ 81.526,81, inverso intacto) e sem
  swap de resgate.
- **Manutenção morde só na borda.** A +99% (fechamento ou spike) o
  INVERSO_MM1 morre e o bruto vive com US$ 1.183,40; a +100% todos
  morrem, inclusive o pacote. A fronteira honesta do inverso é
  ~+98% com `mm = 1%`, não +100% — e a do pacote, com o mesmo
  `mm`, seria +98,02%: manutenção não é argumento entre eles.
- **O carry dobra nos dois sentidos — se a taxa for a mesma.**
  Plano a +5,6%: inverso US$ 97.567,75 vs pacote US$ 93.708,98
  (funding sobre 2x de nocional, settle também dobrado). Plano a
  −20%: inverso US$ 58.370,57 vs pacote US$ 72.512,68. Mas a taxa
  de funding do mercado inverso não é a da Hyperliquid linear:
  esse diferencial é grade assumida, não fato, e pode não existir
  (ou inverter) na venue real. O que o formato garante é
  fronteira e colateral; carry é cotação pendente.

## Trade-off

A favor: resolve o C1 sem abandonar a identidade do projeto —
lastro em BTC, resgate em BTC nativo (sem o haircut do cenário
26), sem penhasco de despeg (cenário 25), fronteira ~+98–100% por
época igual à do pacote, payoff −1x exato (não é a convexidade da
T15: aqui a convexidade está na margem, não no payoff em dólar).
Contra: perp inverso líquido hoje é sobretudo centralizado —
custódia e KYC, margem em BTC fora do vault numa conta da venue,
risco de ADL/socialização e de quebra da venue com a margem
dentro; on-chain, contrato inverso é escasso e nenhuma venue foi
cotada (taxa, funding, `mm`, tamanho de contrato, profundidade:
tudo grade ou desconhecido, M4). O índice/mark price da venue pode
divergir do oráculo do vault (base não modelada), e mint/resgate
com margem em venue centralizada não está desenhado — o vault
on-chain viraria uma casca sobre uma conta custodial, que é
exatamente a superfície que o desenho original evitava (mesma
objeção da T20 ao futuro datado, agora com a margem em BTC).

## Recomendação (sem decidir)

Não adotar sem venue cotada: a T32 prova o que o formato compra
(fronteira dobrada com colateral em BTC), não que exista onde
comprar. O valor imediato é corrigir a conversa do pacote §10: a
troca "fronteira +100% exige colateral USDC" é falsa em geral —
exige margem que valorize com o BTC ou nocional 1x; USDC é uma
das rotas, o inverso é outra, com o preço trocado de despeg/swap
para custódia de venue. Se o responsável pelo projeto quiser, o próximo passo é
cotar venue inversa real (taxa, funding histórico, `mm`,
profundidade, termos de custódia/ADL) antes de qualquer desenho —
e decidir contra o pacote §10 e a Tese 4, não isolada. Como fatia
(T27) ou contingência, o inverso também entra na conversa se a
venue existir.

## O que o responsável pelo projeto precisa decidir (Tese 32)

1. A identidade "lastreado em BTC" vale cotar venue inversa
   (provavelmente centralizada, margem custodial), ou o pacote
   USDC já resolveu o C1 a preço aceito e a T32 fica arquivada
   como correção de registro?
2. Custódia da margem em BTC numa venue (KYC, ADL, quebra) é
   superfície aceitável em alguma forma — série separada nomeada,
   fatia T27, contingência — ou inegociável como na T20?
3. Cotar funding/taxa/`mm`/profundidade reais antes de decidir, ou
   as grades ilustrativas bastam para arquivar?
4. Se um dia entrar: época semanal como o pacote (custo de settle
   manda) ou a fronteira maior reabre a época diária?

## Ressalvas

Nenhuma venue inversa cotada — taxa, funding, `mm`, contrato e
profundidade são grades/desconhecidos (M4); funding inverso é outro
mercado e a igualdade de taxa com o linear é hipótese do modelo,
não fato; perp inverso líquido sobretudo centralizado (custódia,
ADL) e escasso on-chain — a tese não afirma venue compatível;
índice/mark da venue vs oráculo do vault (base) não modelado;
funding constante por caminho (M8: no crash o funding tende a
virar contra o short, e aqui ele é dobrado); caminhos à mão sem
história real (M9 — frequência de picos intra-semana acima de
+50%/+98% não medida); LINEAR2 em época semanal isola a margem,
não reproduz o desenho diário original; pacote modelado sem `mm`
(fronteira bruta +100%; com `mm = 1%` seria +98,02%); mint/resgate
e reconciliação (Tese 4) com margem custodial não desenhados.
