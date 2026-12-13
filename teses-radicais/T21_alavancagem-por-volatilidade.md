# Tese 21 — Alavancagem por volatilidade (vol-target): o alvo não precisa ser −1x fixo

**Data:** 2026-12-11. **Estado:** tese radical nova, simulada
(`simulation/sim_t21_vol.py`, stdlib only, self-checks passam),
integrada ao material de decisão e à simulação principal (cenário 34)
na mesma rodada. **Não é decisão tomada** — é material para o responsável pelo projeto
decidir, contra o pacote §10. Mudar L muda a promessa do produto
(invariante −1x), então nada aqui é adotável sem ele dizer.

## A premissa questionada

Todas as teses até aqui mantêm o alvo: **−1x sempre**, em qualquer
regime. Mas o custo central do produto — o decaimento por
volatilidade — cresce com o quadrado do movimento semanal e com a
alavancagem, e a fronteira terminal semanal (colateral USDC, short
Lx) fica em **+1/L**: com L=1, uma semana de +100% zera o vault; com
L=0,5, só +200% zera. A T21 pergunta: e se L caísse quando a
volatilidade recente está alta e voltasse a 1 quando acalma?

A honestidade central: **a regra é simétrica e cega para direção.**
Ela não distingue volatilidade "boa" (crash — o DOWN ganha) de
volatilidade "ruim" (lateral violento — o DOWN sangra), nem enxerga
tendência calma (rally de +2%/semana tem vol baixa e sangra o ano
inteiro em L=1). Vol-target compra sobrevivência no lateral violento
pagando com o upside do crash — que é justamente o momento em que o
comprador de DOWN quer o produto funcionando.

## As três trilhas (colateral USDC, semanal, 52 semanas, NAV0 = US$ 90.000)

- **FIXO-1** — L=1 sempre: o pacote §10 (liquidação cheia maker
  0,03% do nocional/semana, funding +5,6%/ano sobre o nocional).
- **FIXO-0,5** — L=0,5 sempre: o produto −0,5x honesto, sem regra
  nenhuma. É a régua que a T21 precisa bater para justificar a
  complexidade.
- **ADAPT** — `L = clip(3,5% / RMS(retornos das 4 semanas
  anteriores), 0,25, 1,0)`; nas 4 primeiras semanas, sem histórico,
  L=1. Taxa e funding escalam com L. Payoff semanal bruto
  `NAV·(1 − L·r)`; `L·r ≥ 1` zera e é terminal.

## Os números (alvo 3,5%/semana)

| Caminho 52 semanas | Fixo-1 | Fixo-0,5 | Adapt | L adapt mín/méd |
|---|---|---|---|---|
| Plano | US$ 93.708,98 | US$ 91.836,13 | US$ 93.708,98 | 1,00/1,00 |
| Lateral +5%/−4,76% | US$ 82.788,53 | US$ 87.669,06 | US$ 85.606,09 | 0,72/0,74 |
| Volátil +10%/−9,09% | US$ 58.200,46 | US$ 76.880,63 | **US$ 79.088,18** | 0,37/0,42 |
| Crash −10%/sem ×13 | **US$ 323.097,62** | US$ 173.113,02 | US$ 185.750,88 | 0,35/0,85 |
| Rally +5%/sem ×13 | US$ 48.140,19 | US$ 66.092,39 | US$ 55.277,33 | 0,70/0,94 |
| Emboscada +50% sem. 1 | US$ 46.904,91 | US$ 68.889,45 | US$ 46.877,60 | 0,25/0,99 |
| Queda −50% sem. 1 | US$ 140.513,05 | US$ 114.782,80 | US$ 140.431,23 | 0,25/0,99 |
| +100% sem. 1 | US$ 0 | **US$ 45.942,78** | US$ 0 | 1,00/1,00 |
| Rally +2%/sem ×52 | US$ 32.812,03 | US$ 54.471,14 | US$ 32.812,03 | 1,00/1,00 |
| Calmo 26 sem, depois volátil | US$ 73.850,56 | US$ 84.026,30 | US$ 82.977,38 | 0,37/0,71 |
| Volátil 26 sem, depois crash | **US$ 254.628,13** | US$ 158.391,34 | US$ 132.447,68 | 0,35/0,53 |

Sensibilidade ao alvo (adapt): alvo 2,5% melhora o lateral volátil
(US$ 81.772,31) e piora o crash (US$ 170.025,96); alvo 5,0% faz o
inverso (US$ 74.544,80 / US$ 211.766,92). Não há alvo que vença nos
dois — é a simetria da regra, não calibração.

## Leitura

1. **Onde a T21 ganha, ganha pouco e do jeito errado.** No lateral
   volátil ela bate até o fixo-0,5 (US$ 79.088,18 vs US$ 76.880,63),
   porque L cai a ~0,37 — mas continua perdendo 12% no ano. No
   lateral moderado (+5%) ela perde do fixo-0,5.
2. **O preço é o crash.** Crash de −10%/semana: adapt US$ 185.750,88
   contra US$ 323.097,62 do −1x — abre mão de 42% do ganho no
   cenário que é a razão de existir do produto. E se o crash vem
   *depois* de um período volátil (L já baixo), o adapt fica abaixo
   até do fixo-0,5 (US$ 132.447,68 vs US$ 158.391,34): a regra chega
   desarmada exatamente no evento.
3. **Três cegueiras estruturais.** Emboscada: sem histórico (ou após
   calmaria), L=1 e o +50%/+100% morde inteiro — o adapt morre no
   +100% igual ao fixo-1, enquanto o fixo-0,5 sobrevive com
   US$ 45.942,78. Tendência calma: +2%/semana mantém L=1 o ano todo
   e o adapt empata com o fixo-1 em US$ 32.812,03. Pós-choque: após
   a emboscada, L fica no piso e o adapt coleta menos funding que o
   fixo-1 no plano seguinte (US$ 46.877,60 < US$ 46.904,91) — a
   proteção cobra carry depois do fato.
4. **A régua honesta é o fixo-0,5.** Se o responsável pelo projeto aceita um produto
   que não é −1x, o −0,5x fixo entrega quase toda a proteção
   (sobrevive ao +100%, lateral volátil US$ 76.880,63, rally calmo
   US$ 54.471,14) com promessa simples e verificável. O adapt só o
   bate no lateral violento sustentado — e perde dele no crash
   pós-volatilidade, na emboscada e na tendência calma.

## Ressalvas

RMS de 4 semanas e alvo de 3,5% são escolhas a priori, sem busca em
grade; caminhos à mão, sem história real (M9) — a frequência real de
regimes é o que decidiria, e ela não está medida. Fechamentos
semanais (liquidação intradia invisível). Funding constante
+5,6%/ano: no crash real o funding tende a negativo (M8), o que
piora todas as trilhas, mais a de maior L — ou seja, a tabela é
*otimista* para o fixo-1 no crash e mesmo assim o adapt perde feio.
Mudar L toda semana é trade extra não precificado além da liquidação
cheia já cobrada. L variável também complica mint/resgate (qual L o
comprador está comprando?) e a comunicação do produto.

## Recomendação registrada (sem decidir)

Não adotar vol-target como produto principal. O valor da T21 é
quantificar a troca que qualquer redução de L faz — e mostrar que,
se um dia houver uma série de menor alavancagem, o **−0,5x fixo é a
forma honesta** dela, não a regra adaptativa. Uma variante assimétrica
(só reduzir L após altas, nunca após quedas) é a Tese 7
(desalavancagem parcial) — a T21 é a prova numérica de por que a
versão simétrica não serve. Decidir junto com o pacote §10 e a
Tese 7.

## Perguntas para o responsável pelo projeto

1. Uma série −0,5x fixa (produto separado, promessa própria) interessa,
   ou o DOWN é −1x ou nada?
2. Se houver redução de L, ela deve ser assimétrica (Tese 7) — a T21
   fecha a porta da versão simétrica?
3. Incluir trilhas fixo-0,5 e adapt no backtest de história real
   (M9) para medir a frequência de regimes antes de arquivar?
