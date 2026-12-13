# Tese 44 — ADL: a venue fecha o short lucrativo à força no crash?

**Fonte:** `simulation/sim_t44_adl.py` +
`simulation/results_t44_adl.csv` (self-checks passam; cenário 57
da simulação principal cruza os números). **Não é decisão tomada.**

## A premissa questionada

O short do pacote §10 (1x, colateral USDC, lote semanal) sobrevive
à semana inteira e realiza o payoff −1x. Numa perp, quando os
longs são liquidados em cascata e o fundo de seguro da venue não
cobre o déficit, a venue pode fechar à força posições lucrativas
do outro lado — auto-deleveraging (ADL), tipicamente as mais
lucrativas/alavancadas primeiro. No crash, o vault é exatamente o
short lucrativo: o ADL trunca o payoff justamente no evento que o
DOWN promete pagar. Citado de passagem na T28/T32, nunca
quantificado no pacote. Difere da T42 (impairment: ativo que vale
menos) e da T27 (venue que morre): aqui a venue está viva e
solvente — ela só desliga o hedge no meio da queda.

Modelo: NAV inicial US$ 90.000, short de 1 BTC a US$ 90.000, uma
semana. Sem ADL, `NAV = 90.000 + (90.000 − Pf)`. ADL fecha a
fração `f` a `Pa` (lucro travado nessa fração) e o resto segue
até `Pf`:

```
NAV = 90.000 + f·(90.000 − Pa) + (1−f)·(90.000 − Pf)
perda vs sem ADL = f·(Pa − Pf)   (se Pf < Pa)
```

`f`, `Pa` e o haircut são **grades ilustrativas sem fonte**: regra
de fila de ADL, tamanho do fundo de seguro e histórico de ADL da
venue escolhida são M4. A tese entrega a forma e o parâmetro que
falta medir — não uma probabilidade.

## Variantes modeladas

**SEM_ADL** (régua, payoff prometido), **ADL_SEM_REHEDGE** (o
encolhimento do nocional só é percebido no lote semanal — status
quo), **ADL_REHEDGE** (keeper detecta e reabre a fração fechada a
`Pa`, taxa maker 0,015% sobre o nocional reaberto — grade),
**DUAS_VENUES** (short dividido, T27; ADL só numa venue, fração
efetiva `f/2`, sem rehedge) e **HAIRCUT20** (em vez de fechar, a
venue socializa 20% do lucro final do short — grade).

## Números

| caso | sem ADL | ADL s/rehedge | ADL c/rehedge | 2 venues | haircut 20% |
|---|---:|---:|---:|---:|---:|
| crash −50%, ADL 50% a −30% | US$ 135.000,00 | US$ 126.000,00 | US$ 134.995,27 | US$ 130.500,00 | US$ 126.000,00 |
| crash −50%, ADL 25% a −30% | US$ 135.000,00 | US$ 130.500,00 | US$ 134.997,64 | US$ 132.750,00 | US$ 126.000,00 |
| crash −50%, ADL 100% a −10% (cedo) | US$ 135.000,00 | US$ 99.000,00 | US$ 134.987,85 | US$ 117.000,00 | US$ 126.000,00 |
| crash −75%, ADL 50% a −30% | US$ 157.500,00 | US$ 137.250,00 | US$ 157.495,27 | US$ 147.375,00 | US$ 144.000,00 |
| crash −50% e rebote a 90k, ADL 50% a −30% | US$ 90.000,00 | US$ 103.500,00 | US$ 89.995,27 | US$ 96.750,00 | US$ 90.000,00 |
| wick −10% e volta a 90k, ADL 50% a −10% | US$ 90.000,00 | US$ 94.500,00 | US$ 89.993,93 | US$ 92.250,00 | US$ 90.000,00 |

- **O momento domina a fração:** fechar 100% cedo (a −10%) num
  crash de −50% deixa US$ 99.000,00 — +10% em vez dos +50%
  prometidos, perda de US$ 36.000,00 (40% do NAV inicial). Fechar
  50% a −30% perde US$ 9.000,00 (10% do NAV); 25%, US$ 4.500,00.
  Cobrir a truncagem com fundo de seguro custaria 10–40% do NAV
  nesses casos — reserva não é a defesa; detecção é.
- **Rehedge imediato restaura quase tudo, por quase nada:** reabrir
  a fração fechada a `Pa` devolve o payoff menos US$ 4,73 de taxa
  no caso central (US$ 134.995,27). A defesa é o keeper vigiar o
  nocional real do short (`shortNotionalUsd`, Tese 4/T35) e
  reabrir fora do lote — mas assume execução a `Pa` no meio da
  cascata, que é exatamente quando a liquidez some (M4).
- **Sem rehedge, o ADL é uma aposta de continuação ao contrário:**
  se o crash rebate a 90k, quem sofreu ADL termina em
  US$ 103.500,00 contra US$ 90.000,00 da régua (lucro travado,
  menos short na volta) — e o rehedge desfaz essa ajuda
  (US$ 89.995,27). ADL sem rehedge transforma o −1x em payoff
  truncado na queda e amortecido no rebote: outro produto, não
  declarado.
- **Duas venues cortam a perda pela metade, não zeram:** US$ 130.500,00
  no caso central (fração efetiva 25%). E o haircut de 20% do
  lucro coincide com o ADL 50% a −30% no crash de −50%
  (US$ 126.000,00 os dois — coincidência aritmética: 20% de
  US$ 45.000 = US$ 9.000); no crash de −75% divergem
  (US$ 144.000,00 vs US$ 137.250,00).

## Trade-off

A favor de desenhar a defesa: o ADL ataca o payoff no único
estado em que o DOWN vale o preço, e a defesa principal
(detecção + rehedge) é barata e já é exigida pela reconciliação
da Tese 4 — falta só autorizar reabrir fora do lote. Contra:
rehedge em cascata pode sofrer ADL de novo (não modelado), pode
não executar a `Pa`, e reabrir short numa venue estressada
concentra exposição justamente nela; declarar a truncagem sem
defesa é honesto mas enfraquece a promessa −1x no crash.

## Recomendação registrada (sem decidir)

Escrever no pacote §10: (1) vigilância contínua do nocional do
short com gatilho de rehedge fora do lote (tolerância da Tese 4),
(2) critério de venue incluindo regra de fila de ADL, fundo de
seguro e histórico de ADL no M4, (3) declaração explícita de que
o payoff do crash pode ser truncado por ADL se o rehedge falhar.
Decidir junto com o pacote §10, a Tese 4, a T27 e a T35.

## O que o responsável pelo projeto precisa decidir (Tese 44)

1. Keeper autorizado a reabrir o short fora do lote semanal ao
   detectar encolhimento do nocional (ADL), ou só no lote?
2. Regra de ADL/fundo de seguro da venue entra como critério de
   escolha (M4) junto com taxa/funding?
3. Dividir o short entre venues (T27) também como defesa de ADL,
   sabendo que só corta a perda pela metade?
4. Declarar a truncagem do payoff no crash como risco do produto,
   ou o fundo de seguro cobre até um teto (10–40% do NAV nos
   casos medidos)?

## Ressalvas honestas

`f`/`Pa`/`h` são grades à mão sem fonte (M4 — custo condicional,
não probabilidade; o esperado a `p = 10/25/50%` no caso central é
US$ 134.100,00/132.750,00/130.500,00, também grade). ADL repetido
após o rehedge fora do modelo. Rehedge executa a `Pa` sem
slippage/fallback justamente no estresse. Preço de fechamento do
ADL pode diferir do mark. Funding da semana omitido (M8). Fila de
ADL real pode priorizar por alavancagem — o short 1x com margem
cheia pode estar atrás de shorts alavancados, o que só o M4 diz.
Caminhos à mão sem história real (M9).
