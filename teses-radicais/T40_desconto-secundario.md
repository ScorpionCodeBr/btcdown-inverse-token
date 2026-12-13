# Tese 40 — Desconto secundário e banda de arbitragem: a saída entre lotes

**Fonte:** `simulation/sim_t40_desconto.py` +
`simulation/results_t40_desconto.csv` (self-checks passam; cenário 53
da simulação principal cruza os números). **Não é decisão tomada.**

## A premissa questionada

O holder sai pelo NAV. No pacote §10 mint/resgate só acontece no
lote semanal; entre lotes, quem precisa sair vende no secundário —
e o preço secundário não tem âncora mecânica no NAV até o lote. O
arbitrador que compra com desconto `d` e resgata no lote carrega,
sem hedge, a alavancagem derivada da época `L = (1+r1)/(1−r1)`
(`r1` = movimento desde a âncora) pelo resto da semana: esperar
rende `NAV·(1 − L·r2)` e o desconto de equilíbrio é `r2* ≈ d/L`.
Com hedge (long BTC/perp de `L·NAV`) ele trava o desconto menos
custo de hedge/capital; sem market maker comprometido nem resgate
contínuo, a banda é o que o capital disponível cobrar — não a taxa
de 0,10% do desenho. Difere da T23 (tranches do lote), da T30
(swing no lote) e da T37 (coorte no mint): aqui é o preço de saída
**entre** lotes, onde nenhuma das três atua.

## Variantes modeladas

Posição de US$ 90.000 na âncora; no momento da saída
`NAV_agora = 90.000·(1−r1)`. Saídas: **ESPERAR_LOTE** (resgata no
lote menos 0,10%; funding/settle do resto da semana omitidos,
<~0,14%), **VENDER_1/3/5** (desconto de 1%/3%/5% sobre o NAV —
grades de estresse sem fonte: não existe mercado secundário de
DOWN, M4), **VENDER_MM** (0,35% ilustrativo com market maker
comprometido/hedgeado, custo assumido e não cotado) e
**RESGATE_CONTINUO** (contrafactual: resgate imediato pelo NAV
menos 0,10%, sem o custo de coorte da T37).

## Números

- **O desconto é assimétrico no regime**: `r2*` para `d = 5%` é
  +1,63% após `r1 = +50%` (`L = 3x`), +4,90% na âncora (`L = 1x`)
  e **+14,71% após `r1 = −50%`** (`L = 0,333x`); para `d = 3%`:
  +0,97% / +2,90% / +8,71%. Ou seja: vender com desconto é seguro
  barato quando o DOWN está perdendo (alavancagem derivada alta) e
  caro quando ele está ganhando — justamente quando a demanda por
  realizar/sair tende a aparecer.
- **Custo condicional no plano**: após −50% e resto plano, esperar
  rende US$ 134.865,00; vender a 1%/3%/5% rende US$ 133.650,00 /
  US$ 130.950,00 / **US$ 128.250,00** (US$ 6.750,00 de desconto
  sobre o NAV de US$ 135.000,00). Na âncora plana: US$ 89.910,00
  contra US$ 85.500,00 a 5%.
- **Mas esperar é posição, não espera**: após +50% e mais +10%,
  esperar rende US$ 31.468,50 contra US$ 42.750,00 vendendo a 5%;
  após +10% e emboscada +90%, esperar rende **zero** contra
  US$ 76.950,00 a 5%. Na reversão completa (+50% depois −33,3%),
  esperar devolve US$ 89.910,00 e quem vendeu a 5% ficou com
  US$ 42.750,00 — o desconto vende a convexidade junto.
- **A banda estreita exige desenho, não esperança**: VENDER_MM
  (0,35%) fica a US$ 337,50 do resgate contínuo após −50%
  (US$ 134.527,50 vs US$ 134.865,00) e a US$ 6.277,50 acima do
  vender a 5%. A diferença entre 0,35% e 5% é a pergunta de
  desenho: quem se compromete a cotar, com que capital de hedge
  (`L·NAV` muda com `r1`) e a que preço — ou o resgate deixa de
  ser só no lote (T37) e a banda vira a taxa.

## Trade-off

A favor de tratar a banda no desenho: a promessa de liquidez
("resgate em BTC") é lida pelo holder como saída a qualquer hora;
se a saída real entre lotes custar 3–5% nos dias em que ele quer
sair, o desconto vira a manchete, não o NAV. Contra: market maker
comprometido custa (retainer/inventário/hedge) e pode sumir no
estresse justamente quando a banda importa; resgate contínuo
reabre o problema de coorte/`L_eff` da T37 e o custo de settle
fora do lote (M4). Não fazer nada também é uma escolha: declarar
que liquidez é semanal e o secundário é por conta e risco — honesto,
mas muda o comprador-alvo (T39: hedge rebalanceado precisa de
saída/ajuste previsível).

## Recomendação registrada (sem decidir)

Não prometer liquidez intra-época sem mecanismo: ou (a) declarar
saída só no lote e publicar a tabela `r2*` por regime como
educação do holder, ou (b) desenhar a banda — market maker
comprometido com desconto máximo cotado, ou resgate contínuo com
coorte (T37) — e precificar o custo no M4 antes de prometer.
Decidir junto com o pacote §10, a T23 e a T37.

## O que o responsável pelo projeto precisa decidir (Tese 40)

1. Liquidez prometida é só no lote semanal (com tabela de desconto
   publicada) ou intra-época também?
2. Se intra-época: market maker comprometido (quem, teto de
   desconto, quem paga o retainer) ou resgate contínuo com coorte
   (T37)?
3. Premium de mint entre lotes (simétrico, não tabelado) entra na
   mesma regra ou só o desconto de saída importa?
4. Medir antes: custo real de hedge/capital do arbitrador e
   frequência de saída forçada intra-época (M4/M9)?

## Ressalvas

Descontos de 1%/3%/5% e MM de 0,35% são grades sem fonte (nenhum
mercado secundário de DOWN existe — M4); caminhos `(r1, r2)` à mão
sem história real nem frequência de saída forçada (M9 — custo
condicional, não médio); funding/settle do resto da semana
omitidos no esperar (<~0,14%); arbitrador sem limite de capital,
sem risco de liquidação do hedge e sem desconto de liquidação do
próprio lote; premium simétrico não tabelado; morte só no
fechamento da época (fronteiras otimistas).
