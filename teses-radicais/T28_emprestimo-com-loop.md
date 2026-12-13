# Tese 28 — Short via empréstimo on-chain com loop: a Tese 6 reaberta sob o pacote §10

**Data:** 2026-12-11 (rodada horária das 17:36 -03) · **Estado:** tese
preparada para decisão, nada adotado · **Simulação:**
`simulation/sim_t28_emprestimo.py` → `simulation/results_t28_emprestimo.csv`
(self-checks passam) · Cenário 41 da simulação principal cruza os números.

## A premissa questionada

A Tese 6 (hedge via empréstimo spot) foi arquivada — corretamente — no
desenho original: com colateral em BTC (long 1x), o −1x exige short 2x,
e um pool com LTV ~80% só empresta 0,8x; o net fica +0,2x e não inverte
(cenários 16–17). Mas essa conta pressupunha o colateral em BTC. No
pacote §10 o colateral já é USDC e o short é **1x o NAV** — e aí o
empréstimo precisa ser só `b = 1x` o NAV: tomar BTC emprestado, vender
por USDC, `NAV(P) = E·(1 + b − b·P/P0)`, delta `−b`. E o loop fecha a
conta de LTV que matou a Tese 6: suprir `E`, tomar `b·E` em BTC, vender
e suprir o produto deixa colateral `(1+b)·E` contra dívida `b·E`. O teto
do loop é `Dmax = E·LTV/(1−LTV)` — 4x o NAV a LTV 80% (grade
ilustrativa). `b = 1` cabe com folga; quem morde não é o LTV de entrada,
é o **limiar de liquidação** e o **carry com sinal trocado**.

## Mecânica modelada

Semanal, NAV0 = US$ 90.000, 52 semanas, mesma convenção das T20–T27.
Pacote = short perp 1x, maker 0,03%/semana, funding +5,6%/ano sobre o
NAV da âncora. Variantes **EMP-b** (`b` ∈ {1,0; 0,8; 0,5}): dívida
reancorada toda semana (custo de ajuste ilustrativo 0,03% do NAV, igual
ao pacote), carry líquido = rendimento do colateral suprido
`(1+b)·y_s` menos custo da dívida `b·y_b`, pro-rata sobre o NAV da
âncora. Grades ilustrativas, **não cotações**: `y_b = 5%/ano`,
`y_s = 3%/ano`; **EMP-1.0-S0** zera `y_s` (colateral sem rendimento).
Liquidação quando `P/P0 ≥ (1+b)·LT/b`, `LT = 80%` ilustrativo: EMP-1.0
**+60%**, EMP-0.8 **+80%**, EMP-0.5 **+140%** — contra **+100%** do
pacote perp 1x. Ao liquidar, a posição fecha na fronteira (otimista: gap
piora) menos bônus de liquidação ilustrativo de 5% sobre a dívida, e o
residual fica em caixa sem reentrar (knock-out nomeado, primo da T22).
Gap além do zero do NAV (`P/P0 ≥ (1+b)/b`) deixa residual zero — bad
debt do pool, não do token. Caminho extra: choque de taxa, `y_b` a
30%/ano por 4 semanas no plano (utilização no teto; grade ilustrativa).

## Números verificados (US$)

| caminho | pacote | emp-1.0 | emp-1.0-s0 | emp-0.8 | emp-0.5 |
|---|---:|---:|---:|---:|---:|
| Plano 52 sem | 93.708,98 | 89.497,38 | 84.281,99 | 89.856,11 | 90.396,86 |
| Lateral volátil +10%/−9,09% | 58.200,46 | 55.549,29 | 52.268,56 | 63.798,69 | 75.672,98 |
| Crash −10%/sem ×13 | 323.097,62 | 308.899,01 | 291.295,54 | 244.311,47 | 170.416,18 |
| Rally +5%/sem ×13 | 48.140,19 | 45.948,82 | 43.237,00 | 52.861,20 | 65.053,25 |
| Emboscada +70% sem. 1 | 28.183,28 | 28.800,00 | 28.800,00 | 39.550,24 | 58.770,12 |
| Emboscada +100% sem. 1 | 0,00 | 0,00 | 0,00 | 25.920,00 | 45.215,81 |
| Rally rápido +10%/sem ×7 | 44.858,24 | 42.812,72 | 40.281,64 | 50.134,14 | 63.136,44 |
| Plano, choque de taxa 30% ×4 sem | 93.708,98 | 87.788,47 | 82.670,82 | 88.481,62 | 89.530,86 |
| Queda −2%/sem ×52 | 262.128,12 | 250.572,90 | 236.249,04 | 205.080,65 | 151.627,78 |
| Rally +2%/sem ×52 | 32.812,03 | 31.307,97 | 29.447,40 | 38.850,05 | 53.613,13 |

Leituras:

- **O −1x é alcançável** (referência bruta do EMP-1.0 sem custos:
  −50% → US$ 135.000, +50% → US$ 45.000, igual ao pacote). A Tese 6
  morreu do colateral em BTC, não do empréstimo em si. Isso corrige o
  registro: "empréstimo não inverte" só vale no desenho pré-pacote.
- **O carry decide contra, nas grades ilustrativas.** EMP-1.0 rende
  carry líquido `2·y_s − y_b = +1%/ano` do NAV contra funding de
  +5,6%/ano do pacote: plano US$ 89.497,38 vs US$ 93.708,98. Empate
  exige `2·y_s − y_b = 5,6%` — a `y_s = 3%`, `y_b` teria de ser 0,4%/ano.
  Sem rendimento do colateral (S0): US$ 84.281,99. Sensibilidade do
  plano: borrow/supply 2%/1% → US$ 88.606,69; 10%/5% → US$ 88.606,69;
  10%/0% → US$ 80.164,52. O que importa é o spread líquido, não o nível.
- **A fronteira é o preço real.** EMP-1.0 liquida a +60% na época, o
  pacote a +100%. Em troca, a liquidação deixa piso: emboscada +70%
  fecha com residual US$ 28.800,00 (0,32×NAV0) contra US$ 28.183,28 do
  pacote vivo — knock-out com piso, como a segregação da T22, mas sem
  entregar fração a terceiro: o piso é a própria sobrecolateralização.
  Gap +100% zera os dois. EMP-0.8/0.5 sobrevivem ao +100% (US$ 25.920,00
  / US$ 45.215,81), mas são −0,8x/−0,5x — a T21 de novo, com outra
  roupa: fronteira maior se compra com delta menor.
- **Choque de taxa é o M8 do empréstimo.** 4 semanas a 30%/ano custam
  US$ 1.708,91 ao EMP-1.0 no plano (US$ 87.788,47 vs US$ 89.497,38) e
  nada ao pacote. O simétrico — funding virando contra o short — já
  está nas T20–T27; cada mecanismo tem seu carry que pode virar.
- **O que o empréstimo compra de verdade não está na tabela:**
  execução síncrona on-chain (sem keeper assíncrono da Tese 4, sem ADL/
  socialização da venue perp, posição auditável no pool). O que ele
  cobra também não: escala limitada pelo wBTC disponível para tomar
  emprestado e pelo teto do pool, oráculo do pool como novo ponto de
  falha, liquidação por bots em corrida, e resgate exigindo desfazer o
  loop pro-rata (não desenhado).

## Trade-off

A favor: reabre uma rota síncrona e sem venue de derivativo que o
registro dava por morta; piso pós-liquidação embutido; combinável com a
T27 (dividir entre pool e perp é dividir entre mecanismos, não só
venues). Contra: fronteira +60% contra +100% no −1x cheio; carry
estruturalmente pior que funding nas grades ilustrativas (o short perp
é pago, o tomador paga); escala teto pelo pool; risco de contrato/
oráculo do pool somado ao depeg do colateral. Nenhuma grade aqui é
cotação — LTV real USDC→wBTC, `y_b`/`y_s` realizados e profundidade do
pool são medições que não existem no repo.

## Recomendação (sem decidir)

Não substituir o pacote pelo EMP-1.0 com os números de hoje: fronteira
menor e carry pior. O valor da tese é duplo: (1) corrigir o registro da
Tese 6 — sob o pacote §10, empréstimo com loop **alcança** −1x, então a
arquivação vale só para o desenho antigo; (2) manter o EMP como
candidato a **fatia** (T27 entre mecanismos) ou a rota de contingência
se a venue perp virar o gargalo, após cotar LTV/taxas/profundidade
reais. Decidir junto com o pacote §10, a Tese 4 e a T27.

## O que o responsável pelo projeto precisa decidir (Tese 28)

1. Corrigir o registro da Tese 6 no relatório de viabilidade (vale só
   pré-pacote) ou deixar a T28 como correção ao lado?
2. Cotar pool real (LTV USDC→wBTC, `y_b`, `y_s`, teto/profundidade)
   antes de arquivar, ou as grades ilustrativas já bastam para arquivar?
3. Se um dia entrar: fatia ao lado do perp (T27 entre mecanismos),
   contingência, ou série separada com knock-out nomeado (+60%)?
4. EMP-0.8/0.5 como série −0,8x/−0,5x com fronteira +80%/+140% entra
   na conversa da T21, ou delta menor continua arquivado?

## Ressalvas

Caminhos à mão, sem história real (M9); `y_b`/`y_s`/`LT`/bônus são
grades ilustrativas sem fonte (nenhum pool cotado); fronteira otimista
(fechamento semanal, carry não empurra a fronteira no modelo,
liquidação parcial/close factor não modelados — na prática o liquidante
fecha parte e a posição pode sobreviver mutilada, o que o modelo não
captura); reancora semanal exige recomprar/vender BTC (slippage além
dos 0,03% não modelado); resgate com dívida aberta não desenhado.
