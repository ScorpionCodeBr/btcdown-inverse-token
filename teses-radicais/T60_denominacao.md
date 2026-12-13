# Tese 60 — Denominação: a unidade de US$ 100 não fica em US$ 100

> Tese radical, 2026-12-13. Não é decisão tomada. Números de
> `simulation/sim_t60_denominacao.py` (stdlib only, self-checks
> passam) e `results_t60_denominacao.csv`; cenário 73 da
> simulação principal cruza os mesmos números. Caminhos de
> retorno diário constante do BTC são caminhos à mão, sem
> história real (M9). Arrasto de 0,18%/dia (liquidação taker
> diária, cenário 8), 0,30%/dia (pilha completa, cenário 19) e
> −1,55%/ano (pacote §10) vêm do repo; tick de US$ 0,01 é
> ilustrativo — nenhum tick de venue é cotado no repo. Funding
> fora salvo onde o arrasto o resume.

## A premissa questionada

O preço inicial de US$ 100 por DOWN é uma escolha arbitrária de
unidade, e nenhuma tese precifica para onde essa unidade deriva.
Um token −1x diário compõe: com o BTC subindo `g` ao dia, o preço
do DOWN escala por `(1−g)` ao dia (antes de custos). Alta secular
do BTC moe a unidade rumo a centavos; queda secular infla a
unidade rumo a milhares; e o arrasto de custos sozinho, com BTC
parado, também moe para baixo. On-chain a unidade é irrelevante
(18 decimais, mint/resgate fracionário). Nas bordas, não: tick
fixo, ticket mínimo, exibição e arredondamento de interfaces
pressupõem uma unidade sã. E corrigir depois é a parte difícil:
um ERC-20 não faz split/reverse-split dos saldos espalhados
(pools, mercados de empréstimo da T38, allowances) sem migração
para token novo ou token rebasing — e migração encalha quem não
se move, fabricando de propósito o fantasma da T59. As decisões
baratas são ex ante: o preço inicial, uma banda de
redenominação declarada, ou a cláusula explícita "nunca há
split; a unidade é o que for".

Modelo: DOWN inicial US$ 100, fator diário `(1−g)`, bruto de
funding/taxas salvo nas linhas de arrasto.

## Números

| Caso | Preço DOWN | Dias | Extra |
|---|---:|---:|---:|
| BTC +0,2%/dia × 365 dias | US$ 48,16 | 365 | BTC 2,07x |
| BTC +0,5%/dia × 365 dias | US$ 16,05 | 365 | BTC 6,17x |
| BTC +1,0%/dia × 365 dias | US$ 2,55 | 365 | BTC 37,78x |
| BTC +2,0%/dia × 365 dias | US$ 0,06 | 365 | BTC 1.377x |
| BTC +0,5%/dia até US$ 1 | US$ 1,00 | 918,7 | — |
| BTC +1,0%/dia até US$ 1 | US$ 1,00 | 458,2 | — |
| BTC +1,0%/dia até US$ 0,10 | US$ 0,10 | 687,3 | — |
| BTC +2,0%/dia até US$ 1 | US$ 1,00 | 227,9 | — |
| BTC −0,5%/dia × 365 dias | US$ 617,47 | 365 | BTC 0,16x |
| BTC −1,0%/dia × 365 dias | US$ 3.778,34 | 365 | BTC 0,03x |
| BTC −1,0%/dia até US$ 10.000 | US$ 10.000 | 462,8 | — |
| Arrasto 0,18%/dia × 365 (BTC parado) | US$ 51,81 | 365 | — |
| Arrasto 0,30%/dia × 365 (BTC parado) | US$ 33,40 | 365 | — |
| Arrasto 0,30%/dia até US$ 1 | US$ 1,00 | 1.532,8 | — |
| Pacote −1,55%/ano × 365 | US$ 98,45 | 365 | — |
| Tick US$ 0,01 a preço US$ 100 | — | — | 0,01% do preço |
| Tick US$ 0,01 a preço US$ 10 | — | — | 0,10% do preço |
| Tick US$ 0,01 a preço US$ 1 | — | — | 1,00% do preço |
| Tick US$ 0,01 a preço US$ 0,10 | — | — | 10,00% do preço |
| Início US$ 10, até US$ 1 a +1%/dia | US$ 1,00 | 229,1 | — |
| Início US$ 100, até US$ 1 a +1%/dia | US$ 1,00 | 458,2 | — |
| Início US$ 1.000, até US$ 1 a +1%/dia | US$ 1,00 | 687,3 | — |
| Reverse split 100:1 a US$ 1 | US$ 100,00 | — | supply ×0,01 |
| Split 100:1 a US$ 10.000 | US$ 100,00 | — | supply ×100 |

## Leitura

1. **A unidade deriva rápido nos dois sentidos.** Um ano de BTC
   a +0,5%/dia (BTC 6,17x) leva o DOWN de US$ 100 a US$ 16,05;
   a +1,0%/dia, a US$ 2,55 em um ano e a US$ 1 em 458 dias.
   No outro sentido, BTC a −1,0%/dia leva a unidade a
   US$ 3.778,34 em um ano e a US$ 10.000 em 463 dias. Nenhum
   dos dois extremos quebra a matemática do vault — NAV e
   resgate em BTC não dependem da unidade — mas os dois quebram
   pressupostos de borda: a US$ 0,10, um tick de US$ 0,01 é
   10,00% do preço (a banda de arbitragem da T40 não cabe num
   tick); a US$ 10.000, um ticket de US$ 10 é 0,001 DOWN, e
   qualquer mínimo de lote expresso em unidades vira barreira.
2. **O arrasto decide se a deriva é problema de anos ou de
   décadas.** Com BTC parado, a liquidação taker diária
   (0,18%/dia) corta a unidade a US$ 51,81 em um ano; a pilha
   completa (0,30%/dia), a US$ 33,40, chegando a US$ 1 em
   1.533 dias (~4,2 anos) sem o BTC se mover. Sob o pacote §10
   (−1,55%/ano), a unidade fica em US$ 98,45 após um ano — a
   denominação só vira questão sob regimes de custo que o
   pacote já rejeita, ou sob tendência secular do BTC. Ou seja:
   a T60 é em parte um teste de estresse do §10 disfarçado de
   cosmética.
3. **Corrigir depois custa uma migração; decidir antes custa
   papel.** Reverse split 100:1 a US$ 1 restaura US$ 100 com
   supply ×0,01, e split 100:1 a US$ 10.000 restaura US$ 100
   com supply ×100 — aritmeticamente grátis, operacionalmente
   uma migração de token (saldos em pools/colateral/allowances
   não se reescrevem; quem não migra vira fantasma da T59, e o
   token velho continua existindo como armadilha de liquidez).
   Token rebasing evitaria a migração e quebraria a
   composabilidade que a T38 precifica. Ex ante, cada 10x no
   preço inicial compra o mesmo tempo de deriva (a +1%/dia:
   início a US$ 10 chega a US$ 1 em 229 dias, a US$ 100 em
   458, a US$ 1.000 em 687 — 229 dias por década), ao custo de
   ticket fracionário maior no início. O ciclo novo já recomeça
   a US$ 100 após resgate total/NAV zero; o que falta é a regra
   para o vault vivo que nunca zera.

## Trade-off e recomendação (sem decidir)

A favor de declarar agora: a banda de denominação é uma
propriedade do token que interfaces, venues e holders vão
pressupor de qualquer jeito; declarar "nunca há split" é grátis
e honesto, e declarar um gatilho (ex.: fora de US$ 1–10.000,
redenominação por migração com janela longa) transforma um
evento caótico futuro num procedimento conhecido. Contra
qualquer gatilho: ele cria um poder novo de migração forçada
(superfície da T58), um prazo que pune o dormente (T59) e um
evento de liquidez dividida entre token velho e novo (T40).
Contra começar a US$ 1.000: ticket mínimo fracionário e
percepção de unidade cara sem ganho econômico — só compra
tempo logarítmico. Recomendação: declarar no pacote §10 a
política de denominação (nunca split vs banda com migração vs
preço inicial maior), junto com o destino do DOWN perdido da
T59 — as duas são a mesma pergunta sobre quem pode reescrever
saldos. Decidir junto com o pacote §10, a T38, a T40 e a T59.
Nenhuma mudança de contrato nesta rodada.
