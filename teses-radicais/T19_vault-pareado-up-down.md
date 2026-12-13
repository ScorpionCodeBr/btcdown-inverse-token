# Tese 19 — Vault pareado UP/DOWN: o short é interno, não há perp

**Data:** 2026-12-11. **Estado:** tese radical nova, simulada
(`simulation/sim_t19_pareado.py`, stdlib only, self-checks passam),
integrada ao material de decisão e à simulação principal (cenário 32)
na mesma rodada. **Não é decisão tomada** — é material para o responsável pelo projeto
decidir, contra o pacote §10.

## A premissa questionada

Todas as teses até aqui (perp GMX/Hyperliquid, empréstimo spot Tese 6,
puts T15, DLC T16) assumem que o outro lado do DOWN é um mercado
externo: alguém fora do vault paga o ganho da queda, e o vault paga
por isso em funding, prêmio, spread ou taxa de empréstimo — e herda
venue, ponte (M7), execução assíncrona (Tese 4), margem e liquidação
por keeper.

A T19 pergunta: **e se o outro lado for outro token do próprio
vault?** Um token UP deposita do lado long, o DOWN do lado short, e
o ganho de um é a perda do outro, por construção. Não há short
externo nenhum. O que some: funding, taxa de posição, borrow, margem
de manutenção, liquidação por keeper, ponte para a L1 da venue,
custódia de conta de margem, fallback maker→taker (M4). O que
aparece no lugar: **demanda pelo outro lado** — o vault só emite
DOWN na medida em que alguém quer UP, e essa demanda é o recurso
escasso do desenho, não a liquidez de uma venue.

## As duas variantes (mesmo payoff bruto do DOWN por época de 7 dias)

**T19-A — estável 1:1.** DOWN e UP depositam US$ 90.000 cada em
USDC. Por época, com âncora P0:

```
NAV_DOWN = NAV0 * (2 − P/P0), piso 0
NAV_UP   = 2*NAV0 − NAV_DOWN        (soma constante em dólar)
```

É exatamente o payoff do short 1x do pacote §10 (Tese 11), sem a
perp. Preço: o lastro deixa de ser BTC (quebra o invariante atual —
decisão explícita, não detalhe) e o resgate em BTC exige swap
USDC→wBTC (haircut do cenário 26).

**T19-B — BTC 1:2.** DOWN deposita 1 BTC, UP deposita 2 BTC (pool
de 3 BTC):

```
NAV_DOWN = 2*P0 − P                  (a fórmula atual do projeto)
NAV_UP   = 4*P − 2*P0                (token +2x: zera a −50% na época)
```

Resgate nativo em BTC dos dois lados, sem swap, lastro em BTC
preservado. O 1:2 não é escolha estética: com 1:1 em BTC o DOWN
não cabe no pool — a −50% ele pede US$ 135.000 de um pool de 2 BTC
que vale US$ 90.000 (verificado no script). 1:2 é o mínimo para o
DOWN ficar inteiro até −50% na época. O preço: exige **2 BTC de
demanda long alavancada (+2x, zera numa queda de −50% na semana)
para cada 1 BTC de DOWN**.

## Números medidos (época de 7 dias, NAV0 = US$ 90.000)

Três trilhas no mesmo caminho: **pareado** (payoff bruto, custo e
funding zero, assume re-pareamento total a cada época — ver abaixo),
**perp** (pacote semanal USDC: mesmo bruto menos maker 0,03% do NAV
por liquidação semanal, funding zero) e **perp+funding** (funding
correlacionado do cenário 31/M8: 1,53 + 300·r bps/dia sobre o
nocional 1x; inclinação ilustrativa, não calibrada).

| Caminho | Pareado | Perp | Perp+funding | Funding |
|---|---|---|---|---|
| Plano 28d | US$ 90.000,00 | US$ 89.892,05 | US$ 90.277,94 | +US$ 386,18 |
| Lateral ±5%, 28d | US$ 89.144,90 | US$ 89.037,97 | US$ 89.610,71 | +US$ 549,17 |
| Crash −10%/dia ×14 | US$ 208.402,23 | US$ 208.277,21 | US$ 201.541,00 | −US$ 5.574,33 |
| Rally +5%/dia ×14 | US$ 31.637,69 | US$ 31.618,71 | US$ 32.665,63 | +US$ 1.404,10 |
| Emboscada +50% dia 1, plano | US$ 45.000,00 | US$ 44.973,00 | US$ 46.428,20 | +US$ 1.456,06 |
| Queda −50% dia 1, plano | US$ 135.000,00 | US$ 134.919,01 | US$ 133.849,53 | −US$ 1.070,17 |
| +100% na época | US$ 0 | US$ 0 | US$ 0 | US$ 0 |
| −90% na época | US$ 171.000,00 | US$ 170.897,42 | US$ 168.818,05 | −US$ 2.080,66 |

Leituras honestas:

- **Contra o perp sem funding, o pareado vence sempre — por pouco:**
  a economia é só o maker semanal (−1,55%/ano). Em 28 dias planos,
  US$ 107,95. O pareado não é uma máquina de economizar taxa; o
  valor dele é remover superfícies (venue, ponte, margem, keeper),
  não o arrasto.
- **Contra o perp com funding, o pareado perde no plano e no rally**
  (abre mão do funding que o short recebe: +US$ 386 em 28 dias
  planos na fórmula M8) **e vence no crash** (não paga o funding
  negativo: +US$ 6.861,23 sobre o perp+funding no crash de 14 dias).
  O pareado é, em termos de carry, um short com funding travado em
  zero — hedge contra o regime de funding (M2/M8), pago com o
  funding positivo dos regimes bons.
- **A fronteira terminal não muda:** +100% na época zera o DOWN nas
  três trilhas. O que muda é o +50%: no pareado (e no 1x) ele custa
  −50% do NAV, sem liquidação; no short 2x atual ele é terminal
  (cenário 20). E o ganho por época tem teto de +100% (BTC → 0),
  igual ao 1x — o pareado não promete o 1/P impossível.
- **Ressalva do funding na emboscada:** a fórmula M8 extrapola
  linearmente para r = +50% (151,53 bps num dia). É sensibilidade
  ilustrativa, não previsão; calibrar é o M9.

## O problema que decide a tese: re-pareamento é pró-cíclico

A trilha "pareado" assume que a cada época o pool se re-pareia
inteiro. Depois de uma época, os pools estão desiguais — e
desiguais na direção errada:

| Movimento da época | Pool DOWN | Pool UP | DOWN re-pareável | UP novo necessário |
|---|---|---|---|---|
| −50% | US$ 135.000 | US$ 45.000 | **33,3%** | US$ 90.000 |
| −30% | US$ 117.000 | US$ 63.000 | 53,8% | US$ 54.000 |
| −10% | US$ 99.000 | US$ 81.000 | 81,8% | US$ 18.000 |
| +10% a +50% | ≤ US$ 81.000 | ≥ US$ 99.000 | 100% | US$ 0 |

Quando o DOWN ganha (BTC cai), o lado UP encolhe e só uma fração
do DOWN se re-pareia sem dinheiro UP novo — exatamente quando
comprar UP (+1x ou +2x) parece pior ideia. Quando o DOWN perde, o
re-pareamento é trivial. **A capacidade do produto encolhe no
crash, que é quando o DOWN mais vale.** As saídas são desenho em
aberto, nenhuma simulada: (a) o excesso de DOWN migra para a perp
(híbrido — o pareado vira camada de economia parcial, não
substituto); (b) fila de resgate/redução forçada do DOWN no fim da
época; (c) incentivo ao UP (o DOWN paga um prêmio de pareamento —
que é funding com outro nome, e aí a comparação vira quanto esse
prêmio custa vs o funding da perp).

O híbrido (a) tem aritmética simples: com demanda DOWN:UP de 2:1,
50% do DOWN pareia e o arrasto de execução misturado cai de
−1,55%/ano para ≈ −0,78%/ano (3:1 → 33,3% pareado, ≈ −1,03%/ano;
9:1 → 11,1%, ≈ −1,38%/ano; mistura linear declarada). Ou seja: o
pareado como **camada** economiza proporcionalmente à demanda UP
que existir, sem precisar vencê-la inteira — mas também não remove
a perp, a ponte nem o keeper enquanto houver resto não pareado.

## O que a T19 não resolve

- **Demanda UP não medida.** Nenhum número aqui prova que existe
  quem deposite no UP (+1x estável ou +2x em BTC) em tamanho
  comparável ao DOWN, nem a que prêmio. É a pergunta empírica da
  tese, análoga ao "não existe mercado de provedores" da T16 —
  com a diferença de que long alavancado de BTC é um produto que
  já existe em venues centralizadas, então a demanda não é
  hipotética em espécie, só em tamanho e preço neste formato.
- **Oráculo continua** (Tese 8): a liquidação da época precisa de
  preço confiável; manipulação do preço de fechamento vira o
  vetor principal, porque é o único preço que importa.
- **Saída no meio da época não modelada:** mercado secundário
  UP/DOWN, resgate antecipado com haircut ou trava até o fim da
  época (lote semanal da Tese 12) são decisões de produto.
- **M9 aplica:** caminhos construídos à mão, sem história real;
  frequência de épocas de −30%/−50% e o comportamento do
  re-pareamento em série real não foram medidos. O harness
  `backtest_m9.py` ganharia uma trilha pareada com re-pareamento
  limitado pela demanda assumida.
- **Regulatório/identidade:** UP+DOWN pareados são, em substância,
  um contrato de diferença bilateral tokenizado. Isso muda a
  conversa jurídica do produto (não analisada aqui) e, na variante
  A, quebra o invariante "lastro em BTC, resgate em BTC" — na B,
  preserva os dois ao custo de exigir o dobro de capital do outro
  lado.

## Recomendação (para decisão, não decisão)

Não adotar como substituto da perp: o re-pareamento pró-cíclico
faz a capacidade encolher no crash, e a economia pura é só
−1,55%/ano contra o pacote. **Vale como camada híbrida candidata**
(parear o que a demanda UP absorver, perp no resto) **e como
pergunta de produto**: o UP é um segundo produto (long +1x sem
venue, ou +2x em BTC) que pode atrair o outro lado do mercado que
o DOWN sozinho não atrai. Decidir junto com o pacote §10 — se o
pacote for recusado, a T19-B é a única tese até aqui que preserva
lastro e resgate em BTC sem venue nenhuma, e isso muda o peso dela.

## Perguntas para o responsável pelo projeto

1. O UP interessa como produto (long tokenizado sem venue), ou o
   projeto é só o DOWN e o outro lado é problema de infraestrutura?
2. Se interessa: variante A (estável 1:1, quebra lastro em BTC) ou
   B (BTC 1:2, UP +2x que zera a −50% na época)?
3. Híbrido (pareado + perp no excesso) ou pareado puro com fila de
   resgate quando falta UP?
4. O DOWN pagaria prêmio de pareamento ao UP (funding interno) se
   for o preço da demanda — e até quanto, contra o funding da perp?
5. Ordenar a trilha pareada no backtest M9 (re-pareamento limitado)
   junto com as trilhas existentes?
