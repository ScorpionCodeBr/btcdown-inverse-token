# Tese 43 — Capacidade e teto de mint: o −1x sobrevive ao próprio sucesso?

**Fonte:** `simulation/sim_t43_capacidade.py` +
`simulation/results_t43_capacidade.csv` (self-checks passam; cenário 56
da simulação principal cruza os números). **Não é decisão tomada.**

## A premissa questionada

O custo de execução por token é constante em qualquer tamanho de
vault. Todas as teses anteriores precificam o pacote §10 (short 1x,
colateral USDC, lote semanal) a partir de um NAV de US$ 90.000:
settle maker 0,03%/semana (−1,55%/ano) e funding +5,6%/ano (taxa de
2026). Mas a liquidação semanal negocia o nocional inteiro do short
(1x o NAV) duas vezes — fecha e reabre, 104 trades do nocional
cheio por ano. Impacto de mercado cresce com o tamanho do trade; na
lei da raiz quadrada usual,

```
impacto_bps_por_trade = A · sqrt(trade / ADV)
```

com `A = 50` bps e `ADV = US$ 2 bi/dia` — **grades ilustrativas sem
fonte** (medir impacto e ADV da venue escolhida é o M4; sensibilidade
`A = 25/100` bps na tabela do CSV). O arrasto semanal de impacto é
2 trades × impacto sobre o NAV. A pergunta: a partir de que NAV o
impacto sozinho come o funding inteiro? E o que um teto de mint
protege — e custa?

## Variantes modeladas

Holder de referência de US$ 90.000, 52 semanas planas (BTC parado:
só carry = funding − settle − impacto), em vaults de US$ 90 mil a
US$ 900 mi. Políticas com demanda de US$ 90 mi: **SEM_TETO** (todos
pagam o impacto do tamanho final), **TETO_25M** e **TETO_10M** (mint
fecha no teto; quem está dentro paga o impacto do teto; a demanda
excedente fica fora — rejeitada ou em fila, desenho não modelado).
Linha de crash: semana de −50% com o impacto de liquidar o short
pós-crash (trade de 1,5x o NAV inicial) cobrado uma vez. Variante
**DELTA** (cf. T20): ajustar só o delta em vez de liquidar cheio —
trade de `|r|·NAV` com `|r| = 10%` típico (grade), arrasto
proporcional à fração negociada × impacto do trade menor.

## Números

| NAV do vault | impacto/trade | arrasto/ano | holder ano plano | holder crash −50% | ano plano DELTA |
|---|---:|---:|---:|---:|---:|
| US$ 90 mil | 0,34 bps | 0,35% | US$ 93.381,09 | US$ 134.988,91 | US$ 93.697,07 |
| US$ 900 mil | 1,06 bps | 1,10% | US$ 92.679,30 | US$ 134.964,93 | US$ 93.674,72 |
| US$ 9 mi | 3,35 bps | 3,43% | US$ 90.493,94 | US$ 134.889,09 | US$ 93.604,09 |
| US$ 25 mi | 5,59 bps | 5,65% | US$ 88.411,93 | US$ 134.815,14 | US$ 93.535,28 |
| US$ 90 mi | 10,61 bps | 10,45% | US$ 83.910,55 | US$ 134.649,26 | US$ 93.381,09 |
| US$ 900 mi | 33,54 bps | 29,53% | US$ 66.034,37 | US$ 133.890,86 | US$ 92.679,30 |

- **Breakeven:** o arrasto anual de impacto iguala o funding
  (+5,6%/ano) a **NAV ≈ US$ 24,5 mi** na grade central — US$ 98,1 mi
  com `A = 25`, US$ 6,1 mi com `A = 100` (o breakeven cai 4x quando
  `A` dobra: é a forma `sqrt`, não a grade). Acima dele, o ano plano
  do holder fica negativo mesmo com funding positivo: a US$ 90 mi o
  holder termina em US$ 83.910,55 (−6,8% num ano em que o BTC não se
  moveu); a US$ 900 mi, US$ 66.034,37.
- **Capacidade é sangria de carry, não evento de crash:** o impacto
  de liquidar pós-crash custa US$ 11,09 no vault de referência e
  US$ 1.109,14 no de US$ 900 mi sobre o ganho de US$ 45.000 — uma vez.
  O que mata é repetir o trade cheio 104 vezes por ano.
- **Teto protege quem está dentro e exclui quem chega:** com demanda
  de US$ 90 mi, TETO_25M devolve o holder a US$ 88.411,93 e deixa
  US$ 65 mi de demanda fora; TETO_10M, US$ 90.323,23 e US$ 80 mi
  fora. Sem teto, o crescimento é subsidiado pelos incumbentes: cada
  mint novo piora o carry de todos sem pagar por isso (externalidade
  que a taxa fixa de mint de 0,05–0,1% não precifica — cf. T30).
- **O desenho da liquidação decide a capacidade:** ajustar só o delta
  corta o arrasto por `r^1,5` ≈ 31,6x a `|r| = 10%` — o vault de
  US$ 90 mi com DELTA tem o mesmo ano plano do vault de US$ 90 mil
  com liquidação cheia (US$ 93.381,09), e até US$ 900 mi fica em
  US$ 92.679,30. Capacidade não é destino: é consequência de liquidar
  cheio toda semana (a pergunta que a T20 já levantou pelo custo
  maker, agora pelo impacto).

## Trade-off

A favor de teto/delta: sem um dos dois, o produto tem um tamanho
máximo implícito acima do qual a promessa de carry inverte — e o
holder descobre pelo NAV, não pelo prospecto. Teto de mint é
parâmetro simples, auditável, e cria escassez declarada em vez de
degradação silenciosa. Contra: teto rejeita crescimento (fila vira
mercado secundário com prêmio — o desconto da T40 com sinal trocado),
o nível certo depende de `A`/ADV não medidos, e teto fixo em dólar
envelhece (ADV da venue muda). Delta exige contabilidade de PnL não
realizado (Tese 1) e reabre a pergunta de quando realizar.

## Recomendação registrada (sem decidir)

Não prometer escala ilimitada: escrever no pacote §10 um teto de mint
como parâmetro (fixo ou como fração do ADV/OI medidos, revisto com o
M4) **ou** adotar ajuste só do delta antes de crescer — idealmente
medir `A`/ADV na venue escolhida e só então fixar o número. Decidir
junto com o pacote §10, a T20 e a T30.

## O que o responsável pelo projeto precisa decidir (Tese 43)

1. Teto de mint como parâmetro do desenho, ou crescimento livre com
   degradação de carry declarada?
2. Se teto: fixo em dólar ou fração do ADV/OI da venue (revisto com
   o M4)? Demanda excedente rejeitada ou em fila (prêmio secundário)?
3. Ajuste só do delta (T20/Tese 1) entra antes de qualquer escala,
   dado que corta o arrasto de impacto ~31,6x na grade?
4. Medir `A`/ADV reais da venue no M4 antes de fixar qualquer número
   (breakeven de US$ 6,1–98,1 mi conforme a grade)?

## Ressalvas honestas

Grades `A = 50` bps e `ADV = US$ 2 bi/dia` sem fonte (M4) — o nível
do breakeven é grade, a forma `sqrt(NAV)` e o fator `r^1,5` do delta
não são. Funding constante não cai com a participação do vault no
open interest: um short grande deprime o funding que recebe — segundo
canal de capacidade, não modelado (M8), que só piora o quadro. ADV
constante: no estresse a liquidez some justamente quando o trade é
maior. Impacto simétrico, sem recuperação de preço entre fechar e
reabrir, sem execução fatiada/TWAP (fatiar é a defesa óbvia e muda
`A` efetivo). `|r| = 10%` semanal típico é grade; semanas de crash
têm delta maior. Caminhos planos/único crash à mão, sem história
real (M9).
