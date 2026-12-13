# Tese 45 — Colateral misto: α em wBTC, (1−α) em USDC?

**Fonte:** `simulation/sim_t45_colateral_misto.py` +
`simulation/results_t45_colateral_misto.csv` (self-checks passam;
cenário 58 da simulação principal cruza os números). **Não é
decisão tomada.**

## A premissa questionada

O colateral precisa ser um ativo só? O desenho atual é α=1
(wBTC, short 2x, fronteira de liquidação ~+50%/período); o
pacote §10 é α=0 (USDC, short 1x, fronteira ~+100%, despeg do
USDC no cenário 25). São os dois extremos de um dial que nunca
foi quantificado no meio — o adendo de `DECISOES_TESES_1_4_7.md`
(cenários 25–26, item 3) registrou que "diversificar o colateral
(wBTC + USDC) seria tese nova". Esta é essa tese.

Modelo: NAV inicial US$ 90.000; colateral α BTC em wBTC +
(1−α)·US$ 90.000 em USDC; long de α, logo o short para net −1x
é `L = 1 + α`. O payoff bruto é **idêntico para todo α**
(identidade verificada no script):

```
NAV(P) = α·P + (1−α)·90.000 + (1+α)·(90.000 − P) = 180.000 − P
```

O α não muda a promessa −1x. Muda só: (a) a fronteira de
liquidação `1/L` (convenção do repo, cenários 20–22: margem em
dólar igual ao NAV, LIQ NAV = 0 na fronteira); (b) qual despeg
morde e quanto — USDC a US$ 0,87 (−13%, cenário 25) sobre a
fatia (1−α), desconto do wBTC de 10% (grade ilustrativa sem
fonte, M4) sobre a fatia α; (c) funding/taxas sobre o nocional
`L`; (d) swap de resgate e giro de reâncora.

## Números

| α (wBTC) | L | fronteira | crash −50% | alta +60% | alta +70% | despeg USDC | desconto wBTC | pior dos dois | ambos |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 (pacote §10) | 1,00 | +100,00% | US$ 135.000,00 | US$ 36.000,00 | US$ 27.000,00 | US$ 78.300,00 | US$ 90.000,00 | US$ 78.300,00 | US$ 78.300,00 |
| 0,25 | 1,25 | +80,00% | US$ 135.000,00 | US$ 36.000,00 | US$ 27.000,00 | US$ 81.225,00 | US$ 87.750,00 | US$ 81.225,00 | US$ 78.975,00 |
| 0,50 | 1,50 | +66,67% | US$ 135.000,00 | US$ 36.000,00 | US$ 0,00 | US$ 84.150,00 | US$ 85.500,00 | US$ 84.150,00 | US$ 79.650,00 |
| 0,5652 (minimax) | 1,57 | +63,89% | US$ 135.000,00 | US$ 36.000,00 | US$ 0,00 | US$ 84.913,04 | US$ 84.913,04 | US$ 84.913,04 | US$ 79.826,09 |
| 0,75 | 1,75 | +57,14% | US$ 135.000,00 | US$ 0,00 | US$ 0,00 | US$ 87.075,00 | US$ 83.250,00 | US$ 83.250,00 | US$ 80.325,00 |
| 1 (desenho atual) | 2,00 | +50,00% | US$ 135.000,00 | US$ 0,00 | US$ 0,00 | US$ 90.000,00 | US$ 81.000,00 | US$ 81.000,00 | US$ 81.000,00 |

- **O dial é contínuo e o payoff não se mexe:** crash −50% paga
  US$ 135.000,00 em todo α. O que o α compra é fronteira
  (α=0,5 sobrevive à alta de +60% com US$ 36.000,00, onde o
  desenho atual morre; α=0,25 sobrevive até +70% com
  US$ 27.000,00) ao preço de exposição ao despeg do USDC.
- **Minimax de despeg:** igualando as duas perdas,
  `α* = 13/23 = 0,5652`, o pior despeg isolado cai para
  US$ 84.913,04 (−5,65% do NAV), contra −13% (α=0) e −10%
  (α=1) — mas a fronteira desse α é só +63,89%, e ele morre na
  alta de +70% que α≤0,25 atravessa. Não há α que vença nos
  dois eixos: fronteira pede α baixo, minimax de despeg pede
  α≈0,57.
- **Diversificação não ajuda se os dois despegs vêm juntos:**
  com ambos, a perda interpola linearmente entre 13% e 10% e o
  melhor é α=1 (US$ 81.000,00). O ganho do misto é só contra o
  evento isolado — e a correlação real despeg-USDC ×
  desconto-wBTC em estresse é desconhecida (M4/M9).
- **Carry e giro escalam com α:** funding grade −10 bps/dia por
  7 dias custa US$ 630,00/semana a α=0, US$ 945,00 a α=0,5 e
  US$ 1.260,00 a α=1 (nocional `L`); settle maker semanal
  US$ 27,00/40,50/54,00. No resgate total pós-crash o swap é
  `(3−α)·US$ 45.000` (custo a 100 bps grade: US$ 1.350,00 a
  α=0, US$ 1.125,00 a α=0,5, US$ 900,00 a α=1), mas restaurar
  a fração α na reâncora exige comprar `α·US$ 90.000` em BTC
  (US$ 0 / 45.000,00 / 90.000,00) — o α alto troca swap de
  saída por giro de reâncora.

## Trade-off

A favor: transforma a decisão binária pacote-vs-atual num dial
com preço explícito em cada posição, sem tocar a promessa −1x;
α≈0,25–0,5 mantém lastro parcial em BTC e resgate parcialmente
em espécie, com fronteira de +67–80% em vez de +50%. Contra:
dois ativos de colateral são duas contabilidades, dois despegs
para vigiar e um giro de reâncora que o α=0 não tem; a
identidade "lastreado em BTC" vira fração (α do NAV), não
binária; e o minimax depende das grades 13%/10% — se o desconto
real do wBTC em estresse for 2%, o α* ótimo muda de lugar.

## Recomendação registrada (sem decidir)

Decidir o pacote §10 já como escolha de α (0, 0,25, 0,5 ou 1),
não como sim/não: se a fronteira é o risco que manda, α≤0,25;
se o despeg isolado manda, α≈0,57 sabendo que a fronteira cai
para +63,89%. Antes do número final, medir no M4 o desconto
wBTC/BTC em estresse e confirmar se o wBTC pode ser margem
cross na venue (se puder, a fronteira `1/L` muda — T32).
Decidir junto com o pacote §10 e a Tese 7 (desalavancagem é o
outro jeito de comprar fronteira, mudando a exposição; o α
compra fronteira sem mudar a exposição, mudando o colateral).

## O que o responsável pelo projeto precisa decidir (Tese 45)

1. O colateral é um dial α ou uma escolha binária (pacote §10
   α=0 vs desenho atual α=1)?
2. Se dial: α pela fronteira (≤0,25, sobrevive a +70%) ou pelo
   minimax de despeg (≈0,57, pior despeg −5,65% mas fronteira
   +63,89%)?
3. Lastro parcial em BTC (α do NAV) ainda sustenta a identidade
   "lastreado em BTC, resgate em BTC", ou a identidade exige
   α=1?
4. Medir desconto wBTC/BTC em estresse e margem cross do wBTC
   no M4 antes de fixar α, ou as grades bastam para arquivar?

## Ressalvas honestas

Desconto do wBTC de 10% é grade ilustrativa sem fonte (M4 —
nenhum desconto real medido; tBTC/cbBTC seriam outros α com
outros descontos e decimais). Despeg de 13% vem do cenário 25
(mínima de março de 2023), não é previsão. Correlação entre os
dois despegs desconhecida — o minimax vale para evento isolado.
Fronteira LIQ=0 é a convenção otimista do repo, sem margem de
manutenção; margem cross em wBTC mudaria a fronteira (T32/M4).
Funding constante grade (M8). Mint com depósito em BTC exige
vender (1−α) na entrada — custo além do tabelado não modelado.
Caminhos à mão sem história real (M9).
