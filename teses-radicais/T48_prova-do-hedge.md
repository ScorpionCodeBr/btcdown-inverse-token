# Tese 48 — Prova do hedge: o NAV pressupõe um short que ninguém conferiu?

**Fonte:** `simulation/sim_t48_prova_hedge.py` +
`simulation/results_t48_prova_hedge.csv` (self-checks passam;
cenário 61 da simulação principal cruza os números). **Não é
decisão tomada.**

## A premissa questionada

O short existe porque o desenho diz que existe. No pacote §10
(USDC + short 1x em perp) o colateral é visível, mas a posição
na venue pode não ser: se a venue é fora da cadeia — ou a
leitura dela depende da API de quem opera — o NAV publicado é
uma afirmação, não um fato verificável. As teses anteriores
precificam o short existindo e falhando de várias formas
(liquidação, ADL na T44, basis na T47, keeper parado na T35);
nenhuma precifica o short simplesmente **não estar lá** — não
montado, montado pela metade, fechado e não reaberto, ou
desviado — e ninguém perceber por N semanas. Não é acusação a
ninguém: é a pergunta de desenho "qual é o prazo máximo entre
o hedge faltar e alguém saber, e quanto custa esse prazo?".

Mecânica: NAV publicado `P` evolui como o pacote (short 1x
íntegro); equity real `R` evolui com fração `h` do short-alvo
(nocional-alvo = `P` no início da semana; PnL real `−h·r·P`,
funding e settle proporcionais a `h`). Gap `= P − R`: positivo
é impairment escondido (resgatar pelo publicado extrai de quem
fica, T42); negativo é excedente escondido (resgatar pelo
publicado vende barato, cunhar dilui quem já estava). Variantes
de detecção: após `L` semanas uma prova/atestação revela o
gap, o publicado reancora no real (`P := R`) e o hedge volta
íntegro. Venue com posição legível na cadeia ≈ `L` 0;
atestação semanal `L = 1`; mensal `L = 4`; sem prova, nunca.

## Variantes e números (52 semanas, funding +5,6%/ano, settle 0,03%)

Equity **real** terminal (o que os detentores de fato têm se o
gap for reconhecido no fim); gap = publicado − real, sem hedge:

| caminho | íntegro | sem hedge nunca | meio hedge nunca | sem hedge detecta 1 sem | sem hedge detecta 4 sem | meio detecta 4 sem | gap máx | gap mín |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Plano | US$ 93.708,98 | US$ 90.000,00 | US$ 91.861,52 | US$ 93.636,23 | US$ 93.418,32 | US$ 93.563,68 | US$ 3.708,98 | US$ 0,00 |
| Volátil +10%/−9,09% | US$ 58.200,46 | US$ 90.000,00 | US$ 74.019,53 | US$ 64.609,25 | US$ 60.185,13 | US$ 59.191,59 | US$ 0,00 | −US$ 36.686,21 |
| Crash −10%×13 | US$ 323.097,62 | US$ 90.000,00 | US$ 207.308,84 | US$ 293.525,80 | US$ 220.081,66 | US$ 271.607,97 | US$ 233.097,62 | US$ 0,00 |
| Alta lenta +2%×52 | US$ 32.812,03 | US$ 90.000,00 | US$ 61.274,11 | US$ 33.454,93 | US$ 35.460,23 | US$ 34.135,62 | US$ 0,00 | −US$ 57.187,97 |
| Alta +50%×2 | US$ 23.477,69 | US$ 90.000,00 | US$ 56.480,22 | US$ 46.868,49 | US$ 93.418,32 | US$ 58.428,76 | US$ 0,00 | −US$ 67.416,50 |
| Emboscada +10%/+90% | US$ 8.516,51 | US$ 90.000,00 | US$ 48.946,42 | US$ 9.454,31 | US$ 93.418,32 | US$ 50.947,60 | US$ 0,00 | −US$ 81.807,86 |
| Salto +100% | US$ 0,00 | US$ 90.000,00 | US$ 44.698,43 | US$ 93.636,23 | US$ 93.418,32 | US$ 46.731,42 | US$ 0,00 | −US$ 90.000,00 |
| Salto +85% | US$ 14.142,06 | US$ 90.000,00 | US$ 51.775,19 | US$ 93.636,23 | US$ 93.418,32 | US$ 53.756,40 | US$ 0,00 | −US$ 76.407,13 |
| Rebote −50%/+90% | US$ 14.187,39 | US$ 90.000,00 | US$ 51.807,06 | US$ 9.454,31 | US$ 93.418,32 | US$ 53.788,52 | US$ 45.056,42 | −US$ 76.352,96 |
| Reversão +50%/−33,3% | US$ 62.523,05 | US$ 90.000,00 | US$ 76.148,73 | US$ 124.814,72 | US$ 93.418,32 | US$ 77.960,21 | US$ 0,00 | −US$ 44.916,58 |

- **Até com BTC parado o gap nasce.** No plano, sem hedge o
  publicado credita funding nunca recebido: gap de
  US$ 3.708,98 em 52 semanas (4,12% do NAV inicial) com o BTC
  imóvel. Prova semanal limita esse vazamento a US$ 69,92 por
  janela; mensal, a US$ 280,02. O funding é a parte do NAV
  mais fácil de fingir, porque ninguém vê o dinheiro entrar.
- **No crash, o lastro real é 27,86¢ por dólar publicado.**
  Sem hedge, o publicado chega a US$ 323.097,62 sobre
  US$ 90.000,00 reais — gap de US$ 233.097,62. Os primeiros
  27,86% do supply resgatando pelo NAV publicado drenam tudo;
  o resto fica com o impairment inteiro (a corrida da T42 com
  o número da causa, não só do efeito). Meio hedge não é meio
  problema percebido: gap de US$ 115.788,79, 35,8% do
  publicado.
- **O prazo de detecção é parâmetro de risco, como a
  alavancagem.** No crash, detectar em 1 semana termina em
  US$ 293.525,80 (perda de US$ 29.571,82 vs íntegro — o ganho
  do hedge na primeira semana, composto); detectar em 4
  semanas, US$ 220.081,66 (perda de US$ 103.015,96). A
  diferença entre prova semanal e mensal nesse caminho vale
  US$ 73.444,14, 81,6% do NAV inicial. Frequência de prova
  não é burocracia: é o tamanho máximo do impairment
  silencioso.
- **O incentivo de pular o hedge é assimétrico.** Sem hedge, a
  equity real é caixa parado (US$ 90.000,00 em todos os
  caminhos): no volátil ela **bate** o íntegro (US$ 90.000,00
  vs US$ 58.200,46 publicados, gap mínimo de −US$ 36.686,21) e
  na alta lenta idem. Quem pula o hedge ganha no lateral e na
  alta (evita decay e perda) e o detentor paga a cauda do
  crash — é vender volatilidade contra o detentor sem ele
  saber. Sem prova, nem a má-fé nem o erro operacional têm
  custo detectável nos caminhos comuns; só o crash revela.
- **Morte publicada, caixa vivo.** No salto de +100% o
  publicado zera (vault terminal no desenho) com
  US$ 90.000,00 reais em caixa (gap mínimo de −US$ 90.000,00).
  A prova ressuscita o vault (US$ 93.636,23 detectando em 1
  semana, com funding posterior); sem prova, o resíduo não
  tem dono definido — quem fica com o caixa de um token
  declarado morto é pergunta que o desenho hoje não responde.
  O mesmo vale, menor, para todo gap negativo: excedente
  escondido é do detentor ou do operador?

## O que a prova precisa provar (e o que não basta)

Prova de reservas do colateral não basta: o colateral é a
parte visível. O que falta provar é a **posição** — nocional
do short, venue, margem e PnL não realizado — contra os
**passivos** (supply do DOWN, esse sim legível na cadeia) e
com **frescura**: prova com data marcada convida window
dressing (montar o hedge só no dia da foto). As formas, da
mais forte à mais fraca: posição legível na cadeia por
qualquer um (venue on-chain; `L ≈ 0`, sem atestador); leitura
pública via API da venue (depende da honestidade da API);
atestação periódica de terceiro (custo, `L` = período, foto
marcada); palavra do operador (`L` = nunca). Complementos
baratos que o desenho pode pré-comprometer: pausar mint (e
talvez resgate, T42) se a última prova passar de `L` semanas;
teto de mint atrelado à equity atestada (T43); regra escrita
do resíduo/excedente (gap negativo) e da ressurreição.

## Trade-off

A favor de tratar: é o único risco do desenho que cresce sem
nenhum sinal de mercado — todos os outros (basis, ADL,
liquidação) ao menos deixam rastro; e a correção pode ser
declarativa (prazo máximo de prova + pausa por prova vencida
+ regra do resíduo), sem mudar exposição. Contra: venue com
posição legível na cadeia pode ser a de menor liquidez/maior
custo (o M4 mede profundidade, não legibilidade — os dois
critérios podem conflitar, e legibilidade viraria critério de
venue junto da T44); atestação de terceiro custa e continua
sendo foto; pausar mint/resgate por prova vencida quebra a
promessa de liquidez num evento que pode ser só atraso
burocrático (T40). E a probabilidade do hedge faltar não foi
medida — isto é grade de estresse do prazo, não previsão de
fraude ou erro.

## Recomendação registrada (sem decidir)

Tratar o prazo máximo de detecção `L` como parâmetro do
pacote §10, ao lado de alavancagem e teto de mint: declarar
como a posição é verificável na venue escolhida (legível na
cadeia, API pública ou atestação, e com que frequência),
pausar mint se a prova vencer, e escrever a regra do resíduo
(gap negativo e ressurreição pós-morte publicada). Medir no
M4, junto da profundidade: a posição na venue candidata é
legível por terceiros, em tempo real, sem depender do
operador? Decidir junto com o pacote §10, a Tese 4
(reconciliação do nocional — esta tese é o "e se a
reconciliação não tiver o que reconciliar"), a T42 e a T43.

## O que o responsável pelo projeto precisa decidir (Tese 48)

1. Qual `L` máximo aceitável entre o hedge faltar e alguém
   saber: contínuo (venue legível na cadeia), 1 semana,
   4 semanas, ou sem prova (confiança no operador)?
2. Legibilidade da posição entra como critério de escolha da
   venue no M4, mesmo se custar liquidez/custo de execução?
3. Prova vencida pausa mint? Pausa também resgate (T42) ou só
   mint (T43)?
4. Resíduo e excedente (gap negativo, morte publicada com
   caixa vivo): pertencem ao detentor, com regra de
   ressurreição escrita, ou o desenho declara outra coisa?

## Ressalvas honestas

Frações de hedge faltante (0 e 0,5) e prazos (1 e 4 semanas)
são grades sem fonte (M4 — nenhuma probabilidade de falha ou
desvio medida; isto precifica o prazo, não o evento).
Nocional-alvo segue o NAV publicado; margem, liquidação do
hedge parcial e custo da atestação/prova fora do modelo
(fronteiras otimistas do repo). Fluxo intra-janela extraindo
o gap não simulado como fluxo (só a aritmética dos 27,86% no
crash). Funding constante grade (M8). Se a venue do pacote
tiver posição legível na cadeia em tempo real, `L ≈ 0` e a
tese vira só a regra do resíduo — verificar no M4 antes de
pagar por atestação. Caminhos à mão sem história real (M9).
