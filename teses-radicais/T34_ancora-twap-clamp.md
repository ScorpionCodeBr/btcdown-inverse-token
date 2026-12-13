# Tese 34 — Preço de referência da âncora (spot vs TWAP/mediana/clamp): a âncora precisa ser um instante?

**Data:** 2026-12-11 (rodada horária das 23:36 -03) · **Estado:** tese
preparada para decisão, nada adotado · **Simulação:**
`simulation/sim_t34_ancora.py` → `simulation/results_t34_ancora.csv`
(self-checks passam) · Cenário 47 da simulação principal cruza os
números.

## A premissa questionada

No pacote §10 (colateral USDC, short 1x, lote semanal) o nocional do
short é fixado pelo preço de referência no instante do lote:
`q = E/A`. Todas as teses anteriores tratam `A` como o preço
verdadeiro. Se `A` desvia de `P0` — wick do feed na hora do lote,
hora ilíquida, manipulação do instante conhecido (primo do
front-running da T31, mas no oráculo, não no trade) — a alavancagem
efetiva da semana inteira vira `L = P0/A = 1/(1+e)`, com
`e = A/P0 − 1`: sub-hedge se `e > 0`, sobre-hedge e fronteira menor
(`+100%·(1+e)` em vez de `+100%`) se `e < 0`. O erro não custa nada
na hora; custa na semana seguinte, multiplicado pelo retorno. A
pausa por divergência Chainlink/Pyth >1% (invariante) não cobre o
caso em que os dois feeds wickam juntos ou o lote cai numa hora
ruim dos dois.

## Variantes modeladas

Janela de 24h terminando no lote; wick de 1h no instante do lote:

- **SPOT**: `A` = preço do instante (`e` = wick).
- **TWAP24**: média das 24h anteriores — wick diluído (`w/24`), mas
  em tendência a média atrasa (após semana de +10%, `e = −0,68%`,
  `L = 1,0068`).
- **MEDIANA24**: mediana das 24h — wick de 1h eliminado, atraso de
  ~12h.
- **CLAMP2**: spot limitado a ±2% em torno do TWAP24 — segue o spot
  em condição normal, corta só o desvio grande.

Mecânica: semanal, NAV0 = US$ 90.000, 52 semanas, funding +5,6%/ano
sobre o nocional efetivo `L·E`, settle maker 0,03%/semana (convenção
das T20–T33; `L = 1` reproduz o pacote, plano US$ 93.708,98).
Execução do short ao preço verdadeiro com quantidade errada; se a
venue também wickar e a execução for ao preço do wick, o sinal muda
(windfall/perda de execução, não erro de delta) — basis
oráculo/venue fora do modelo.

## Números

- **Sem wick, o clamp é grátis e o TWAP não**: plano, volátil, crash,
  rally e rally lento — CLAMP2 = SPOT ao centavo em todos (o desvio
  spot/TWAP normal fica dentro dos 2%). TWAP24/MEDIANA24 cobram
  atraso em tendência (crash US$ 320.433,30/US$ 320.436,62 vs spot
  US$ 323.097,62; rally lento US$ 32.766,38 vs US$ 32.812,03) e
  ganham no volátil (US$ 60.187,73 vs US$ 58.200,46) — o atraso
  sobre-hedgeia depois da alta e sub-hedgeia depois da queda, ou
  seja, é uma aposta de reversão à média embutida, não precisão.
- **Wick único**: +10% antes do crash custa ao spot
  US$ 323.097,62 → US$ 320.401,27; CLAMP2 fica em US$ 322.395,40,
  acima de TWAP/MEDIANA (US$ 320.311,25/US$ 320.436,62), porque não
  carrega o atraso nas semanas seguintes do crash. −10% antes do
  rally: spot US$ 44.311,05, clamp US$ 44.736,71 (melhor dos quatro).
  No plano, wick de +10% custa só US$ 9,17 (funding sobre nocional
  menor) — o erro de âncora só morde com movimento depois.
- **Wick extremo decide vida/morte — nos dois sentidos**: −30% antes
  de emboscada de +80% mata o spot (`L = 1,43`, fronteira +70%) e
  deixa TWAP/MEDIANA/CLAMP vivos (US$ 17.876,63/US$ 18.823,33/
  US$ 16.330,64 — o clamp permite `e ≈ −2,4%`, por isso fica atrás
  da mediana). +30% antes de +90% faz o spot o melhor
  (US$ 28.880,07 vs clamp US$ 12.130,40): wick para cima é
  desalavancagem acidental, proteção por sorte. Defesa de âncora
  não é ganho esperado — é remoção de variância de `L`.
- **Wick sistemático vira produto diferente**: +10% toda semana no
  volátil deixa o spot em US$ 61.696,06 (0,909x permanente, menos
  decaimento — família T21) acima do clamp (US$ 61.083,47); −10%
  toda semana derruba o spot a US$ 53.893,73 (1,111x) contra
  US$ 59.250,55 do clamp e US$ 60.187,49 da mediana. Hora de lote
  sistematicamente ruim é escolha de alavancagem disfarçada.

## Trade-off

A favor do clamp: custo zero nos caminhos normais modelados, corta
o erro de âncora grande sem o atraso permanente do TWAP/mediana, e
transforma um risco de cauda (fronteira +70% por um wick) em desvio
limitado a ~2%. Contra: exige feed TWAP24 confiável on-chain
(custo/complexidade de oráculo, superfície nova de manipulação da
janela — manipular 24h é mais caro que um instante, mas o clamp
também pode ser "puxado" arrastando o TWAP); o limiar de 2% é grade
a priori e conversa mal com a pausa de divergência de 1% já no
desenho (qual dispara primeiro?); e em BTC, mercado profundo com
feed já mediano entre venues, wick de ±10–30% no instante do lote é
grade de estresse, não medição — o erro real de âncora na hora
escolhida pode ser pequeno demais para importar.

## Recomendação registrada (sem decidir)

Não trocar a âncora por TWAP/mediana puros: cobram atraso em toda
tendência e embutem aposta de reversão. O CLAMP2 é o candidato —
seguro sem prêmio nos caminhos normais — mas só depois de medir o
erro real de âncora (distribuição de `e` spot-vs-TWAP24 na hora
candidata do lote, junto do M9) e de reconciliar com a pausa de
divergência de 1% da Tese 4. Se o `e` real ficar sempre <0,5%, a
tese arquiva por irrelevância medida, não por argumento.

## O que o responsável pelo projeto precisa decidir (Tese 34)

1. Medir o erro real de âncora na hora do lote (junto do M9) antes
   de desenhar defesa, ou o clamp entra por precaução?
2. Se entrar: limiar do clamp (2%?) reconciliado com a pausa de
   divergência de 1% — clamp substitui, complementa ou conflita?
3. Quem fornece o TWAP24 (feed existente, cálculo on-chain,
   keeper) e qual o custo/superfície de manipulação aceitável?
4. Hora do lote fixa conhecida (T31) + âncora spot é combinação
   aceitável, ou uma das duas precisa de defesa?

## Ressalvas

Wicks de ±10%/±30% são grades de estresse sem fonte; janela de 24h,
clamp de 2% e wick de 1h são a priori sem busca em grade; caminhos
à mão sem história real (M9 — a distribuição real de `e` decide);
execução ao preço verdadeiro (basis oráculo/venue fora do modelo);
morte só no fechamento semanal (pico intra-semana fora, fronteiras
otimistas C1); mint/resgate precificado durante o wick não modelado;
funding constante (M8); custo on-chain do TWAP não precificado.
