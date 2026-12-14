# Tese 109 — Gas correlacionado com a volatilidade

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t109_gas_correlacionado.py`
> (semente fixa 109), cenário 122 cruza os mesmos.

## A pergunta

A T106–T108 precificaram a chamada do keeper com um
F constante por chamada e ressalvaram o gas estocástico
correlacionado com volatilidade/congestão. Se a rede
congestiona justamente nos dias de movimento grande, o
F médio que a banda paga não é o F médio do calendário:
a banda pula os dias calmos (gas barato) e chama nos
dias agitados (gas caro), enquanto a política diária
compra também os dias baratos. A economia de chamadas
da banda sobrevive quando o preço da chamada é
correlacionado com o motivo da chamada?

## O desenho medido

Mesmo F médio incondicional F̄, três alocações entre
dias: CONST (F_t = F̄, o modelo da T106–T108), LIN
(F_t = F̄·|r_t|/E|r|) e QUAD (F_t = F̄·r_t²/E[r²]),
com E|r| = σ√(2/π) e E[r²] = exp(σ²)−1. Regras: L1
diário, W10L10 diário, W10L10 com banda-trade 3%
(BT3), banda-delta 3%/12% (BD3/BD12) e oráculo BT3,
sob F̄ ∈ {10; 50} US$/chamada × c ∈ {0; 10} bps sobre
|trade|, formas GEOM, MIN25 e FIXO (média 30 dias,
φ = −0,4/+0,4, metade dos dias em cada), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial aleatorizada
0–60 dias, NAV inicial US$ 90.000). Além de
NAV/giro/arrasto/chamadas, mede o F médio efetivamente
pago por chamada. Trocas medianas 3 nas três formas;
fração mediana de dias φ<0 de 51,1%/50,0%/50,0%.

## Os números

- **A correlação é um imposto seletivo sobre a banda.**
  O F médio pago por chamada (mediana, F̄ = 50) fica em
  0,98–1,00×F̄ para as políticas diárias nos três
  modos, mas sobe para 1,34–1,35×F̄ (US$ 67,20–67,47)
  na BT3 sob LIN e 1,50–1,51×F̄ (US$ 75,00–75,60) sob
  QUAD; na BD12, que só chama nos dias extremos, chega
  a 1,54–1,55×F̄ sob LIN e 1,94–1,98×F̄
  (US$ 97,17–98,94) sob QUAD. A BD3, que chama mais
  dias comuns, paga o menor prêmio entre as bandas
  (1,21×/1,28×F̄) — mas continua atrás em NAV.
- **A economia da banda encolhe, não some.** A
  F̄ = 50, c = 10 bps, o arrasto mediano da BT3 sobe de
  US$ 2.079,53–2.100,04 (CONST) para
  US$ 2.713,92–2.748,93 (LIN, +~US$ 640) e
  US$ 2.994,97–3.028,32 (QUAD, +~US$ 920), enquanto o
  do L1 diário fica em US$ 4.737,27–4.902,33 nos três
  modos. A BT3 passa de ~42% do arrasto do diário
  (CONST) para ~56% (LIN) e ~63% (QUAD) — a banda
  continua cortando mais de um terço do arrasto mesmo
  no modo mais adverso da grade.
- **O ranking da T108 não inverte em nenhum modo.**
  NAV mediano a F̄ = 50, c = 10 bps sob QUAD: BD12
  US$ 83.191,34–86.302,62 > BT3
  US$ 82.833,85–85.688,44 > BD3
  US$ 81.251,38–84.330,16 > W10L10 diário > L1, a
  mesma ordem de CONST e LIN nas três formas. O que a
  correlação muda é a margem: a BT3 vence o L1 diário
  em 90,9%/95,5%/94,5% dos caminhos sob CONST, contra
  83,8%/91,8%/89,9% sob LIN e 79,6%/88,9%/87,3% sob
  QUAD — a vantagem fica menos certa, não negativa.
- **Chamadas e desvio não se movem.** A correlação só
  muda o preço, não o gatilho: BT3 chama 38–39 vezes,
  BD3 63, BD12 20, com desvio médio carregado de
  ~4,0%/3,0%/5,7% nos três modos, como na T108. Quem
  cota F no M4 precisa cotar o F condicional aos dias
  de chamada (1,3–2,0× o F médio do calendário na
  grade), não a média incondicional — cotar a média
  subestima o arrasto da banda em ~30–45%.

## Leitura

A recomendação da T106–T108 sobrevive: banda sobre
|trade-alvo| de ~3% do NAV, largura casada ao F real.
Mas o F que entra nessa conta é o F dos dias em que a
banda chama, e ele é sistematicamente maior que o F
médio — quanto maior a banda, maior o prêmio de
seleção (BD12 paga até ~2×F̄ sob QUAD, e mesmo assim
vence em NAV quando F̄ é alto, porque 20 chamadas
caras custam menos que 38). A largura ótima se
desloca um pouco para bandas mais largas do que o
modelo CONST sugere, já que cada chamada evitada
economiza o F caro, não o F médio. Nada disto decide
a Fase 2; prepara a decisão junto da T26, T36,
T90–T108 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c e a forma
da correlação (LIN/QUAD determinística em |r| do dia)
são grade, não estimativa nem cotação de keeper/gas
(M4) — gas real tem componente próprio, defasagem e
piso, e pode correlacionar com o movimento de outras
chains/ativos, não só com o r do BTC; funding fora do
NAV; se a chamada diária já acontece por outro motivo
(funding, lote de mint/resgate), o F marginal do
ajuste é ~zero e todo este imposto some; um keeper
que pode esperar horas pelo gas cair paga menos que o
modelo (a banda diária não modela espera intradia);
fronteira de liquidação com delta derivado não
medida; chamada do último dia cobrada sem benefício
posterior; captura é razão de medianas contra o
oráculo do mesmo modo; medianas de 2.000 caminhos têm
erro de amostragem e diferenças abaixo de ~0,5% não
são ranking; piso zero, liquidação C1 não modelada
além do zero do NAV.
