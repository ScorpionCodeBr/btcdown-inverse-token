# Tese 68 — DOWN como colateral: o loop recursivo e a dívida em BTC

(tese radical, 2026-12-13 — fora da caixa; nada aplicado ao contrato)

## A lacuna

Nenhum documento diz o que acontece quando o DOWN vira **colateral
num mercado de empréstimo**. É o uso óbvio seguinte de um ERC-20
líquido: mintar DOWN, depositar, tomar BTC emprestado contra ele,
mintar mais DOWN — o loop recursivo clássico. Isso transforma o
−1x prometido em −1/(1−λ)x sobre o capital próprio, fora do
controle do vault. E há um agravante específico deste produto: a
dívida natural do loop é em **BTC**, e o colateral é inverso ao
BTC. Numa alta, as duas pernas se movem contra o tomador ao mesmo
tempo.

## A matemática

Capital próprio E, LTV λ, limiar de liquidação λ_liq (grade 85%).
Loop completo: DOWN bruto = E/(1−λ), dívida = E·λ/(1−λ) em BTC.
Numa alta r do BTC antes do rebalanceamento, o colateral vale
×(1−r) e a dívida em USD vale ×(1+r): a razão colateral/dívida cai
por (1−r)/(1+r) — o dobro da velocidade de uma dívida em USD, onde
só o colateral se move. Fronteira de liquidação:

- dívida BTC: r* = (1 − λ/λ_liq)/(1 + λ/λ_liq)
- dívida USD: r* = 1 − λ/λ_liq

## Números verificados

`simulation/sim_t68_down_colateral_loop.py` (self-checks OK),
E = US$ 90.000, taxa 10 bps/lado, grades ilustrativas sem fonte.

- **Exposição:** LTV 50% → DOWN bruto US$ 180.000 (−2,00x);
  65% → US$ 257.142,86 (−2,86x); 75% → US$ 360.000 (−4,00x).
  Montar+desmontar custa só US$ 360–720 em taxas: o loop é barato.
- **Fronteira de liquidação (dívida BTC):** +25,93% a LTV 50%,
  **+13,33% a 65%, +6,25% a 75%**. Com dívida em USD seria
  +41,18% / +23,53% / +11,76% — a dívida em BTC liquida com
  ~63% do movimento. Um dia comum de alta liquida o loop agressivo.
- **Sobreviver ao dia de referência +50%** exige LTV ≤ **28,33%**
  (exposição máxima −1,40x); sobreviver a +90% exige LTV ≤ 4,47%
  (−1,05x, loop quase inútil). Ou seja: qualquer loop que valha a
  pena morre dentro da faixa que o próprio produto promete aguentar.
- **O outro lado:** BTC −50% leva o capital a US$ 225.000 (2,50x)
  a LTV 50% e US$ 405.000 (4,50x) a 75% — é por isso que o loop
  vai existir se o DOWN for aceito como colateral em algum lugar.
- **Na liquidação** (LTV 50%, alta de +25,93%) restam US$ 20.000
  dos US$ 90.000 (−77,78%); o bônus do liquidante na grade de 5%
  da dívida leva mais US$ 5.666,67, restando US$ 14.333,33.
- **Juros:** a grade de 5%/ano sobre a dívida em BTC custa
  5,00% / 9,29% / 15,00% ao ano sobre o capital próprio
  (LTV 50/65/75%) — arrasto que se soma ao decaimento do −1x.
- **Dois dias de +10%** (rebalanceamento no meio) levam o loop de
  LTV 65% a LTV 97,10% e capital de US$ 6.042,86: liquidado no
  segundo dia, embora nenhum dia isolado passe de +10%.
- **Cascata sobre o vault:** se loopers forem 30% do supply e a
  liquidação resgatar esse DOWN, o vault recompra cobertura de
  2x o resgate (short 2x; T66): US$ 54 mi a NAV US$ 90 mi,
  empurrando o BTC +0,27% nas grades η/ADV da T66; a NAV
  US$ 900 mi, US$ 540 mi e **+2,70%** — empurrão suficiente para
  liquidar a próxima faixa de loopers (fronteira de +6,25% a
  LTV 75%). O loop importa a realimentação da T66 para dentro de
  um evento de liquidação alheio.

## Trade-off

O vault não controla mercados de empréstimo externos: se o DOWN
for líquido e transferível, alguém o lista como colateral com
algum LTV, e a fronteira acima vira fato de mercado, não escolha
do desenho. As alavancas do projeto são indiretas: (1) publicar a
fronteira r*(λ) e o LTV máximo honesto (28,33% p/ o dia +50%) como
guia para quem listar — parâmetro de risco errado vira liquidação
em massa e resgate forçado sobre o vault; (2) declarar no
whitepaper que exposição além de −1x via loop não é o produto e
morre antes da fronteira do vault; (3) considerar se transferi-
bilidade irrestrita é premissa (restringir quebra composabilidade
e provavelmente o valor do token); (4) no livro de estresse,
contar loopers como resgate correlacionado na alta, junto com a
T66. Nada disso impede o loop — precifica e declara.

## Ressalvas

LTV/limiar/juros/bônus são grades ilustrativas sem fonte (medir é
M4, e depende de venue que nem existe para o DOWN); mint ao NAV
sem desconto (T40) nem impacto; liquidação instantânea ao preço
lido, sem leilão/slippage do colateral (T62); funding do short
fora; cascata com impacto linear da T66 e fração de loopers
hipotética; sem série real (M9).

## Decisões para o responsável pelo projeto

1. Publicar r*(λ) e LTV máximo recomendado (28,33%) como guia de
   listagem, ou silêncio e cada mercado decide?
2. Whitepaper declara o loop como fora da promessa −1x?
3. Transferibilidade irrestrita é premissa fechada?
4. Livro de estresse conta resgate correlacionado de loopers
   (fração φ) junto com a T66?

Decidir junto com a T40, a T62, a T66 e o pacote §10.
