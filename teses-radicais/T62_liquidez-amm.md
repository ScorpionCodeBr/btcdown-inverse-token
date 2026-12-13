# Tese 62 — Liquidez secundária: quem paga a saída no AMM, e quanto

**Data:** 2026-12-13 · **Status:** proposta para decisão, nada decidido ·
**Simulação:** `simulation/sim_t62_liquidez_amm.py` →
`simulation/results_t62_liquidez_amm.csv` (self-checks OK) ·
**Cenário cruzado:** 75 em `simulation/simulate.py`

## A pergunta

Mint/resgate ao NAV (taxa de 0,05–0,1%) é a saída primária, e a T40
precifica o desconto secundário — mas nenhuma tese precificava quem
fornece a liquidez secundária. Um pool AMM de produto constante
DOWN/USDC faz o LP vender DOWN sistematicamente quando ele valoriza
(BTC cai) e comprar quando ele desvaloriza (BTC sobe): o LP fica
short do movimento inverso que o produto promete. Quanto isso custa,
que tamanho de saída o pool aguenta antes de perder para o resgate, e
que volume de taxas o LP precisa para empatar?

## Modelo

Pool de 450 DOWN a US$ 100 + US$ 45.000 de USDC (US$ 90.000 no total,
mesma escala do exemplo de NAV). Produto constante, arbitragem mantém
o preço do pool no NAV. Perda impermanente (IL) contra segurar:
`2·√r/(1+r) − 1` para razão de preço `r`. Venda de `dx` DOWN:
desconto médio `dx/(x+dx)`. Taxas de pool 0,05/0,30/1,00% são grades
ilustrativas, nenhuma venue cotada. Caminhos à mão, sem história real
(M9).

## Números medidos

**IL do LP contra segurar** (pool de US$ 90.000):

| DOWN | contexto | IL | em US$ |
|---|---|---|---|
| US$ 150 | BTC −50% em 1 dia | −2,02% | −2.272,96 |
| US$ 50 | BTC +50% em 1 dia | −5,72% | −3.860,39 |
| US$ 200 | BTC −50% ×2 dias | −5,72% | −7.720,78 |
| US$ 91,23 | lateral volátil 10 dias (cenário 3) | −0,11% | −90,54 |
| US$ 10 | decaimento profundo (T60) | −42,50% | −21.039,50 |

O IL% é simétrico em `r` vs `1/r`, mas o dólar não: cair à metade
custa mais dólares que subir 1,5x rende de perda, porque o pool
acumula o ativo que desvaloriza. E o DOWN tem deriva secular para
baixo (arrasto, T60): se o preço não volta, o IL não se desfaz — a
US$ 10 o LP está majoritariamente em DOWN desvalorizado, com −42,50%
contra segurar.

**Que saída o pool aguenta** (desconto médio da venda vs taxa de
resgate de 0,10%):

| venda | desconto | custo |
|---|---|---|
| US$ 45 | 0,10% | US$ 0,04 |
| US$ 450 | 0,99% | US$ 4,46 |
| US$ 900 | 1,96% | US$ 17,65 |
| US$ 9.000 | 16,67% | US$ 1.500,00 |

Num pool do tamanho do NAV, só vendas de até ~US$ 45 batem o resgate.
Para uma saída de US$ 9.000 (10% do NAV) custar no máximo 0,10%, o
lado DOWN do pool precisaria de US$ 8.991.000 — **99,9x o NAV**. Ou
seja: o mercado secundário é conveniência para ticket pequeno e
saída instantânea (quando o resgate está em lote/pausado, T40/T58),
não substituto de profundidade do resgate.

**Volume para o LP empatar** (cobrir o IL de US$ 3.860,39 do dia
BTC +50% só com taxas do pool): a 0,05%, US$ 7.720.779 (85,79x o
pool); a 0,30%, US$ 1.286.797 (14,30x); a 1,00%, US$ 386.039 (4,29x).
Sem volume dessa ordem — ou incentivo externo — o LP racional não
vem, ou vem e sai no primeiro movimento grande.

**Liquidez do próprio protocolo (POL):** se o fundo de seguro (grade
de 5% do NAV = US$ 4.500) semear 5% do pool, o IL da fatia dele no
dia BTC +50% é −US$ 193,02, ou seja 4,29% do fundo queimados num dia
— o seguro pagando pela liquidez exatamente no dia em que ele pode
ser chamado (correlação errada, cf. T22/T46).

## Trade-offs

- **Não prometer mercado secundário:** resgate ao NAV é a saída;
  pool que surgir é de terceiros, sem incentivo. Custo: ticket
  pequeno paga lote/espera (T40) e não há preço contínuo público.
- **Incentivar LP externo:** emissões/recompensas pagam o IL
  medido acima; o custo é diluição ou caixa, e o LP incentivado sai
  quando o incentivo acaba.
- **POL com o seguro:** profundidade garantida, mas o fundo fica
  correlacionado com o evento segurado (−4,29% do fundo no dia
  +50% na grade acima) e vira vendedor forçado de DOWN no crash.
- **Pool concentrado / faixa estreita em torno do NAV:** menos
  capital por profundidade, mas IL amplificado dentro da faixa e
  liquidez some fora dela — justamente no movimento grande.

## Recomendação (sem decidir)

Declarar no pacote §10 que a saída prometida é o resgate ao NAV, que
mercado secundário não é prometido nem incentivado por padrão, e que
o fundo de seguro não semeia pool (POL) salvo decisão expressa com o
número de correlação na mesa. Se houver incentivo a LP, orçá-lo
contra o IL medido (volume de equilíbrio 4,29–85,79x o pool por
movimento de ±50%), não como custo zero. Decidir junto com o pacote
§10, a T40 (desconto secundário), a T43 (capacidade) e a T53 (custo
fixo).

## Perguntas para o responsável pelo projeto

1. O produto promete mercado secundário ou só resgate ao NAV?
2. Incentivo a LP externo entra no orçamento? Teto?
3. Fundo de seguro pode semear pool (POL) sabendo da correlação?
4. Faixa concentrada em torno do NAV ou produto constante simples,
   se houver pool oficial?

## Ressalvas honestas

Produto constante sem taxas no IL (taxas entram só no equilíbrio),
arbitragem instantânea ao NAV, pool do tamanho exato do NAV como
escala, grades de taxa sem fonte de venue, sem liquidez concentrada
modelada, sem MEV/sandwich (T31), caminhos à mão sem história real
(M9). Nada aqui muda os invariantes: lastro em BTC, resgate em BTC,
alvo −1x diário, sem deploy e sem dinheiro real.
