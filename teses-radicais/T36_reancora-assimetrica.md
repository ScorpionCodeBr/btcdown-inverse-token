# Tese 36 — Reâncora assimétrica: reancorar nos dois sentidos é necessário?

**Fonte:** `simulation/sim_t36_assimetrica.py` +
`simulation/results_t36_assimetrica.csv` (self-checks passam; cenário 49
da simulação principal cruza os números). **Não é decisão tomada.**

## A premissa questionada

O pacote §10 reancora toda semana, restaurando `L = 1x` tanto depois de
ganhar (BTC cai, NAV sobe, `q` aumenta) quanto depois de perder (BTC
sobe, NAV cai, `q` diminui). Os dois sentidos não são simétricos em
risco. Reancorar depois de perder é o que mantém a fronteira de morte a
+100% da semana seguinte. Reancorar depois de ganhar é o que faz o ganho
compor — e o que expõe o NAV inteiro ao rebote. Se `q` congela depois de
uma queda de −50%, `L` cai para 0,333x (nocional US$ 45 mil sobre NAV de
US$ 135 mil) e a fronteira vai a +300% desde o fundo. Se `q` congela
depois de uma alta, `L > 1` e a fronteira encolhe — é a deriva da falha
do keeper (T35), só que escolhida.

## Variantes modeladas

NAV0 US$ 90.000, 52 semanas, funding +5,6%/ano sobre o nocional no
início da semana, settle maker 0,03% em cada reâncora (convenção das
T20–T35; SIMETRICO reproduz o pacote, plano US$ 93.708,98).

- **SIMETRICO** — reancora toda semana (régua, pacote §10).
- **SO_ALTA** — reancora só depois de semana de alta do BTC (`r > 0`):
  desalavanca sempre, realavanca nunca.
- **SO_QUEDA** — reancora só depois de semana de queda (`r < 0`): trava
  o ganho e realavanca; depois de perder, `L` deriva sem teto.
- **ALTA_OU_4SEM** — SO_ALTA com reâncora forçada a cada 4 semanas sem
  reâncora (teto para a deriva de `L` para baixo).
- **LIMIAR** — reancora só se `r > +5%` ou `r < −8%` na semana, sem
  teto de tempo.

## Números

- **SO_ALTA apaga quase todo o decay e metade do crash**: volátil
  US$ 92.498,78 vs SIMETRICO US$ 58.200,46; oscilação ±7% US$ 93.411,41
  vs US$ 73.799,63 — mas crash −10%×13 US$ 158.806,90 vs US$ 323.097,62
  e queda lenta −2%×52 US$ 151.673,85 vs US$ 262.128,12. Não é eficiência:
  é exposição menor depois da primeira queda (família T17/T35 — alvo
  mais longo disfarçado), agora com sinal: só encolhe.
- **SO_ALTA preserva a defesa contra alta**: +50%/+50% US$ 23.799,54
  (acima do SIMETRICO, por economizar settles), emboscada +10%/+90%
  US$ 8.633,25, rally lento +2%×52 idêntico ao SIMETRICO
  (US$ 32.812,03 — reancora toda semana). E o rebote −50%/+90% vira
  US$ 99.711,77 vs US$ 14.187,39: o ganho travado pela não-realavancagem
  sobrevive à volta.
- **SO_QUEDA é o espelho mortal**: crash US$ 326.623,53 e reversão
  +50%/−33,3% US$ 95.073,02 (melhor da tabela nos dois), mas zero no
  +50%/+50%, zero na emboscada e zero no rally lento +2%×52 — nunca
  reancora em alta, então morre por composição de semanas comuns,
  exatamente o MISS1 crônico da T35. Arquivável por construção.
- **ALTA_OU_4SEM compra de volta parte do crash**: US$ 251.768,07 no
  crash (= atraso4 da T35, identidade do self-check) e US$ 249.185,92 na
  queda lenta, mantendo volátil e rebote do SO_ALTA
  (US$ 92.498,78 / US$ 99.481,67). O teto de 4 semanas é o parâmetro que
  troca decay por composição — de novo a régua da T17, agora assimétrica.
- **LIMIAR mostra que limiar sem teto de tempo não basta**: captura o
  crash (US$ 326.623,53, reancora a cada −10%) mas morre no rally lento
  (+2% nunca dispara o +5%; acumulado +180% mata), volta ao decay cheio
  no volátil (US$ 58.200,46 = SIMETRICO, os dois gatilhos disparam) e
  perde o rebote (US$ 14.381,88 — realavancou depois do −50%). Limiar
  assimétrico sem relógio é SO_QUEDA com atraso nas altas pequenas.

## Trade-off

A favor do SO_ALTA/ALTA_OU_4SEM como série nomeada ("DOWN defensivo",
não o −1x semanal): fronteira sempre ≥ +100% e crescente depois de
ganhos, decay muito menor, rebote sobrevivível, menos settles. Contra:
depois de ganhar o produto deixa de ser −1x (`L` 0,333x após −50%, e
quem faz mint nesse estado compra exposição menor pelo preço cheio de
NAV — coortes com exposições diferentes no mesmo token); o payoff do
crash, que é a razão de existir do DOWN, cai pela metade sem teto de
tempo; e a escolha entre simétrico e assimétrico é aposta de regime
(tendência de queda vs reversão), não melhoria — nos caminhos de
tendência o SIMETRICO ganha por ~2x, nos de reversão perde por ~7x.
SO_QUEDA e LIMIAR sem teto morrem em rally lento: não são produtos, são
a falha da T35 com nome.

## Recomendação registrada (sem decidir)

Não tocar o pacote §10 (simétrico) por causa disto. Se houver série
defensiva nomeada, SO_ALTA com teto de tempo (ALTA_OU_4SEM ou teto a
medir no M9) é a forma honesta — rotulada como exposição decrescente
após ganhos, nunca como −1x. Arquivar SO_QUEDA e limiar sem teto de
tempo. Decidir junto com o pacote §10, a T17 (alvo longo) e a Tese 7
(desalavancagem): as três mexem em `L` ao longo do tempo e não podem
ser combinadas sem um modelo único de `L(t)`.

## O que o responsável pelo projeto precisa decidir (Tese 36)

1. Série defensiva assimétrica (SO_ALTA com teto) interessa como produto
   nomeado, ou −1x simétrico ou nada?
2. Se sim: teto de tempo (4 semanas?) medido no M9 antes de fixar, e
   mint com `L < 1` precifica como (NAV puro, fila até reancorar, série
   nova)?
3. SO_QUEDA e limiar sem teto de tempo arquivados (morrem no rally
   lento +2%×52)?
4. Combinar com T17/Tese 7 num modelo único de `L(t)` antes de qualquer
   desenho, ou cada tese segue separada?

## Ressalvas

Caminhos à mão sem história real (M9 — a frequência tendência vs
reversão decide o sinal; aqui os dois regimes aparecem por construção);
funding constante (M8) e sobre nocional congelado, o que premia não
reancorar no plano (US$ 95.040,00 sem nenhum settle); morte só no
fechamento semanal (fronteiras otimistas, pico intra-semana fora);
mint/resgate com `L ≠ 1` não modelado (coortes); limiares +5%/−8% e teto
de 4 semanas a priori, sem busca em grade; settle só na reâncora (trade
parcial de ajuste de `q` no mint/resgate fora do modelo).
