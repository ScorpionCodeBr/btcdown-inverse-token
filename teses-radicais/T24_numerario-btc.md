# Tese 24 — O numerário: "−1x" medido em dólar ou em BTC?

**Data:** 2026-12-11. **Estado:** tese radical nova, simulada
(`simulation/sim_t24_numerario.py`, stdlib only, self-checks passam),
integrada ao material de decisão e à simulação principal (cenário 37)
na mesma rodada. **Não é decisão tomada** — é material para o responsável pelo projeto
decidir, junto com o pacote §10. Muda a invariante do alvo (−1x), logo
nada aqui é adotável sem ele.

## A premissa questionada

O alvo −1x do DOWN é definido em dólar: o NAV em dólar cai 1% quando
o BTC sobe 1% no período. Mas o depósito e o resgate são em BTC.
Medido no numerário de quem deposita, o produto atual **não é −1x: é
aproximadamente −2x perto da âncora**. Numa semana de −10% do BTC, o
pacote §10 devolve fator de resgate (1−r)/(1+r) = 1,2222 (+22,22% em
BTC); numa semana de +10%, 0,8182 (−18,18% em BTC). Quem deposita
1 BTC pensando "se cair 10%, ganho 10% em BTC" ganha 22% — e perde
18% no caminho inverso. A promessa em dólar e a experiência em BTC
são produtos diferentes com o mesmo nome.

A T24 ancora em BTC: resgate semanal exatamente −1x em BTC,
`resgate = resgate0 · (2 − P/P0)`, zerando a +100% na semana e com
teto de 2x o resgate por semana quando P → 0.

## A aritmética que decide

O NAV em dólar dessa promessa é `P · resgate0 · (2 − P/P0)`: fator
semanal em dólar (1+r)(1−r) = **1 − r²**. Em dólar ela nunca ganha
numa semana — −50% e +50% dão o mesmo NAV (US$ 67.500 sobre
US$ 90.000; resgate 1,5 e 0,5 BTC). Não é um token inverso em dólar;
é um acumulador linear de BTC. E o hedge muda de natureza: o delta na
âncora é zero, fica long conforme o BTC cai e short conforme sobe —
payoff côncavo (gamma curto), que posição estática nenhuma replica.

## As trilhas (semanal, 52 semanas, NAV0 = US$ 90.000, resgate 1 BTC)

- **PACOTE** — §10: fator USD (1−r), maker 0,03% sobre o bruto,
  funding 5,6%/ano/52 sobre o nocional; r ≥ +100% zera.
- **ALVO** — âncora em BTC exata, sem custo (teto teórico).
- **HEDGE** — tentativa de replicar o ALVO com delta diário via perp
  (maker 0,015% por ajuste, funding assinado sobre delta·P),
  reancorando toda semana. Retorno semanal em 7 passos diários
  iguais, exceto emboscada/queda (salto de 1 dia) e os caminhos L/M
  (oscilação intra-semana e salto duplo, explícitos).

## Os números

| caminho (52 sem) | pacote US$ | pacote BTC | alvo US$ | alvo BTC | hedge US$ | hedge BTC |
|---|---:|---:|---:|---:|---:|---:|
| Plano | 93.708,98 | 1,0412 | 90.000,00 | 1,0000 | 90.000,00 | 1,0000 |
| Lateral +5%/−4,76% | 82.788,53 | 0,9199 | 79.495,82 | 0,8833 | 80.867,66 | 0,8985 |
| Volátil +10%/−9,09% | 58.200,46 | 0,6467 | 55.853,49 | 0,6206 | 59.750,22 | 0,6639 |
| Crash −10%/sem ×13 | **323.097,62** | **14,1234** | 78.976,89 | 3,4523 | 80.351,43 | 3,5124 |
| Rally +5%/sem ×13 | 48.140,19 | 0,2837 | 87.118,48 | 0,5133 | 87.561,30 | 0,5160 |
| Emboscada +60% sem. 1 | 37.544,09 | 0,2607 | 57.600,00 | 0,4000 | 90.133,15 | 0,6259 |
| Emboscada +100% sem. 1 | 0 | 0 | 0 | 0 | 90.277,40 | 0,5015 |
| Queda −50% sem. 1 | **140.513,05** | **3,1225** | 67.500,00 | 1,5000 | 89.951,83 | 1,9989 |
| Rally +2%/sem ×52 | 32.812,03 | 0,1302 | 88.146,97 | 0,3497 | 88.467,13 | 0,3510 |
| Queda −2%/sem ×52 | **262.128,12** | **8,3275** | 88.146,97 | 2,8003 | 88.298,48 | 2,8051 |
| Lateral largo +20%/−16,67% | 15.632,87 | 0,1737 | 14.969,20 | 0,1663 | 19.408,74 | 0,2157 |
| Oscilação intra-semana, semana plana | 93.708,98 | 1,0412 | 90.000,00 | 1,0000 | 194.736,90 | 2,1637 |
| Salto duplo +60%+60% sem. 1 | 0 | 0 | 0 | 0 | 0 | 0 |

Leitura:

- **Em BTC, o pacote é o produto forte; o alvo é o produto exato.**
  No crash o pacote devolve 14,12 BTC contra 3,45 do alvo; na queda
  lenta de −2%/semana, 8,33 contra 2,80. O "−2x em BTC" implícito do
  pacote compõe. O alvo só vence onde o pacote sangra em dólar:
  rally (0,5133 vs 0,2837 BTC) e emboscada (0,4000 vs 0,2607) —
  porque em dólar ele quase não perde (1−r²).
- **Simetria que denuncia o produto:** rally +2%/semana e queda
  −2%/semana deixam o alvo com o mesmo NAV em dólar (US$ 88.146,97).
  Quem compra inverso em dólar não reconhece esse produto; quem
  acumula BTC reconhece (2,8003 vs 0,3497 BTC).
- **O hedge não replica — super-replica.** O erro discreto por passo
  é −0,5·V″·(dP)² > 0 para payoff côncavo: o hedge vence o alvo na
  oscilação (semana plana com ±5% diário: 2,1637 BTC — caminho
  construído, não evidência de mercado), no salto (delta inicial
  zero: +100% deixa US$ 90.277,40, resgate 0,5015 BTC, em vez de
  zero) e na queda (−50%: 1,9989 vs 1,5000 BTC). É um negócio de
  gamma comprado disfarçado de replicação; o excedente é do vault ou
  do holder, e a promessa escrita não é a entregue.
- **O preço do hedge é a continuação.** Depois de re-hedgear short
  em −1,2 BTC no topo do +60%, um segundo salto de +60% na mesma
  semana zera o caixa (caminho M: as três trilhas zeram, o hedge por
  margem, não por promessa). O delta short cresce sem teto com o
  preço; margem de manutenção e liquidação intra-semana não estão
  modeladas — o HEDGE é otimista exatamente no regime que o mata.

## Trade-off

A T24 não propõe trocar o alvo; ela expõe que **a invariante "−1x"
está subespecificada** enquanto o numerário não for nomeado, e que o
produto atual já fez a escolha (dólar) com consequência grande em BTC
(−2x aproximado, 14,12 BTC no crash). Âncora em BTC seria outro
produto — acumulador linear, NAV em dólar que nunca sobe na semana,
hedge de gamma curto — competindo com a T15 (puts) pelo mesmo payoff
côncavo, não com o pacote. O valor imediato é de **rotulagem honesta**:
o whitepaper/README deveriam dizer −1x em dólar ≈ −2x em BTC perto
da âncora, com o exemplo ±10% → +22,22%/−18,18% em BTC, qualquer que
seja a decisão sobre a série em BTC.

## Recomendação: não trocar o alvo — nomear o numerário

Manter o −1x em dólar como produto principal; registrar a âncora em
BTC como série separada candidata ("DOWN-BTC", acumulador) só se
houver demanda nomeada, decidida contra a T15 e junto com o pacote
§10. Independentemente disso, a frase de rotulagem acima entra na
documentação quando o responsável pelo projeto aprovar a redação (não aplicada nesta
rodada: mexe na promessa pública do produto).

## O que o responsável pelo projeto precisa decidir (Tese 24)

1. O produto é **−1x em dólar** (atual, ≈−2x em BTC) — confirma e
   rotula assim, ou a promessa que ele quer vender é em BTC?
2. Série separada **DOWN-BTC** (acumulador linear) interessa, ou
   arquiva com a T17/T21 como variantes de promessa?
3. Se interessa: payoff côncavo via **puts (T15)** ou via delta
   hedge com excedente/margem desenhados — quem fica com o
   super-replicado e quem paga o salto duplo?
4. Aprova a **frase de rotulagem** no whitepaper/README já, sem
   esperar a decisão da série?

## Ressalvas

Caminhos a mão, sem história real (M9); funding constante (M8 — no
crash tende negativo e atinge pacote e hedge de formas diferentes);
fronteira de liquidação otimista (fechamento semanal/diário, sem
manutenção/taxas/intradia); ALVO sem custo é teto, não produto —
quem vende o payoff côncavo cobra o gamma e esse preço não está
modelado; HEDGE assume maker diário sem fallback (M4) e margem
infinita para o delta; caminho L é oscilação determinística
construída — o ganho de gamma nele mede a fórmula do erro discreto,
não retorno esperado.
