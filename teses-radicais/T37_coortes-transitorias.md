# Tese 37 — Coortes transitórias: quem entra no meio da época compra −1x?

**Fonte:** `simulation/sim_t37_coortes.py` +
`simulation/results_t37_coortes.csv` (self-checks passam; cenário 50
da simulação principal cruza os números). **Não é decisão tomada.**

## A premissa questionada

Um único DOWN fungível, uma única âncora para todos. O pacote §10
resolve com lote semanal (mint/resgate só na reâncora), mas qualquer
mint contínuo entrega ao entrante a alavancagem derivada da época,
não −1x — é a lacuna que T17, T23, T35 e T36 registram como
"mint/resgate com `L ≠ 1` não modelado (coortes)". Se o BTC já subiu
`r1` desde a âncora, o incumbente tem equity `E1 = 90.000·(1−r1)` e
`L = (1+r1)/(1−r1)` (+50% → 3x; −50% → 0,333x). O entrante de
US$ 90.000 no token fungível (o vault abre short novo só para o
dinheiro novo) compra a média ponderada
`L_eff = (q_old·P1 + 90.000)/(E1 + 90.000)` — e de quebra dilui o
`L` do incumbente em direção a 1x sem ele pedir.

A saída fora da caixa não é série vintage permanente (fragmenta a
liquidez para sempre): é a **coorte transitória** — âncora própria
desde a entrada, −1x exato, que se funde ao token fungível na
reâncora seguinte, quando todas as âncoras coincidem. A fragmentação
dura no máximo uma época. Coortes da mesma época compartilham um
único ajuste de short (soma dos aportes); o que é por coorte é
contabilidade, não trade na venue.

## Variantes modeladas

Entrante põe US$ 90.000 após o movimento `r1` da época; segue `r2`
até o fim da época; depois 50 semanas planas com reâncora semanal
(funding +5,6%/ano sobre o nocional, settle maker 0,03% em cada
reâncora — convenção das T20–T36). Métrica: valor final do aporte.

- **FUNGIVEL** — mint contínuo no token único, claim pro-rata.
- **TRANSITORIA** — coorte com âncora própria, funde na reâncora;
  custo de settle extra 0,03% sobre o aporte + US$ 5 fixos por
  coorte (grade da T27, não cotação).
- **LOTE** — espera a reâncora (pacote §10): caixa parado durante
  `r2`, entra −1x no lote (US$ 93.563,54 em todo caminho).
- **VINTAGE** — coorte permanente sem custo modelado: teto teórico
  da transitória.

## Números

- **Após alta, o entrante fungível compra alavancagem que não
  pediu**: `r1 = +50%` → `L_eff = 1,667x`. Se continua +50%:
  FUNGIVEL US$ 15.757,18 vs TRANSITORIA US$ 46.851,83 (o −1x
  prometido). Se reverte −33,3%: FUNGIVEL US$ 145.667,55 vs
  US$ 124.770,34 — o excesso de exposição paga na reversão. Não é
  perda esperada, é outro produto vendido com o mesmo nome.
- **Após queda, compra hedge de menos — justamente quando a demanda
  por proteção aparece**: `r1 = −50%` → `L_eff = 0,6x`. Continuação
  −50%: FUNGIVEL US$ 121.656,56 vs TRANSITORIA US$ 140.354,04.
  Rebote +90%: FUNGIVEL US$ 43.086,77 vs US$ 9.450,95 — a diluição
  protege o entrante do rebote que o −1x exato sofreria. Seleção
  adversa nos dois sentidos: quem entra após crash recebe 0,6x de
  hedge; quem entra após rally recebe 1,667x de aposta.
- **Movimento pequeno já morde na emboscada**: `r1 = +10%`
  (`L_eff = 1,105x`) e `r2 = +90%`: FUNGIVEL US$ 603,66 vs
  TRANSITORIA US$ 9.450,95. E `r1 = −10%`/`r2 = −10%`: US$ 102.089,36
  vs US$ 102.953,16 — perto, porque `L_eff = 0,905x` está perto de 1.
- **O incumbente também é transferido sem consentir**: no fungível,
  a entrada alheia resgata o incumbente no +50%/+50% (US$ 7.878,59
  vs US$ 0,00 intocado — a diluição para 1,667x salva quem estava a
  3x) e na emboscada (US$ 543,29 vs zero), mas cobra na reversão
  (US$ 72.833,78 vs US$ 93.686,61) e no rebote (US$ 64.630,16 vs
  US$ 98.262,62). Na transitória/lote o incumbente é intocado por
  construção. Mint contínuo fungível é transferência entre coortes
  nos dois sentidos, decidida pelo relógio de quem entra.
- **O custo da transitória é pequeno na escala modelada e é de
  escala, não de desenho**: VINTAGE − TRANSITORIA ≈ US$ 36–50 sobre
  US$ 90.000 (0,03% + US$ 5). Num aporte de US$ 900, os US$ 5 fixos
  já são 0,56% — o parâmetro que decide é o mint mínimo, não a
  fórmula. Entrada plana (`r1 = 0`) confirma a identidade: FUNGIVEL
  = VINTAGE ao centavo (US$ 102.989,78).

## Trade-off

A favor da transitória se houver mint contínuo: −1x exato desde a
entrada, incumbente intocado, fragmentação limitada a uma época e
conversão na reâncora por razão de NAV (âncoras coincidem, sem
preço discricionário). Contra: contabilidade por coorte no contrato
(receipt/tranche transferível durante a época? resgate no meio da
época sai pela coorte ou espera a fusão?), mint mínimo imposto pelo
custo fixo, e mais uma superfície para a reconciliação da Tese 4
(nocional agregado vs soma das coortes). O LOTE continua sendo a
resposta honesta sem complexidade nova — ao preço de não ser mint
contínuo (perde o `r2` inteiro: US$ 93.563,54 tanto no crash quanto
no rebote). Difere da T23: lá as tranches são do relógio e o mint
diário compra `L_eff ≠ 1` do agregado; aqui a coorte é do entrante
e compra −1x exato.

## Recomendação registrada (sem decidir)

Pacote §10 com lote intocado. Se mint contínuo virar requisito de
produto (contra a T23), coorte transitória com fusão na reâncora é
a forma que mantém a promessa −1x — nunca mint fungível silencioso
com `L_eff` derivado, que vende exposição diferente com o mesmo
nome e transfere entre coortes. Decidir junto com o pacote §10, a
T23 (mint diário) e a Tese 4 (reconciliação do nocional agregado).

## O que o responsável pelo projeto precisa decidir (Tese 37)

1. Mint contínuo é requisito, ou lote semanal (pacote §10) basta?
2. Se contínuo: coorte transitória com fusão na reâncora, ou
   `L_eff` fungível declarado no preço/nome?
3. Receipt da coorte transferível e resgatável no meio da época, ou
   só funde/resgata na reâncora?
4. Mint mínimo a partir do custo fixo por coorte (medir no M4)?

## Ressalvas

Caminhos à mão sem história real (M9 — a distribuição de `r1` no
momento em que as pessoas de fato entram decide o tamanho; seleção
adversa é hipótese de comportamento, não medição); aporte único de
US$ 90.000 igual ao NAV inicial (aportes menores diluem menos e
sofrem mais o custo fixo); funding constante (M8); morte só no fim
da época (fronteiras otimistas, pico intra-época fora); custo fixo
de US$ 5 e settle extra de 0,03% são grades sem fonte (M4);
liquidez secundária do receipt e substância jurídica da coorte não
modeladas; resgate no meio da época fora do modelo.
