# Tese 38 — Composabilidade: DOWN como colateral em loop de empréstimo

**Fonte:** `simulation/sim_t38_loop.py` +
`simulation/results_t38_loop.csv` (self-checks passam; cenário 51
da simulação principal cruza os números). **Não é decisão tomada.**

## A premissa questionada

O DOWN é um ativo terminal, segurado até o resgate. Mas um ERC-20
transferível é componível: o holder deposita DOWN num mercado de
empréstimo, toma USDC contra ele, compra mais DOWN e repete (loop).
O vault continua solvente e a fronteira dele continua +100%/semana
(pacote §10) — mas a fronteira do **holder** desaba. Com LTV alvo
`l`, a posição é `equity/(1−l)` e a exposição efetiva é
`−1/(1−l)`: LTV 50% → −2x, 67% → −3x, 75% → −4x. A liquidação do
mercado de empréstimo dispara numa alta semanal do BTC de
`r_liq = 1 − l/LTV_liq`; com `LTV_liq` ilustrativo de 85%: 50%
liquida a +41,18%/semana, 67% a +21,57%, 75% a +11,76% — uma
semana comum de alta, não uma emboscada. O pacote §10 removeu a
liquidação do vault; a composabilidade a reintroduz fora dele, e o
emissor não consegue impedir sem restringir transferência (o que
quebraria o ERC-20 componível). Liquidação forçada vende DOWN no
secundário justamente na alta, pressionando desconto contra o NAV
para quem não está em loop — efeito sistêmico fora do modelo.

## Variantes modeladas

Equity inicial US$ 90.000, 52 semanas, retorno semanal do DOWN =
pacote §10 (`(1−r)·(1−settle) + funding/52`, funding +5,6%/ano,
settle maker 0,03% — convenção das T20–T37; SEM_LOOP reproduz o
pacote, plano US$ 93.708,98). Dívida em USDC a 8%/ano ilustrativo
(não é cotação; nenhum mercado aceitou DOWN como colateral).

- **SEM_LOOP** — holder −1x (régua).
- **LOOP50 / LOOP67 / LOOP75** — LTV alvo 50% / 2/3 / 75%,
  re-alavanca toda semana ao alvo (custo de montar/re-alavancar
  omitido: teto otimista do loop).
- **Liquidação** — se o LTV cruza 85% no caminho semanal
  (monótono, simplificação), a posição é vendida no limiar com
  desconto ilustrativo de 2%; o resto vira caixa parado.

## Números

- **O decay, não a liquidação, é o assassino silencioso**: no
  volátil (+10%/−9,09% sem), nenhum loop liquida (+10% < +11,76%)
  e mesmo assim SEM_LOOP US$ 58.200,46, LOOP50 US$ 20.969,56,
  LOOP67 US$ 4.285,22, LOOP75 **US$ 445,45**. O decay quadrático do
  −1x vira decay de −2x/−3x/−4x com re-alavancagem semanal.
- **Carry negativo no plano**: plano 52 sem SEM_LOOP
  US$ 93.708,98, LOOP50 US$ 90.072,03, LOOP67 US$ 86.573,62,
  LOOP75 US$ 83.208,58 — a dívida a 8%/ano sobre `l/(1−l)` da
  equity come o funding de 5,6%/ano sobre a posição; o equilíbrio
  fica perto do LTV 50% nas grades assumidas.
- **Liquidação é stop forçado, não zero — e cobra na reversão**:
  liquidado no limiar preserva 15,29% da equity (LOOP50,
  US$ 13.764,71), 30,59% (LOOP67, US$ 27.529,41) e 45,88%
  (LOOP75, US$ 41.294,12) — LTV maior liquida mais cedo e preserva
  fração maior, mas dispara em semanas comuns (+15% já liquida o
  LOOP75: US$ 41.294,12 vs SEM_LOOP US$ 79.667,76). No +50%/+50% o
  LOOP75 liquidado (US$ 41.294,12) até vence o SEM_LOOP
  (US$ 23.477,69); na reversão +50%/−33,3% perde feio
  (US$ 41.294,12 vs US$ 62.523,05) porque saiu do mercado.
- **Crash amplifica ao absurdo aritmético**: crash −10%/sem ×13
  SEM_LOOP US$ 323.097,62, LOOP50 US$ 963.051,18, LOOP67
  US$ 2.625.613,91, LOOP75 US$ 6.634.119,93. É teto de fórmula,
  não resultado alcançável: exige capacidade de empréstimo e de
  mint/secundário crescendo junto (posição de US$ 26,5 milhões
  sobre equity de US$ 6,6 milhões no fim) — escala que o M4 não
  mediu e que nenhum mercado prometeu.
- **Alta lenta também mata**: +2%/sem ×52 SEM_LOOP US$ 32.812,03,
  LOOP75 US$ 1.083,33, sem nenhuma liquidação — só exposição
  −4x composta contra a tendência.

## Trade-off

A favor de tratar: o risco é real mesmo sem o emissor fazer nada
— basta um mercado de empréstimo listar DOWN com LTV generoso e
oráculo de NAV (que não vê o desconto secundário na liquidação).
Publicar haircut/LTV recomendados e o limiar `r_liq` por LTV é
barato e protege a reputação do produto; buscar listagem só com
LTV conservador (≤50% nas grades: limiar +41,18%, decay ainda
severo) é a versão negociada. Contra: restringir transferência
para impedir loop quebra a composabilidade que torna o token
útil e provavelmente não impede wrapper; o emissor não controla
mercado permissionless nenhum, e os números de crash vão atrair
loop de qualquer forma se o produto funcionar. Difere da T28
(loop dentro do vault para montar o short): aqui o loop é do
holder, fora do vault, e o vault nem fica sabendo.

## Recomendação registrada (sem decidir)

Não restringir transferência. Tratar composabilidade como
superfície de risco documentada: publicar tabela LTV → exposição
efetiva, limiar de liquidação e decay amplificado; se houver
listagem negociada em mercado de empréstimo, LTV conservador e
oráculo com desconto secundário, nunca NAV puro. Decidir junto
com o pacote §10 (a fronteira que o loop contorna é a dele) e a
Tese 4 (oráculo).

## O que o responsável pelo projeto precisa decidir (Tese 38)

1. Composabilidade é feature a incentivar, risco a documentar, ou
   motivo para restringir transferência (quebrando o ERC-20)?
2. Se documentar: tabela pública de LTV/exposição/limiar entra no
   whitepaper/README, com que grades?
3. Listagem negociada em mercado de empréstimo só com LTV
   conservador e oráculo com desconto — ou nenhuma listagem
   endossada?
4. Medir antes: taxa/LTV reais de mercado comparável (M4) e
   frequência de semanas de +12%/+22%/+41% (M9)?

## Ressalvas

Nenhum mercado de empréstimo aceitou DOWN como colateral: LTV,
`LTV_liq` 85%, taxa 8%/ano e desconto de liquidação 2% são grades
sem fonte (M4); caminhos à mão sem história real (M9 — frequência
de semanas acima de cada limiar decide quantas liquidações de
verdade); liquidação só no limiar de caminho monótono semanal
(pico intra-semana que reverte fora do modelo — fronteiras
otimistas para o loop); custo de montar/re-alavancar o loop,
capacidade de empréstimo/mint e desconto secundário omitidos
(crash é teto aritmético); funding constante (M8); efeito
sistêmico da venda forçada sobre o desconto do DOWN não modelado.
