# Tese 63 — Fatiamento da taxa: o resgate em fatias de 999 sats era grátis

**Data:** 2026-12-13 · **Status:** bug corrigido no contrato nesta
rodada (taxa com teto/ceil + teste); política de ticket mínimo segue
para decisão · **Simulação:** `simulation/sim_t63_fatiamento_taxa.py`
→ `simulation/results_t63_fatiamento_taxa.csv` (self-checks OK) ·
**Cenário cruzado:** 76 em `simulation/simulate.py`

## A pergunta

A taxa de mint é cobrada em DOWN (18 decimais) e a de resgate em
wBTC (8 decimais), as duas com divisão com piso:
`fee = gross * bps / 10_000`. A 10 bps (0,10%), qualquer resgate com
bruto abaixo de 1.000 sats pagava taxa **zero**. Fatiar um resgate
grande em pedaços de 999 sats apagava a taxa inteira. Quanto isso
economiza, quando compensa depois do gas, e o que a correção custa
ao menor detentor?

## Modelo

BTC a US$ 90.000 (1 sat = US$ 0,0009), taxas de 10 e 5 bps (faixa
0,05–0,10% do whitepaper), grades de gas por chamada extra
ilustrativas, nenhuma venue cotada. Aritmética à mão, sem história
real (M9).

## Números medidos

**A fatia grátis:** a 10 bps, a maior fatia sem taxa é 999 sats
(US$ 0,8991); a 5 bps, 1.999 sats (US$ 1,7991). O mint
não tem o problema: o depósito mínimo de 1 sat cunha 9×10¹² wei de
DOWN bruto a US$ 100, e fatiar um mint economiza menos de 1 wei de
DOWN por chamada extra — a assimetria é a casa decimal da moeda da
taxa, não a taxa.

**Fatiar 1 BTC de resgate** (taxa única: 100.000 sats = US$ 90):

| fatia | nº de chamadas | taxa total |
|---|---|---|
| única | 1 | US$ 90,00 |
| 1.999 sats | 50.026 | US$ 45,02 |
| 999 sats | 100.101 | US$ 0,00 |

**Quando compensa:** a economia por chamada extra é no máximo
1 sat (US$ 0,0009 a BTC US$ 90 mil) — esse é o teto teórico do
fatiamento, em qualquer taxa da faixa. O gas de equilíbrio é
US$ 0,000899 por chamada extra: a US$ 0,0001/chamada o fatiamento
custa US$ 10,01 e lucra US$ 79,99; a US$ 0,001/chamada já perde
(US$ 100,10 de gas contra US$ 90 de taxa). Ou seja: com gas de
transação comum não compensa, mas um contrato que faça muitas
chamadas internas numa transação só (multicall/bote) ou um lote
semanal que agregue resgates (pacote §10) pode empurrar o custo
marginal por chamada para baixo do teto — e aí a taxa vira opcional
para quem fatiar.

**Poeira:** cada resgate também deixa menos de 1 sat de poeira de
arredondamento no vault; 100 mil resgates deixam no máximo
US$ 90 (média uniforme ilustrativa: US$ 45) — mesma ordem da taxa
de um resgate de 1 BTC, a favor dos detentores restantes.

## A correção aplicada nesta rodada

Taxa com teto (ceil) nos dois lados, mint e resgate:
`fee = (gross * bps + 9_999) / 10_000`. Efeitos medidos: a fatia de
999 sats passa a pagar 1 sat (0,1001% efetivo); fatiar 1 BTC passa
a pagar 100.101 sats — **mais** que os 100.000 do resgate único, o
fatiamento vira penalidade; taxa zero continua zero
(9.999/10.000 = 0); o resgate mínimo sobe de 1 para 2 sats brutos
(1 de taxa + 1 de saída, US$ 0,0018). Um teste novo fixa a fatia de
999 sats pagando 998; o teste do resgate total foi ajustado em
1 sat (o bruto era 299.999.999 sats por poeira do preço por DOWN, e
o teto cobra 300.000). Suíte: 139 passed, 0 failed, 1 skipped.

Alternativas não aplicadas: taxa de resgate cobrada em DOWN (18
decimais, simétrica ao mint — muda a contabilidade do NAV e o
destino da taxa); ticket mínimo de resgate (exclui o pequeno
detentor para resolver um problema de arredondamento); manter o
piso e declarar a taxa como "até 0,10%, fatiável" (honesto, mas a
receita do fundo de seguro fica opcional para o maior resgatante,
justo quem mais deveria pagar).

## Trade-offs

- **Ceil (aplicado):** custo máximo de 1 sat por operação para o
  usuário honesto; fecha o fatiamento em qualquer custo de gas.
- **Taxa em DOWN:** granularidade de wei, mas a taxa deixa de entrar
  em BTC no vault e o varrimento de órfãos muda.
- **Ticket mínimo:** simples, mas exclui ticket pequeno (T43/T60).
- **Não corrigir:** a taxa prometida ao seguro é contornável por
  contrato fatiador se o custo marginal cair abaixo de 1 sat.

## Recomendação (sem decidir o resto)

Manter o ceil aplicado e declarar no pacote §10 que taxas arredondam
para cima, com o resgate mínimo de 2 sats brutos explícito. Decidir
junto com o pacote §10, a T30 (swing pricing), a T40 (desconto
secundário) e a T43 (capacidade/ticket).

## Perguntas para o responsável pelo projeto

1. Ceil mantido, ou prefere taxa de resgate em DOWN?
2. Ticket mínimo de resgate além dos 2 sats do ceil?
3. Lote semanal pode fatiar resgates agregados? Quem fica com a
   economia de arredondamento?
4. Poeira de arredondamento acumulada: seguro ou detentores?

## Ressalvas honestas

Grades de gas sem fonte de venue, custo marginal de chamada interna
não medido (medir no M4/M9), BTC a US$ 90 mil como escala (o teto de
1 sat por chamada vale em qualquer preço; o valor em dólar escala),
sem MEV (T31), caminhos à mão sem história real (M9). Nada aqui muda
os invariantes: lastro em BTC, resgate em BTC, alvo −1x diário, taxa
na faixa 0,05–0,10%, sem deploy e sem dinheiro real.
