# Tese 29 — Exposição condicionada ao funding (funding gate): o −1x precisa estar sempre ligado?

**Data:** 2026-12-11 (rodada horária das 18:36 -03) · **Estado:** tese
preparada para decisão, nada adotado · **Simulação:**
`simulation/sim_t29_funding_gate.py` →
`simulation/results_t29_funding_gate.csv` (self-checks passam) ·
Cenário 42 da simulação principal cruza os números.

## A premissa questionada

A Tese 5 já pedia monitorar o funding e, se ele virar
persistentemente negativo, reduzir exposição ou trocar de venue
(nota M2 do relatório de viabilidade: funding 2026 de +5,6%/ano sobre
o nocional, com 20,1% das horas negativas). Mas nenhum cenário mediu
o gatilho. A premissa é a do **−1x sempre ligado**: quando o short
*paga* para existir (funding negativo sustentado), desligar a
exposição — ficar em USDC — ou reduzi-la à metade parece carry
grátis.

O problema é a correlação do M8: funding negativo aparece tipicamente
no crash (prêmio perp–spot negativo), exatamente quando o hedge
paga. Um gatilho de funding é **pró-cíclico contra o propósito do
produto**: ele desliga o seguro depois que o incêndio começou. Esta
tese mede os dois lados nos mesmos caminhos, em vez de só o lado do
carry.

## Mecânica modelada

Semanal, NAV0 = US$ 90.000, 52 semanas, mesma convenção das T20–T28.
Cada caminho é uma lista de pares (retorno semanal do BTC, funding
anualizado da semana). **Pacote** = sempre exposto (L=1), maker
0,03%/semana, funding da semana sobre o NAV da âncora. As variantes
decidem L no início da semana pela média móvel de 4 semanas do
funding passado (histórico inicial +5,6%/ano, o baseline 2026):
**GATE-0** expõe só se a média ≥ 0; **GATE-10** tolera até −10%/ano;
**MEIA** expõe 1x se média ≥ 0 e 0,5x se média < 0. Semana exposta
paga o maker de 0,03%; trocar de estado custa 0,03% do NAV (grade
ilustrativa, igual ao settle). Funding rende/paga `L·f/52` sobre a
âncora. Fronteira: `L·r ≥ 100%` zera.

Grades de funding dos caminhos (−20%, +30% etc.) são **ilustrativas,
não medições** — servem para separar regimes. Fato do repo é só a
média 2026 (+5,6%/ano, 20,1% das horas negativas, M2) e a direção da
correlação funding/preço (M8, inclinação não calibrada).

## Números verificados (US$)

| caminho | pacote | gate-0 | gate-10 | meia |
|---|---:|---:|---:|---:|
| Plano, funding +5,6% | 93.708,98 | 93.708,98 | 93.708,98 | 93.708,98 |
| Plano, funding −20% | 72.512,68 | 89.599,96 | 88.858,51 | 79.986,01 |
| Plano, funding −5,6% | 83.777,15 | 89.601,85 | 83.777,15 | 85.993,71 |
| Plano, funding −20/+20% em blocos de 4 sem | 87.219,96 | 86.439,69 | 85.434,34 | 86.390,54 |
| Crash −10%/sem ×13, funding −20% | 304.807,91 | 101.280,89 | 121.810,18 | 177.456,97 |
| Rally +5%/sem ×13, funding +30% | 51.321,85 | 51.321,85 | 51.321,85 | 51.321,85 |
| Rally +2%/sem ×52, funding −10% | 27.980,14 | 86.019,54 | 27.980,14 | 48.835,36 |
| Queda −2%/sem ×52, funding −10% | 224.928,53 | 93.199,22 | 224.928,53 | 143.971,56 |
| Lateral volátil, funding segue o sinal | 56.046,46 | 56.046,46 | 56.046,46 | 56.046,46 |
| Emboscada +70% sem. 1, funding +5,6% | 28.183,28 | 28.183,28 | 28.183,28 | 28.183,28 |

Leituras:

- **No plano, o gate é quase grátis de tão óbvio.** Funding −20%/ano
  sustentado: pacote US$ 72.512,68, GATE-0 US$ 89.599,96 (expõe 1
  semana, o atraso da média móvel, e desliga) — salva US$ 17.087,28.
  A −5,6%/ano salva US$ 5.824,70. Sensibilidade do plano: a −30%/ano,
  pacote US$ 65.578,51 vs GATE-0 US$ 89.426,93. Se o mundo fosse plano,
  a tese estaria decidida.
- **No crash, o gate destrói o produto.** Crash −10%/sem ×13 com
  funding −20% (a correlação do M8): pacote US$ 304.807,91, GATE-0
  US$ 101.280,89 — ele captura a primeira semana e desliga o hedge
  nas outras 12. MEIA guarda US$ 177.456,97, ainda 42% abaixo do
  pacote. Na queda lenta −2%/sem com funding −10%: pacote
  US$ 224.928,53, GATE-0 US$ 93.199,22 (praticamente o caixa inicial:
  o token virou USDC parado durante o ano inteiro de queda que ele
  existia para capturar). O gate não é um filtro de carry; é uma
  aposta de que funding negativo **não** vem acompanhado de queda —
  o contrário do M8.
- **O gate só ganha no regime perverso.** Rally +2%/sem com funding
  −10% (preço sobe e o short ainda paga): GATE-0 US$ 86.019,54 vs
  pacote US$ 27.980,14. É o único caminho direcional em que desligar
  ajuda — e é o regime que a correlação do M8 diz ser o menos típico
  (em rally o funding tende a positivo, caminho do rally +30%, onde
  gate e pacote são idênticos).
- **Limiar tolerante é limiar morto.** GATE-10 nunca dispara a −5,6%
  nem a −10%/ano (a média não cruza −10%): é igual ao pacote nesses
  caminhos, inclusive na queda lenta — o que, ironicamente, o salva
  do pior erro do GATE-0 ao custo de não economizar nada. Um limiar
  que só dispara em regime extremo é uma decisão de cauda, não de
  carry.
- **Perseguir regime custa.** Funding alternando −20/+20% em blocos de
  4 semanas no plano: GATE-0 troca de estado 13 vezes, expõe 31/52
  semanas e termina **abaixo** do pacote (US$ 86.439,69 vs
  US$ 87.219,96) — o atraso da média móvel faz ele estar ligado no
  começo dos blocos negativos e desligado no começo dos positivos.
  Média móvel de funding é um sinal atrasado por construção.

## Trade-off

A favor: protege o NAV de um regime de funding negativo sustentado
com BTC parado (o cenário "sangrar sem cair" da Tese 5/M2), com regra
pré-comprometida e auditável, sem depender de keeper discricionário.
Contra: desliga o hedge exatamente no regime em que ele paga (M8) —
o holder que comprou −1x recebe 0x ou −0,5x sem ter pedido, o que
muda a promessa do produto mais do que qualquer tese anterior exceto
a T17; o sinal é atrasado e persegue regime em whipsaw; e a outra
metade da Tese 5 — trocar de venue, onde o funding pode ser outro —
preserva o −1x e não foi comparada aqui. Nenhuma grade de regime
aqui é medição: frequência/duração de regimes negativos e a
correlação realizada são trabalho do M9.

## Recomendação (sem decidir)

Não adotar GATE-0/MEIA como regra do produto principal com os
números de hoje: a economia de carry no plano (até ~US$ 17 mil no
regime ilustrativo extremo) é comprada com a perda do payoff no
crash (US$ 203.527,02 no caminho ilustrativo) — assimetria contra o
propósito. O valor da tese é quantificar a Tese 5: "reduzir exposição
se funding virar" **não** é uma proteção neutra, é uma troca de
produto. Se um dia houver proteção de regime, os candidatos que
preservam o −1x são trocar de venue (Tese 5/T27) ou mecanismo sem
funding (T20 base travada, T28 empréstimo, T19 pareado) — decidir
junto com o pacote §10, a Tese 5 e a T27, após o M9 medir regimes.

## O que o responsável pelo projeto precisa decidir (Tese 29)

1. A promessa −1x admite desligar/reduzir por funding (0x/−0,5x
   temporário), ou exposição é inegociável e regime se resolve
   trocando de venue/mecanismo?
2. Se admitir: só como série separada nomeada ("DOWN com gate"), ou
   regra do produto principal com rótulo explícito?
3. Limiar e janela (média de 4 semanas, 0 ou −10%) só depois do M9
   medir regimes reais, ou arquivar já pela assimetria crash/plano?
4. MEIA (−0,5x no regime negativo) entra na conversa da T21 como
   redução condicionada, ou redução só por volatilidade?

## Ressalvas

Caminhos à mão, sem história real (M9 — frequência, duração e
correlação dos regimes de funding decidem e não estão medidas);
grades de funding ilustrativas sem fonte; média de 4 semanas e
limiares 0/−10% a priori, sem busca em grade; desligar/ligar fora do
modelo não é instantâneo nem custa só 0,03% (slippage e fallback M4
não modelados); mint/resgate com o token desligado e a substância
jurídica de mudar a exposição não desenhados; troca de venue (Tese
5) não modelada como alternativa.
