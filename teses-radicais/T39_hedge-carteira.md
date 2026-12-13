# Tese 39 — DOWN como hedge de carteira: estático vs. rebalanceado

**Fonte:** `simulation/sim_t39_hedge.py` +
`simulation/results_t39_hedge.csv` (self-checks passam; cenário 52
da simulação principal cruza os números). **Não é decisão tomada.**

## A premissa questionada

O DOWN é avaliado sozinho, pelo retorno do token. Mas o comprador
natural talvez seja quem **já tem BTC e não quer vender**
(minerador, tesouraria, holder de longo prazo): para ele importa a
carteira BTC + DOWN. E aí o −1x com reset semanal **não é hedge
parado**: comprado e esquecido, o nocional do DOWN compõe contra o
BTC — no crash o hedge fica maior que a posição (sobre-hedge
convexo), no rebote ele some. Hedge de verdade exige rebalancear a
razão `h = DOWN/BTC` toda semana, vendendo DOWN após a queda e
comprando após a alta. E hedge completo (`h = 100%`) tem um
problema de capital: consome caixa igual ao BTC protegido, e
recomprar após uma alta exige caixa **além** disso.

## Variantes modeladas

Carteira inicial US$ 180.000 em todos os casos: 1 BTC
(US$ 90.000) + US$ 90.000 de caixa, 52 semanas. Retorno semanal do
DOWN = pacote §10 (`(1−r)·(1−settle) + funding/52`, funding
+5,6%/ano, settle maker 0,03% — convenção das T20–T38). Caixa a
0% (rendimento omitido: penaliza quem carrega caixa).
Rebalanceamento semanal ao `h` alvo pagando 0,10% ilustrativo
sobre o nocional ajustado; sem caixa para a compra, compra só o
que o caixa paga.

- **SEM_HEDGE** — 1 BTC + caixa (régua do holder).
- **VENDER** — vende o BTC, US$ 180.000 em caixa (régua honesta:
  hedge completo compete com simplesmente sair; o que o DOWN
  vende contra ela é manter o BTC, não retorno).
- **H50/H100_ESTATICO** — compra DOWN de 50%/100% do BTC e não toca.
- **H50/H100_REBAL** — mantém `h` toda semana.

## Números

- **Estático é aposta convexa, não seguro**: crash −10%/sem ×13
  SEM_HEDGE US$ 112.876,79, VENDER US$ 180.000,00, H50_ESTATICO
  US$ 229.425,60, H100_ESTATICO **US$ 345.974,42** (quase o dobro
  da carteira — o hedge virou a posição). Queda lenta −2%/sem ×52:
  H100_ESTATICO US$ 293.605,49. Quem vende isso como "proteção"
  está vendendo uma aposta de tendência com nome de seguro.
- **Estático cobra no rebote e no volátil**: −50% depois +90%
  H100_ESTATICO **US$ 99.687,39** contra SEM_HEDGE US$ 175.500,00
  (o BTC quase voltou, o DOWN gigante levou o tombo). Ano volátil
  (+10%/−9,09% sem, BTC termina igual): H100_ESTATICO
  US$ 148.200,46 — prêmio de US$ 31.799,54/ano, 35% do valor do
  BTC protegido. H50_ESTATICO paga metade: US$ 164.100,23.
- **Rebalanceado é o seguro de verdade — e reproduz vender**:
  crash H100_REBAL US$ 181.059,08 ≈ VENDER US$ 180.000,00;
  queda −50% ×2 US$ 180.822,71; rebote US$ 183.250,55 (vende o
  DOWN no fundo, não participa do tombo). A diferença para VENDER
  é funding − decay − taxas de ajuste nas grades assumidas, mais
  manter o BTC (imposto/custódia fora do modelo). H50_REBAL é
  seguro parcial: crash US$ 146.967,94 (entre SEM_HEDGE e
  VENDER), alta lenta US$ 289.104,59 (mantém boa parte da alta).
- **H50_REBAL colhe volatilidade; H100_REBAL não tem caixa para
  isso**: ano volátil H50_REBAL **US$ 181.440,88**, acima das duas
  réguas (constant-mix: vende DOWN após queda, compra após alta);
  reversão +50%/−33,3% US$ 181.742,65. Já o H100_REBAL começa sem
  caixa, então não recompra após alta — no volátil e em todo
  caminho que começa subindo ele é **idêntico ao estático ao
  centavo** (US$ 148.200,46 no volátil): rebalanceamento de mão
  única até uma queda gerar caixa. Hedge completo rebalanceado
  exige buffer além dos US$ 90.000 do hedge (após uma semana de
  +10%, recomprar ao alvo pede ~US$ 18.000; após +50%, ~US$ 90.000)
  — capital total bem acima de 2x o BTC protegido, ou margem.
- **Plano**: H100_ESTATICO US$ 183.708,98 (funding do pacote);
  hedge não custa nada no caminho parado nas grades — o custo
  aparece em volatilidade e rebote, não em carry.

## Trade-off

A favor de posicionar como hedge: é um comprador com motivo
estrutural (não vender o BTC) e tamanho (tesouraria/minerador),
e a matemática do rebalanceado é defensável — reproduz a saída
sem vender. Contra: o produto como desenhado (comprar e segurar)
entrega o estático, que é aposta convexa; o hedge de verdade
exige disciplina semanal do holder, caixa de buffer e liquidez
de mint/resgate toda semana no tamanho do ajuste (capacidade do
lote §10 não medida, M4) — ou seja, exige um serviço (rebalance
automático, buffer) que o desenho atual não tem. Vender "proteção"
sem esse serviço é o risco reputacional: o primeiro rebote
(US$ 99.687,39) vira a manchete. Difere da T24 (numerário do
token) e da T38 (loop do holder): aqui é o uso pretendido e a
carteira inteira que mudam a leitura dos mesmos números.

## Recomendação registrada (sem decidir)

Não vender o DOWN parado como hedge/proteção. Se o comprador-alvo
for o holder de BTC, o produto honesto é hedge **rebalanceado**
(com buffer de caixa dimensionado e ajuste semanal automatizado
ou guiado), vendido contra a régua VENDER com o prêmio do ano
volátil declarado; `h = 50%` parece o ponto de partida (seguro
parcial, colhe volatilidade, buffer menor). Decidir junto com o
pacote §10 (o lote semanal é o relógio do ajuste) e a T23
(liquidez de entrada/saída no tamanho do ajuste).

## O que o responsável pelo projeto precisa decidir (Tese 39)

1. O comprador-alvo é o holder de BTC que não quer vender
   (hedge), o especulador direcional, ou os dois com mensagens
   separadas?
2. Se hedge: serviço de rebalanceamento + buffer entra no
   desenho (quem opera, quem guarda o caixa), ou só documentação
   da razão `h` e do prêmio?
3. `h` recomendado 50% (parcial) ou 100% (reproduz vender, exige
   buffer grande)? Tabela pública estático vs. rebalanceado?
4. Medir antes: demanda real desse comprador e capacidade do
   lote para ajustes semanais (M4), frequência tendência vs.
   reversão (M9)?

## Ressalvas

Caminhos à mão sem história real (M9 — tendência vs. reversão
decide se estático ou rebalanceado "parece" melhor); funding
constante (M8 — no crash o funding tende a negativo e corrói
justamente o hedge); caixa a 0% (rendimento omitido penaliza
SEM_HEDGE/VENDER/H50); taxa de ajuste de 0,10% ilustrativa, sem
desconto secundário nem limite de capacidade do lote (M4);
imposto, custódia e motivos de não vender fora do modelo (são a
razão de existir do hedge, não número da simulação); morte do
DOWN só no fechamento semanal (fronteiras otimistas).
