# Tese 64 — Erro de oráculo dentro da banda: 1% de preço vira 19% de NAV perto da fronteira

**Data:** 2026-12-13 · **Status:** tese para decisão, nada aplicado
ao contrato · **Simulação:**
`simulation/sim_t64_erro_oraculo_fronteira.py` →
`simulation/results_t64_erro_oraculo_fronteira.csv` (self-checks
OK) · **Cenário cruzado:** 77 em `simulation/simulate.py`

## A pergunta

O vault aceita o preço primário até 1% longe do secundário
(`MAX_DIVERGENCE_BPS = 100`, limite estrito: exatamente 1% passa) e
precifica mint, resgate e rebalanceamento pelo primário
(`_currentPrice` devolve sempre o primário). A T49 mediu o preço
**parado** (os dois feeds congelados); esta tese mede o erro
**dentro da banda aceita** — divergência legal, sem pausa — em
qualquer ponto do período. Como `NAV = NAV0·(2 − P/P0)`, o erro
relativo do NAV é o erro do preço multiplicado por `x/(2−x)`, com
`x = P/P0`. Quanto isso extrai, o que um rebalanceamento no print
errado cristaliza, e quão apertada a banda teria de ser?

## Modelo

NAV0 = US$ 90.000 em P0 = US$ 90.000, supply 900 DOWN. O
secundário é o preço verdadeiro; o primário está exatamente na
borda da banda (fator 1,01 para qualquer lado). Resgate f = 10% /
100% do supply, mint de US$ 9.000 de valor verdadeiro, taxa de
resgate 10 bps. Aritmética à mão, sem história real (M9).

## Números medidos

**A amplificação é a alavancagem disfarçada.** Erro de preço de 1%
vira erro de NAV de `x/(2−x)`:

| x = P/P0 | NAV verdadeiro | amplificação | erro de NAV |
|---|---:|---:|---:|
| 0,50 | US$ 135.000 | 0,33x | 0,33% |
| 1,00 | US$ 90.000 | 1,00x | 1,00% |
| 1,05 | US$ 85.500 | 1,11x | 1,11% |
| 1,15 | US$ 76.500 | 1,35x | 1,35% |
| 1,50 | US$ 45.000 | 3,00x | 3,00% |
| 1,75 | US$ 22.500 | 7,00x | 7,00% |
| 1,90 | US$ 9.000 | 19,00x | 19,00% |
| 1,99 | US$ 900 | 199,00x | 199,00% |

Em dólar o erro quase não cai (US$ 900 na âncora, US$ 1.791 em
x = 1,99): quem encolhe é o NAV que absorve o erro. A banda de 1%
só é "1% de erro" na âncora — ela foi calibrada para o preço, não
para o NAV, e o produto vende NAV.

**A extração do resgate é constante em dólar e crescente em
fração.** Com o primário subestimado, resgatar f = 10% paga valor
verdadeiro `f·NAV0·(2,02−x)` contra o justo `f·NAV0·(2−x)`: extra
de **US$ 180 em qualquer x** — 0,20% do NAV verdadeiro na âncora,
0,40% em x = 1,5, 2,00% em x = 1,9 e **20,00% em x = 1,99**. A
taxa de 10 bps sobre o payout em x = 1,5 é US$ 4,68: cobre 1/38
da extração. Resgate total em x = 1,99 paga US$ 2.700 de valor
verdadeiro contra um NAV verdadeiro de US$ 900 — os US$ 1.800 de
diferença saem do lastro/seguro ou o resgate reverte por saldo,
dependendo do adapter (M4). O lado do mint é menor porque o
circuit breaker fecha a porta: depósito só até x ≈ 1,15 (âncora do
breaker), onde um mint de US$ 9.000 com primário superestimado
lucra US$ 191,59 (US$ 164,99 na âncora), bruto de taxa.

**O rebalanceamento cristaliza o erro.** `_settle` grava o NAV
lido como `storedNavUsd` e reancora: rebalancear em x = 1,9 com
preço superestimado grava US$ 7.290 contra US$ 9.000 verdadeiros
(−19,00%, permanente — corrigir o oráculo depois não devolve); com
preço subestimado grava US$ 10.693,07 (+18,81%) e redimensiona o
short para 2x o NAV inflado. Erro de fluxo é transferência entre
detentores; erro de rebalanceamento é reescrita do NAV.

**Morte falsa e morte mascarada são a mesma banda.** Com primário
superestimado, o NAV lido zera a partir de x verdadeiro
**1,9802** (2/1,01), com NAV verdadeiro ainda de US$ 1.782,18:
mint reverte `NavZero`, resgate reverte `InsufficientOutput`
(nada queima por zero — conferido no contrato), e um
rebalanceamento nesse print grava `storedNavUsd = 0` e fecha o
short. O que o detentor recupera aí depende inteiramente do
adapter: no mock, `settlePnl` liquida no preço lido com teto no
saldo do vault (drena o lastro); numa venue real, o fechamento
marca no preço da venue e a equity verdadeira sobrevive, mas o
vault fica delta +1 (long BTC, sem hedge) até o próximo fluxo ou
rebalanceamento reabrir o short — e depósito segue bloqueado pelo
breaker até o owner reancorar. No sentido contrário, com x
verdadeiro = 2 (morte real, NAV zero) e primário subestimado, o
NAV lido é US$ 1.782,18 e o resgate total paga US$ 1.800 de valor
verdadeiro que não existe no NAV — sai do seguro/lastro residual.

**A condição que salva o desenho atual é o keeper.** Se o
rebalanceamento por desvio de 5% acontece, x fica ≲ 1,05 e a
amplificação ≲ 1,11x: a banda de 1% erra o NAV por ~1,1%, mesma
ordem da T49. A amplificação grande exige x longe da âncora, ou
seja, keeper atrasado/ausente (T35) ou salto rápido entre
checagens — exatamente o estresse em que o print também é menos
confiável. As duas falhas são correlacionadas, não independentes.

**Banda calibrada em NAV.** Para o erro de NAV ficar ≤ 1%, a
divergência aceita teria de ser `(2−x)/x` por cento: 0,333% em
x = 1,5, 0,143% em x = 1,75, 0,053% em x = 1,9, 0,005% em
x = 1,99 — ou seja, a banda atual é 3x/7x/19x/199x larga demais
para esse teto. Banda fixa não expressa o risco; banda função da
distância à fronteira expressa.

## Trade-offs

- **Banda escalada por x** (`divergência ≤ 100 bps·(2−x)/x`, ou
  teto de erro de NAV declarado): mantém fluxo perto da âncora,
  pausa cada vez mais cedo perto da fronteira — onde pausar o
  resgate também prende quem quer sair (T42/T49).
- **Preço conservador por operação** (resgate precifica pelo maior
  preço, mint pelo menor): protege quem fica sem pausar, mas o
  `_settle` usa um preço só para NAV, crédito e PnL — separar os
  preços por perna muda a contabilidade e pode criar arbitragem
  mint→resgate se mal feito.
- **Guarda de terminal** (settle que zera o NAV exige segundo print
  confirmatório após atraso, ou divergência < 10 bps): ataca só a
  morte falsa/mascarada, barata, mas não o erro de 19% em x = 1,9.
- **Mediana de 3 fontes** em vez de primário+checagem: o preço
  usado deixa de ser o extremo da banda; custo é uma terceira
  fonte confiável (M4) e a banda vira dispersão, não distância ao
  primário.
- **Não fazer nada e declarar**: a banda de 1% é "1% de preço,
  até 19% de NAV a 10% da fronteira" no whitepaper; honesto, mas
  o número que o detentor lê continua sendo o do preço.

## Recomendação (sem decidir)

Declarar o teto em erro de NAV, não de preço, e implementar a
banda escalada por x junto com a guarda de terminal (segundo
print para zerar o NAV) — as duas são locais ao `_currentPrice`/
`_settle` e não mudam invariante nenhum. Decidir junto com o
pacote §10, a Tese 4 (tolerância de divergência), a T34 (âncora),
a T35 (keeper) e a T49 (idade do print).

## Perguntas para o responsável pelo projeto

1. Teto declarado é erro de NAV (ex.: 1%) com banda escalada por
   x, ou banda fixa de preço assumida com a amplificação escrita?
2. Perto da fronteira (x > 1,5?), pausa fluxo, pausa só
   rebalanceamento, ou precifica conservador por operação?
3. Guarda de terminal: segundo print confirmatório para settle
   que zera o NAV — atraso de quanto, divergência máxima de
   quanto?
4. Terceira fonte e mediana valem o custo, ou primário+secundário
   com banda escalada basta?

## Ressalvas honestas

Secundário tomado como verdade (na prática os dois erram; a banda
limita a distância entre eles, não o erro absoluto — erro comum
aos dois é a T49); grades de x à mão sem história real (M9);
payout de resgate total acima do lastro depende do adapter real
(M4) — mock drena com teto no saldo, venue marca no preço dela;
funding fora; mint bruto de taxa; keeper pontual assumido só na
linha que o declara. Nada aqui muda os invariantes: lastro em
BTC, resgate em BTC, alvo −1x diário, taxa na faixa 0,05–0,10%,
pausa por divergência > 1% segue sendo o teto externo, sem deploy
e sem dinheiro real.
