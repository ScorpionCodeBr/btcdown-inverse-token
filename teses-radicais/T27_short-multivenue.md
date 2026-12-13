# Tese 27 — Short dividido entre venues: a premissa da venue única

**Data:** 2026-12-11 (rodada horária das 16:36 -03) · **Estado:** tese
preparada para decisão, nada adotado · **Simulação:**
`simulation/sim_t27_multivenue.py` → `simulation/results_t27_multivenue.csv`
(self-checks passam) · Cenário 40 da simulação principal cruza os números.

## A premissa questionada

O pacote §10 executa o short inteiro numa venue só — GMX ou
Hyperliquid, a decidir na Tese 4. Toda a análise até aqui precifica
preço, funding e decay; quase nada precifica a venue sumir. Se ela
falhar, congelar saques ou socializar perdas, o NAV inteiro está lá
dentro. A T27 divide o short em fatias iguais entre 2 ou 4 venues
independentes, cada uma com margem segregada (cross-margin entre
venues não existe). Não muda alvo, cadência nem promessa — muda
quantas contrapartes podem matar o produto de uma vez.

## Mecânica modelada

Pacote §10 (USDC, short 1x, maker 0,03%/liquidação semanal, funding
5,6%/ano pro-rata sobre o NAV da âncora), NAV0 = US$ 90.000, 52
semanas. Variantes: **ÚNICA** (1 venue), **DIV-50** (2×50%), **DIV-4**
(4×25%), mais **DIV-50-C/DIV-4-C** com custo fixo ilustrativo de
US$ 5/venue/semana (keeper/gás/reconciliação por venue — grade
ilustrativa, não cotação; o custo fixo real segue não medido, M4).
Eventos: falha total de uma venue, falha com recuperação de 50% da
fatia, falha sistêmica (todas), e halt de 4 semanas de uma venue
(não liquida nem reancora; funding acumula e liquida na retomada; se
o acumulado da época cruzar +100%, a fatia morre — fronteira
otimista do pacote 1x).

## Números verificados (US$)

| caminho | única | div-50 | div-4 | div-50-c | div-4-c |
|---|---:|---:|---:|---:|---:|
| Plano 52 sem | 93.708,98 | 93.708,98 | 93.708,98 | 93.178,54 | 92.648,10 |
| Lateral volátil +10%/−9,09% | 58.200,46 | 58.200,46 | 58.200,46 | 57.755,96 | 57.311,45 |
| Crash −10%/sem ×13 | 323.097,62 | 323.097,62 | 323.097,62 | 322.447,79 | 321.797,95 |
| Plano, 1 venue falha (sem. 27) | 0,00 | 46.854,49 | 70.281,73 | 46.589,27 | 69.486,08 |
| Plano, 1 venue falha (sem. 1) | 0,00 | 46.854,49 | 70.281,73 | 46.589,27 | 69.486,08 |
| Plano, recuperação de 50% | 46.854,49 | 70.281,73 | 81.995,35 | 69.818,27 | 81.001,46 |
| Crash, 1 venue falha (sem. 14) | 0,00 | 161.548,81 | 242.323,22 | 161.223,89 | 241.348,46 |
| Plano, falha sistêmica | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 |
| Halt 4 sem em rally +10%/sem | 50.511,64 | 56.011,75 | 58.761,81 | 55.505,01 | 57.730,46 |
| Halt 4 sem em crash −10%/sem | 125.912,42 | 131.529,03 | 134.337,33 | 131.016,04 | 133.287,25 |
| Halt + emboscada +60%/+60% | 0,00 | 7.520,94 | 11.281,41 | 7.258,84 | 10.495,11 |

Probabilidade (p = falha total anual por venue, independente —
**grade ilustrativa, não estimativa**; ninguém mediu p):

| p | perda esperada (qualquer divisão) | P(perda total) única/div-50/div-4 | P(alguma perda) única/div-50/div-4 |
|---:|---:|---:|---:|
| 0,5% | 0,50% do NAV | 0,50% / 0,0025% / ~0 | 0,50% / 1,00% / 1,99% |
| 1% | 1,00% do NAV | 1,00% / 0,0100% / ~0 | 1,00% / 1,99% / 3,94% |
| 2% | 2,00% do NAV | 2,00% / 0,0400% / ~0 | 2,00% / 3,96% / 7,76% |

## Leitura honesta

1. **Dividir não compra retorno médio — compra severidade.** Com
   venues independentes e mesmo p, a perda esperada é p do NAV para
   qualquer divisão (linearidade): a tabela de caminhos sem falha é
   idêntica ao centavo, e com custo fixo a média fica estritamente
   pior (US$ 265,22/ano por venue extra neste NAV, na grade
   ilustrativa). O que cai é a probabilidade de morrer num evento
   só: a p=1%, P(perda total) vai de 1% para 0,01% (DIV-50). O que
   sobe é a frequência de *alguma* perda: 1% → 1,99% → 3,94%.
   Quem vende DIV-50 como "mais seguro" sem dizer as duas metades
   está escondendo metade da aritmética.
2. **O momento da falha não importa (sem custo fixo).** Falha na
   semana 1 ou na 27 dá o mesmo NAV final ao centavo — a aritmética
   proporcional é invariante de escala, e o rendimento da fatia
   morta some com ela. O que importa é o tamanho da fatia e o
   caminho das sobreviventes: falha depois do crash destrói
   US$ 161.548,81 de valor na DIV-50 (metade de 323.097,62), não
   metade do NAV inicial. Exposição a venue cresce com o sucesso do
   produto.
3. **Halt é o evento que a divisão amortece sem precisar de
   falência.** Venue congelada por 4 semanas não reancora: no rally
   +10%/sem a ÚNICA entrega US$ 50.511,64 contra US$ 61.511,87 sem
   halt; a DIV-50, US$ 56.011,75. Na emboscada dupla (+60%/+60%) a
   fatia congelada cruza +100% acumulado e morre — ÚNICA zera,
   DIV-50 guarda US$ 7.520,94, DIV-4 US$ 11.281,41 (sem halt seriam
   US$ 15.041,88). Halt em crash também custa (não compõe:
   US$ 125.912,42 vs US$ 137.145,63), simétrico.
4. **Correlação é o limite.** Falha sistêmica (oracle, USDC, chain,
   regulação atingindo todas) zera qualquer divisão. DIV-4 só
   domina DIV-50 se as 4 venues forem de fato independentes — 4
   frontends sobre a mesma infraestrutura são DIV-50 com custo de
   DIV-4. E funding difere por venue na prática (M8): a fatia na
   venue de funding pior deriva para baixo e o rebalanceamento
   entre fatias vira outro keeper.
5. **O custo fixo decide pelo tamanho.** US$ 5/semana/venue é
   0,29%/ano do NAV0 por venue extra — caro a US$ 90 mil, ruído a
   US$ 9 milhões (0,003%/ano). A divisão é uma decisão de escala:
   abaixo de algum NAV, o seguro custa mais que qualquer p
   plausível em média; acima, recusar dividir é aceitar P(perda
   total) = p de graça. O limiar depende do custo fixo real (M4) e
   do critério — média ou sobrevivência.

## Trade-offs e implicações para a Fase 2

- A favor: único desenho até aqui que sobrevive à morte de uma
  contraparte sem mudar a promessa −1x; combinável com pacote §10,
  T23 (tranches × venues) e T26; custo proporcional zero.
- Contra: 2–4 adapters, keepers e reconciliações (Tese 4
  multiplicada por venue, cada uma com seu modo de falha
  assíncrono); mint/resgate com fatia morta ou congelada não
  desenhado (resgate parcial? fila?); margem segregada perde
  cross-margin — fatias liquidam separadas, sem compensação entre
  venues; mais venues = mais superfície operacional e mais eventos
  menores para explicar ao detentor.

## Perguntas de decisão

1. Critério é perda esperada (venue única vence) ou sobrevivência a
   um evento (dividir vence)? A partir de que NAV o custo fixo por
   venue vira ruído aceitável?
2. Se dividir: 2 venues ou 4? Independência real entre quais pares
   (chain, oracle, stablecoin, jurisdição)?
3. Fatia morta/congelada: resgate paga só a parte viva, espera a
   recuperação, ou o fundo de seguro cobre a diferença?
4. Medir o custo fixo real por venue (keeper/gás/reconciliação, M4)
   antes de decidir — e o diferencial de funding entre venues (M8)?

## Ressalvas

Caminhos à mão, sem história real (M9); funding constante e igual
nas venues (M8 — diferencial real não medido); fronteira otimista;
falha = perda instantânea da fatia, sem processo de
recuperação/fila (50% é um ponto de grade, não um caso real); p é
grade ilustrativa, não estimativa de probabilidade de falha de
venue alguma; custo fixo de US$ 5/semana ilustrativo; halt sem
custo além do não-reancorar; adapters/reconciliação por venue e
mint/resgate com fatia morta não desenhados.
