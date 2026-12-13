# Tese 41 — Cesta multi-ativo: o inverso precisa ser de um ativo só?

**Fonte:** `simulation/sim_t41_cesta.py` +
`simulation/results_t41_cesta.csv` (self-checks passam; cenário 54
da simulação principal cruza os números). **Não é decisão tomada.**

## A premissa questionada

O DOWN é −1x de **um** ativo (BTC), e a fronteira terminal
(+100% na semana = zero) e o decay são de um único subjacente.
Uma cesta 50/50 BTC/ETH — dois sleeves do pacote §10, cada um
−1x semanal do seu ativo — diversifica a fronteira: BTC +100%
numa semana zera o sleeve BTC, mas o sleeve ETH sobrevive se o
ETH não acompanhar. O preço é a promessa: a cesta **não é −1x
do BTC** — é hedge de "cripto cai". E correlação decide tudo:
se BTC e ETH se movem juntos (o regime de estresse típico), a
cesta é o BTC puro com outro nome. Difere da T19 (pareado
UP/DOWN do mesmo ativo) e da T27 (mesmo short, várias venues):
aqui muda o subjacente.

## Variantes modeladas

Posição de US$ 90.000, 52 semanas; retorno semanal de cada
sleeve = pacote §10 (`(1−r)·(1−settle) + funding/52`, funding
+5,6%/ano **igual nos dois ativos** — grade: funding de ETH é
outro mercado, M8; settle maker 0,03%). **BTC100/ETH100**
(réguas), **CESTA_ESTATICA** (50/50 inicial, pesos derivam —
é sempre a média dos dois sleeves), **CESTA_REBAL** (volta a
50/50 toda semana, 0,10% ilustrativo sobre o ajuste) e
**CESTA_75_25** (compromisso rebalanceado). Resgate em BTC da
cesta não desenhado: o sleeve ETH resgata em quê?

## Números

- **Sincronizado, cesta = BTC puro ao centavo**: volátil
  +10%/−9,09% nos dois: US$ 58.200,46 em todas as variantes;
  alta +50%×2 nos dois: US$ 23.477,69 em todas. Sem
  dessincronia, não há diversificação — há só um rótulo novo.
- **A fronteira diversifica só no idiossincrático**: BTC +100%
  numa semana com ETH +20%: BTC100 **zero**, cesta estática
  US$ 37.493,67, 75/25 US$ 18.732,77. Emboscada BTC
  +10%/+90% com ETH +5%/+40%: US$ 8.516,51 contra
  US$ 30.985,98 da estática. Mas se o ETH acompanhar o BTC
  (sincronizado), a cesta morre junto — a proteção é contra o
  salto só-do-BTC, não contra o salto cripto.
- **A diluição é o outro lado da mesma moeda**: crash só do
  BTC (−10%/sem ×13, ETH plano): BTC100 US$ 323.097,62,
  cesta estática US$ 208.403,30, rebalanceada US$ 176.529,98
  (rebalancear vende o sleeve que ganhou toda semana). E no
  crash só do ETH com BTC plano a cesta rende os mesmos
  US$ 208.403,30 — ganha sem o BTC cair: a promessa −1x BTC
  está quebrada nos dois sentidos.
- **Rebalancear é aposta de regime, não conserto**: no volátil
  dessincronizado (opostos) a rebalanceada colhe
  US$ 73.777,70 contra US$ 58.200,46 da estática/pura; em
  toda tendência ela perde da estática (crash conjunto
  US$ 432.539,95 vs US$ 449.308,94; alta lenta
  US$ 25.152,81 vs US$ 26.036,16). É o constant-mix da T39
  aplicado entre ativos.
- **Beta maior não é diversificação**: no crash conjunto com
  ETH caindo mais (−15% vs −10%), ETH100 rende
  US$ 575.520,26 e a cesta fica no meio (US$ 449.308,94) —
  isso é exposição a beta, vendável como tal, não como
  proteção.

## Trade-off

A favor: a fronteira terminal é o defeito mais citado do
desenho, e a cesta é a única variante que sobrevive a um
salto de +100% sem banda (T26), recap (T33) ou desalavancagem
(Tese 7) — ao custo de metade do payoff no crash idiossincrático
do BTC. Contra: muda o comprador e a promessa (quem quer hedge
de BTC, T39, recebe hedge de cripto com erro de rastreio
enorme); correlação em estresse tende a 1, justamente quando
a fronteira importa; dois shorts, dois fundings, dois oráculos
e um resgate em BTC que não fecha para o sleeve ETH. Como
**série separada nomeada** ("DOWN-CRYPTO"), não substitui o
DOWN; como substituto, quebra o invariante do desenho.

## Recomendação registrada (sem decidir)

Não trocar o DOWN por cesta: o invariante −1x BTC é o
produto. Se a fronteira terminal for o bloqueio, comparar
cesta-série-separada contra banda (T26) e recap (T33) no
mesmo caminho idiossincrático — e medir a correlação BTC/ETH
em semanas extremas no M9 antes de qualquer número virar
argumento. Decidir junto com o pacote §10 e a T26.

## O que o responsável pelo projeto precisa decidir (Tese 41)

1. Série separada DOWN-CRYPTO interessa, ou o produto é −1x
   BTC e ponto (cesta arquivada)?
2. Se série: pesos (50/50, 75/25, por capitalização),
   estática ou rebalanceada, e resgate em quê (BTC, USDC,
   cesta)?
3. A sobrevivência ao salto idiossincrático vale metade do
   payoff no crash só-BTC, comparada à banda da T26?
4. Medir correlação BTC/ETH em semanas extremas e funding
   de ETH (M8/M9) antes de decidir?

## Ressalvas

Caminhos `(r_btc, r_eth)` à mão sem história real (M9 — a
correlação em estresse decide e não foi medida); funding
igual nos dois ativos é grade (M8); taxa de ajuste de 0,10%
ilustrativa sem desconto secundário nem capacidade (M4);
morte só no fechamento semanal (fronteiras otimistas);
resgate/oráculo/governança de dois sleeves não desenhados;
só dois ativos — cesta maior muda pesos e correlação, não
testada.
