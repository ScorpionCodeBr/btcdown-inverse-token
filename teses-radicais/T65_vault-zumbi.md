# Tese 65 — Vault zumbi: a saída em massa deixa quem fica pagando o custo fixo

**Data:** 2026-12-13 · **Status:** tese para decisão, nada aplicado
ao contrato · **Simulação:**
`simulation/sim_t65_vault_zumbi.py` →
`simulation/results_t65_vault_zumbi.csv` (self-checks OK) ·
**Cenário cruzado:** 78 em `simulation/simulate.py`

## A pergunta

Todo custo proporcional (position fee, funding, slippage) encolhe
quando detentores resgatam. O custo **fixo** por lote de liquidação
`F` (gás + mínimo do keeper, T53) não encolhe: se uma fração `f`
do supply resgata, quem fica herda o mesmo `F` sobre um NAV
reduzido a `(1−f)` do original. A taxa de resgate de 0,10% fica no
NAV e beneficia quem fica — mas quantas semanas de `F` ela
pré-financia? A partir de que saída a recompensa do keeper (grade
de 0,1% do NAV por lote, T35) para de cobrir `F` e ninguém aparece
para rebalancear? E que taxa de saída internalizaria um ano de
custo fixo de quem fica (swing pricing, T30)? A T53 mediu o custo
fixo em função do NAV; esta tese mede a **externalidade da saída**:
o resgate de um detentor piora o produto de todos os outros sem
pagar por isso.

## Modelo

NAV0 = US$ 90.000, lote semanal (pacote §10, 52 lotes/ano),
grades de `F` da T53 (US$ 0,50 / 5 / 50 por lote — ilustrativas,
sem fonte no repo; medir é M4), taxa de resgate de 10 bps retida
no NAV, recompensa do keeper de 0,1% do NAV por lote (grade da
T35), BTC parado para isolar o custo fixo. NAV restante após saída
`f`: `(1−f)·NAV0 + f·NAV0·0,001` (a taxa retida entra). Aritmética
à mão, sem história real (M9).

## Números medidos

**O drag multiplica por `1/(1−f)`.** A F = US$ 5/semana:

| saída f | NAV restante | drag fixo/ano | anos p/ zerar (BTC parado) |
|---|---:|---:|---:|
| 0 | US$ 90.000 | 0,2889% | 346,15 |
| 50% | US$ 45.045 | 0,5772% | 173,25 |
| 90% | US$ 9.081 | 2,8631% | 34,93 |
| 99% | US$ 989,10 | 26,2865% | 3,80 |
| 99,9% | US$ 179,91 | 144,5167% | 0,69 |

Quem fica depois de uma saída de 99% paga 26,29%/ano só de custo
fixo — 17x o custo proporcional inteiro do pacote §10
(−1,55%/ano) — e o vault zera em 3,80 anos mesmo com o BTC parado.
A F = US$ 50 (congestão/keeper pago), saída de 99% dá drag de
262,87%/ano e morte em 0,38 ano. O último de três detentores iguais
(f = 2/3 saiu) já paga 0,8649%/ano contra 0,2889% se ninguém
saísse: a externalidade começa na primeira saída grande, não só no
extremo.

**A taxa retida pré-financia semanas, não anos.** A taxa de 10 bps
retida vale US$ 45 (f = 50%), US$ 81 (90%), US$ 89,10 (99%) —
9,00 / 16,20 / 17,82 semanas de F = US$ 5. Ela é uma transferência
única contra um custo recorrente: cobre no máximo ~18 semanas,
porque a taxa máxima possível (f → 100%) é 0,10% do NAV0 = US$ 90.

**O keeper some antes do vault morrer.** A recompensa de 0,1% do
NAV por lote cobre `F` só enquanto o NAV restante ≥ 1000·F. Saída
máxima para a recompensa cobrir: f = 99,54% a F = US$ 0,50,
**94,54% a F = US$ 5** (NAV restante de US$ 5.000) e **44,49% a
F = US$ 50** (NAV de US$ 50.000). Ou seja, a F = US$ 50 basta
metade dos detentores sair para o lote semanal deixar de pagar o
próprio keeper — o vault zumbi não é só caro, é **não
rebalanceado**, e sem rebalanceamento o −1x deriva (T35) sobre um
NAV que ninguém defende.

**Internalizar custa ~29–58 bps, não 10.** A taxa de saída que
pré-financia um ano de F = US$ 5 para quem fica é de 57,78 bps
sobre o resgatado a f = 50%, 32,10 bps a f = 90% e 29,18 bps a
f = 99% — cerca de 3–6x o teto atual de 10 bps, e fora da faixa
0,05–0,10% do desenho. Internalizar via taxa quebra o teto;
internalizar via **encerramento ordenado** (wind-down) não: abaixo
de um NAV piso declarado, o vault encerra e resgata todos pro-rata
em vez de deixar os últimos num produto que sangra 26%/ano. O piso
onde o drag fixo iguala o custo proporcional do pacote
(1,55%/ano) é NAV de US$ 1.677,42 a F = US$ 0,50 (saída de 98,23%),
**US$ 16.774,19 a F = US$ 5 (saída de 81,44%)** e US$ 167.741,94 a
F = US$ 50 — acima do NAV0 do modelo, ou seja, a F = US$ 50 o
vault já nasce abaixo do piso (consistente com a T53: 2,8889%/ano
de fixo a NAV US$ 90 mil).

**A corrida é invertida em relação à T42.** Na T42 (impairment não
reconhecido), correr paga e ficar perde — corrida para sair
primeiro. Aqui, sair cedo também paga (evita o drag crescente) e
ficar por último é o pior lugar — mas sem impairment nenhum: é a
estrutura de custo fixo que cria o incentivo, mesmo com NAV
honesto. E há um contrapeso perverso: o resgate total varre as
taxas órfãs para o seguro, não para o último detentor, então nem o
prêmio de ser o último compensa o drag.

## Trade-offs

- **Wind-down declarado** (NAV piso → encerramento pro-rata com
  prazo): protege quem fica e mata o zumbi, mas força saída de quem
  queria ficar e cria um penhasco — saída que cruza o piso encerra
  o produto de todos, o que pode ser usado por um detentor grande
  para matar o vault (ou ameaçar).
- **Taxa de saída internalizante** (swing, T30): quem sai paga o
  custo que impõe, mas exige 29–58 bps — quebra o teto de 10 bps e
  a faixa prometida; só faz sentido como ajuste acima de limiar de
  fluxo, não como taxa base.
- **Recompensa do keeper com piso em dólar** (max(0,1% NAV, F)):
  mantém o lote vivo no zumbi, mas o piso é drag direto sobre um
  NAV pequeno — acelera a morte que tenta evitar; precisa de fonte
  (seguro?) e teto.
- **Frequência adaptativa** (NAV pequeno → lote mensal, T17):
  corta o drag por ~4,3x (52 → 12 lotes), mas muda a promessa de
  −1x semanal para mensal justamente para quem ficou.
- **Declarar sem mudar**: o zumbi é o comportamento atual — quem
  fica paga, keeper some a partir de f = 94,54% (F = US$ 5), e o
  encerramento acontece por inanição em 3,80 anos a f = 99%.

## O que decidir

1. NAV piso de wind-down declarado (função de F medido no M4) com
   encerramento pro-rata, ou o vault pode encolher até zero?
2. Quem cruza o piso pode encerrar o produto de todos — exige
   quórum/prazo de cura (novos mints revertem o wind-down)?
3. Taxa de saída internalizante acima de limiar de fluxo (29–58 bps
   nas grades) quebrando o teto de 10 bps só no evento, ou teto
   inegociável?
4. Keeper com piso em dólar pago pelo seguro abaixo do NAV piso, ou
   lote mensal adaptativo, ou nenhum dos dois?

Decidir junto com o pacote §10, a T30, a T35, a T42 e a T53.

## Ressalvas

Grades de `F` ilustrativas sem fonte (T53; medir é M4); recompensa
do keeper de 0,1% é grade da T35, não parâmetro do contrato; BTC
parado isola o custo fixo (com BTC andando, o NAV restante também
se move e o drag percentual oscila); saída única instantânea —
saídas sequenciais com mints no meio podem reverter o quadro;
funding e custos proporcionais fora (eles encolhem com o NAV, é o
ponto da tese); wind-down/piso/taxa internalizante são desenho
proposto, nada implementado.
