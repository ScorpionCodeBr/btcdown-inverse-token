# Tese 33 — Recapitalização contingente (capital standby): a fronteira precisa ser terminal?

**Data:** 2026-12-11 (rodada horária das 22:36 -03) · **Estado:** tese
preparada para decisão, nada adotado · **Simulação:**
`simulation/sim_t33_recap.py` → `simulation/results_t33_recap.csv`
(self-checks passam) · Cenário 46 da simulação principal cruza os
números.

## A premissa questionada

No pacote §10 (colateral USDC, short 1x, lote semanal) uma alta
intra-semana de +100% zera o NAV e o token morre — convenção
terminal dos cenários 20–22 e 45. As defesas já medidas mexem na
exposição (Tese 7 desalavanca, T26 banda reancora, T23 tranches)
ou na moeda da margem (T32). A T33 não mexe na posição: capital
standby pré-comprometido em escrow injeta caixa como margem
quando a equity cai a 25% da âncora semanal (preço +75% na
semana, pacote 1x), restaurando a equity a 100% da âncora, e
recebe DOWN recém-emitido. O short **não** é redimensionado até
o lote semanal seguinte.

## A aritmética que decide

Com âncora `E_a`, equity ao preço relativo `x` é `E_a·(2−x)`.
Injetar `0,75·E_a` no gatilho (`x = 1,75`) dá
`E(x) = E_a·(2−x) + 0,75·E_a`, que zera em `x = 2,75`: a fronteira
da semana estende de +100% para **+175%** sem tocar no short, e o
delta original é preservado. O preço disso: até o lote seguinte
a alavancagem sobre a equity restaurada é 1,75x — a promessa −1x
fica suspensa na semana do gatilho, na direção oposta à da
Tese 7 (que reduz).

O número que decide é **por token do holder original** (900
DOWN), não o NAV total: injeção a preço justo dilui a fração de
quem já estava, não o preço — não cria valor, só compra
sobrevivência e delta. E a régua honesta é a BANDA75 (reancorar
intra-semana a +75%, família T26, sem capital novo): qualquer
recap que redimensione o short no gatilho reproduz a banda menos
taxa e desconto. O recap só se distingue por **não** redimensionar.

## Mecânica modelada

Semanal, NAV0 = US$ 90.000, 900 DOWN a US$ 100, 52 semanas,
funding +5,6%/ano sobre o nocional 1x, settle maker 0,03%/semana
(convenção das T20–T32). Cada semana é (fechamento, pico
intra-semana), pico antes do fechamento. Gatilho com equity a
25% da âncora; injeção de `0,75·E_a` por disparo, teto total de
US$ 90.000 (1x NAV0); segundo disparo na mesma semana se a equity
voltar a 25% da âncora (+150% após a primeira injeção).
Liquidação terminal se a equity zerar no pico sem teto restante.

- **PACOTE**: §10 sem defesa intra-semana (plano US$ 93.708,98).
- **BANDA75**: reancora a +75%, custo extra de settle por disparo.
- **RECAP_JUSTO**: standby com taxa de compromisso ilustrativa de
  2%/ano sobre o teto (paga toda semana, usada ou não), emissão
  ao NAV/token do gatilho.
- **RECAP_DESC20**: idem, emissão com 20% de desconto — o preço
  que capital de resgate cobra. Grade ilustrativa, não cotação.

## Números (valor final dos 900 DOWN originais)

- **Sem gatilho, o standby é só custo**: plano RECAP US$ 91.872,85
  vs pacote/banda US$ 93.708,98 (arrasto de US$ 1.836,13/ano nas
  grades); volátil, crash, rally lento e até emboscada de +74%
  (logo abaixo do gatilho) pagam a taxa e não recebem nada.
- **Continuação: a banda vence o recap em todo caminho.** +90%:
  banda US$ 21.490,57 vs justo US$ 19.457,91, desc20 US$ 16.385,61
  (pacote US$ 9.461,65). +120%: banda US$ 17.479,99 vs justo
  US$ 12.437,30 (pacote zero). +90% e depois crash: banda
  US$ 74.096,97 vs justo US$ 68.086,96. Preservar o delta é
  alavancagem contra quem continua subindo.
- **Reversão: é o único caminho em que o recap vence.** Spike
  intra-semana de +120% que reverte ao plano: justo
  US$ 40.519,74, desc20 US$ 34.121,88, banda US$ 33.522,29,
  pacote zero. O delta preservado captura a volta inteira; a
  banda reancorou no topo e captura só parte.
- **O teto é finito e a banda não**: +200% (fechamento ou spike)
  consome os US$ 90.000 inteiros em dois disparos e o recap morre
  igual ao pacote (equity no pico exatamente zero); a banda
  sobrevive com US$ 6.785,13 no fechamento e US$ 33.522,29 no
  spike. Duas emboscadas de +90% esgotam o teto (US$ 67.500 +
  US$ 22.500 parcial) e deixam o justo em US$ 3.403,71 vs banda
  US$ 4.928,50.
- **Quem é o standby?** Ele injeta US$ 67.500 no gatilho e recebe
  2.700 DOWN (justo) ou 3.375 (desc20). No +90% esses tokens
  valem US$ 58.373,73/US$ 61.446,04 no fim do ano; no spike que
  reverte, US$ 121.559,22/US$ 127.957,05; no +200%, zero. Ou seja:
  o standby não vende seguro neutro — compra DOWN em distress,
  uma aposta direcional de reversão. A taxa de 2%/ano
  (US$ 1.800/ano sobre o teto) não precifica essa cauda em
  nenhum dos caminhos; se o mercado existir, taxa e desconto
  reais serão piores para o holder do que as grades.

## Trade-off

A favor: sobrevive ao spike que mata o pacote sem forçar compra
de volta do short no meio do spike (execução em estresse, T31 —
a injeção é transferência de caixa, não trade); preserva tamanho
do vault/franquia e a liquidez do token; na reversão devolve
mais ao holder do que qualquer defesa que desalavanca.

Contra: para o holder, é dominado pela banda em toda continuação
e só vence na reversão — ou seja, é uma aposta de reversão
embutida, não proteção; cobra taxa em todos os anos sem gatilho;
o teto finito morre no evento maior que +175%/semana (ou no
segundo evento), justamente onde a proteção era o argumento;
suspende o −1x para 1,75x na semana do gatilho; e depende de um
provedor que hoje não existe para este vault, cujo preço real
(taxa/desconto) e cuja identidade (holder, fundo, DAO — conflito
de interesse e substância jurídica) não estão cotados nem
desenhados. Gap de preço além da fronteira entre blocos e
latência do keeper também não estão modelados: a injeção
"instantânea no gatilho" é hipótese.

## Recomendação registrada (sem decidir)

Não adotar como defesa do holder: a banda larga da T26 compra a
mesma sobrevivência sem taxa, sem teto e sem provedor, e vence
em toda continuação. O recap só volta à mesa se o argumento for
franquia/execução (não forçar buyback em spike, não zerar o
token) **e** houver provedor standby cotado de verdade — aí
taxa, desconto, teto e gatilho se decidem com a cotação, junto
com o pacote §10, a T26 e a Tese 7. Como desenho de produto, o
nome honesto seria "DOWN com recapitalização contingente", não
−1x puro.

## O que o responsável pelo projeto precisa decidir (Tese 33)

1. A defesa intra-semana é para o holder (banda T26 domina) ou
   para a franquia/execução (único argumento do recap)?
2. Suspender o −1x para 1,75x na semana do gatilho é aceitável
   em alguma série nomeada, ou exposição é inegociável (mesma
   pergunta das Teses 7/21/29, direção oposta)?
3. Cotar provedor standby real antes de arquivar, ou as grades
   bastam dado que mesmo nelas a banda domina?
4. Se um dia entrar: teto/gatilho/desconto como parâmetros de
   quem — governança, provedor, ou regra fixa no contrato?

## Ressalvas

Taxa de compromisso (2%/ano), desconto (20%), teto (1x NAV0) e
gatilho (25% da âncora) são grades a priori sem fonte; nenhum
provedor standby foi cotado. Injeção instantânea assume escrow
on-chain e keeper perfeito; margem de manutenção da venue
ignorada (fronteiras otimistas, C1); funding constante (M8) e,
na semana do gatilho, aproximado sobre a âncora; caminhos à mão
sem história real (M9 — frequência de semanas de +75% e de
spikes que revertem não medida, e é ela que decide banda vs
recap); mint/resgate na semana do gatilho e substância jurídica
do standby não desenhados.
