# Tese 66 — Realimentação do fluxo: o vault negocia a favor do movimento

**Fonte:** `simulation/sim_t66_realimentacao_fluxo.py` +
`simulation/results_t66_realimentacao_fluxo.csv` (self-checks passam;
cenário 79 da simulação principal cruza os números). **Não é decisão
tomada.** Nada aplicado ao contrato.

## A pergunta

A T43 precificou o impacto de mercado como custo por trade. Ela não
precificou o laço: o delta do rebalanceamento é **pró-cíclico**. Se o
BTC sobe, o vault precisa **comprar** para cobrir parte do short; se
cai, precisa **vender** mais short. O próprio fluxo empurra o preço
na direção do movimento que o gerou — e o movimento maior exige um
delta maior. A pergunta: qual é o coeficiente desse fluxo, a partir
de que tamanho ele amplifica o movimento de forma material, e o que
isso faz com a fronteira de morte (+100%)?

## Modelo

O trade delta no rebalanceamento, em US$ ao preço novo, é exato:

```
|trade| = k · NAV0 · |r|
```

- **Desenho base (colateral BTC + short 2x): k = 4.** A quantidade do
  short vai de `2·NAV0/P0` para `2·NAV0·(2−x)/(x·P0)`, com
  `x = 1+r`; o delta em US$ é `4·NAV0·r`. Conferência: NAV0 =
  US$ 90.000, r = +50% → compra de cobertura de **US$ 180.000**
  (2x o NAV); r = −50% → venda de US$ 180.000; r = ±10% →
  US$ 36.000.
- **Pacote §10 (colateral USDC + short 1x): k = 2.** Os mesmos
  movimentos negociam US$ 90.000 / US$ 18.000. O pacote corta o
  coeficiente pela metade — um argumento a mais para ele que a T43
  não contava.

Impacto linear (grade ilustrativa, sem fonte no repo; medir é o M4):
negociar uma fração `φ` do ADV move o preço de `η·φ`, com
ADV = US$ 2 bi/dia (grade da T43) e `η = 0,05/0,10/0,20` (negociar
10% do ADV move 0,5%/1%/2%). O movimento total `r` satisfaz

```
r = r0 + η · k · NAV · r / ADV      →      r = r0 / (1 − g),
g = η · k · NAV / ADV,   amplificação A = 1/(1 − g)
```

onde `r0` é o movimento exógeno (sem o fluxo do vault). Três
consequências diretas: todo movimento é amplificado por `A`; o rally
exógeno que mata o vault (r = +100%) cai para `r0 = 1 − g`; e o
arrasto de volatilidade escala com `A²`. Em `g ≥ 1` o modelo linear
não tem ponto fixo — isso é **quebra do modelo** (cascata até o NAV
zerar, liquidar ou o fluxo parar), não preço infinito.

## Números medidos

Amplificação `A` a `η = 0,10`, desenho base (pacote §10 entre
parênteses):

| NAV | A base | A pacote §10 |
|---|---:|---:|
| US$ 90 mil | 1,0000 | 1,0000 |
| US$ 9 mi | 1,0018 | 1,0009 |
| US$ 90 mi | 1,0183 | 1,0091 |
| US$ 900 mi | **1,2195** | 1,0989 |

- **Sensibilidade a η** (NAV US$ 900 mi, base): A = 1,0989 a
  η = 0,05; 1,2195 a η = 0,10; **1,5625** a η = 0,20.
- **NAV crítico** (g = 1, η = 0,10): US$ 5 bi no base, US$ 10 bi no
  pacote. Longe — mas o dano material chega muito antes.
- **Tetos por orçamento de amplificação** (η = 0,10): A ≤ 1,01 pede
  NAV ≤ **US$ 49,5 mi** (base) / US$ 99,0 mi (pacote); A ≤ 1,05 pede
  NAV ≤ **US$ 238,1 mi** / US$ 476,2 mi.
- **Fronteira de morte encurtada:** a NAV US$ 900 mi, η = 0,10, um
  rally exógeno de **+82%** já é amplificado até +100% e mata o
  vault (pacote: +91%). A US$ 90 mi o efeito é pequeno (+98,2% /
  +99,1%), mas não é zero.
- **Arrasto:** A² = 1,0370 a US$ 90 mi e **1,4872** a US$ 900 mi
  (η = 0,10, base) — o decay de volatilidade fica ~49% pior só pela
  realimentação, antes de qualquer taxa.
- **Fatiar a execução** (NAV US$ 900 mi, η = 0,10, base): se o
  impacto decair totalmente entre fatias, 2/5/10 fatias levam A de
  1,2195 para 1,0989 / 1,0373 / 1,0183. Se o impacto for permanente,
  fatiar não ganha nada — os dois limites estão declarados, nenhum
  foi medido. Fatiar também atrasa o hedge (exposição deriva durante
  a execução) e torna o fluxo mais previsível (T31).
- **Livro em estresse** (ADV/4, η = 0,20, base): A = 1,1682 já a
  NAV US$ 90 mi, e a US$ 900 mi g = 1,44 — sem ponto fixo no modelo
  linear. O teto A ≤ 1,05 nesse estresse cai para ~US$ 29,8 mi.
  Liquidez some exatamente quando o movimento é grande: o g de
  estresse, não o g médio, é o que morde.

## Leitura

Nas grades centrais, o teto da T43 (impacto come o funding a
~US$ 24,5 mi) **amarra antes** do teto de realimentação A ≤ 1,01
(US$ 49,5 mi). Ou seja: em condições normais, a realimentação não é
o limite que manda — ela é o limite de **cauda**: encurta a fronteira
de morte, piora o arrasto com A² e explode no livro fino, quando ADV
cai e η sobe ao mesmo tempo. E o teto do próprio vault não teto o
agregado: outros produtos inversos/alavancados negociam na mesma
direção no mesmo instante, e o `g` relevante é o da soma. O pacote
§10 (k = 2) dobra todos os tetos desta tese — mais um dividendo do
colateral em USDC que não estava contado.

## Trade-offs

- **Teto de NAV por orçamento de amplificação** (ex.: A ≤ 1,01 no g
  de estresse, não no médio): protege a cauda, mas fecha o mint
  (custo já precificado na T43) e exige medir η/ADV por venue (M4).
- **Execução fatiada/TWAP do delta:** ganha só se o impacto decair;
  custa atraso de hedge e previsibilidade (T31). Delta-only (ajustar
  só o delta, sem fechar/reabrir o nocional cheio) evita o fluxo
  bruto duplicado — requisito do adapter, não opção.
- **Rebalancear mais cedo (limiar de 5% do keeper):** reparte o fluxo
  em passos menores, mas o total é o mesmo se o impacto for
  permanente; ajuda só no limite de decaimento.
- **Declarar sem mudar:** o produto promete −1x do movimento
  exógeno, mas entrega −1x do movimento amplificado pelo próprio
  fluxo — a diferença é do detentor, sem aviso.

## O que decidir

1. O teto de mint (T43) passa a ser declarado também como orçamento
   de amplificação — A máximo de quanto, medido no g médio ou no g
   de estresse?
2. Execução do delta fatiada é requisito do adapter (com atraso de
   hedge declarado), ou execução única com o A declarado?
3. Delta-only é obrigatório no adapter real (nunca fechar/reabrir o
   nocional cheio como ordens de mercado separadas)?
4. O agregado importa: se outros produtos somarem fluxo na mesma
   direção, o vault reduz o próprio teto — ou declara que não
   controla o g total?

Decidir junto com o pacote §10, a T31, a T35 e a T43.

## Ressalvas

η e ADV são grades ilustrativas sem fonte (medir impacto e ADV da
venue é o M4); impacto linear é a forma mais simples — a lei da raiz
quadrada da T43 daria outra curva de A(NAV), provavelmente mais
suave em NAV grande e mais dura em NAV pequeno; modelo de um
rebalanceamento só, sem mint/resgate simultâneos (resgate após crash
compra cobertura contra quem fica — fluxo adicional não modelado);
agregado de outros produtos fora; fatiamento entre os limites de
decaimento total e impacto permanente, sem medição; caminhos à mão,
sem série real (M9).
